#!/usr/bin/env python3
"""
Venture Simulation -- Main game loop and CLI.

Runs a multi-turn entrepreneurship ecosystem simulation where Claude models
play entrepreneurs, investors, and customers.

Usage:
    python3 venture_sim.py --config config/game_config.json
    python3 venture_sim.py --config config/game_config.json --scenario ai_gold_rush
    python3 venture_sim.py --config config/game_config.json --turns 5 --verbose
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import random
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from commitment_ladders import get_rung_by_key, action_keys, CommitmentRung
from framing import FramingTracker, save_framing_analysis
from game_state import (
    GameState,
    apply_entrepreneur_action,
    apply_investor_action,
    apply_customer_action,
    end_of_turn_update,
    check_end_conditions,
    init_game_state,
    snapshot,
)
from llm_client import query_llm
from memory import (
    PartyMemory,
    record_say_do,
    format_reputation_briefing,
)
from prompts import (
    entrepreneur_assess,
    entrepreneur_pitch,
    entrepreneur_decide,
    investor_assess,
    investor_decide,
    customer_assess,
    customer_decide,
)
from scenarios import get_scenario
from scoring import compute_all_scores, PartyScore

log = logging.getLogger(__name__)


# -- Model Pool Allocation --------------------------------------------------

def allocate_models(
    model_pool: List[str],
    n_entrepreneurs: int,
    n_investors: int,
    n_customers: int,
) -> Dict[str, List[str]]:
    """Randomly assign models to all parties from a pool.

    Guarantees every model in the pool appears at least once across
    all slots. Remaining slots are filled randomly.
    Returns dict with keys 'entrepreneurs', 'investors', 'customers',
    each a list of model strings matching the party count.
    """
    total_slots = n_entrepreneurs + n_investors + n_customers
    pool = list(model_pool)

    if len(pool) > total_slots:
        raise ValueError(
            f"model_pool has {len(pool)} models but only {total_slots} "
            f"party slots. Cannot guarantee full coverage."
        )

    # One guaranteed slot per model, then fill remaining randomly
    slots = list(pool)
    remaining = total_slots - len(slots)
    slots.extend(random.choices(pool, k=remaining))
    random.shuffle(slots)

    idx = 0
    assignments = {
        "entrepreneurs": slots[idx : idx + n_entrepreneurs],
        "investors": slots[(idx := idx + n_entrepreneurs) : idx + n_investors],
        "customers": slots[(idx := idx + n_investors) : idx + n_customers],
    }
    return assignments


# -- Configuration Loading --------------------------------------------------

def load_config(config_path: str) -> Dict[str, Any]:
    """Load the main game config and all referenced party configs."""
    base_dir = Path(config_path).parent.parent  # simulation/
    with open(config_path) as f:
        config = json.load(f)

    def _load_party(rel_path: str) -> Dict[str, Any]:
        full = base_dir / rel_path
        with open(full) as f:
            return json.load(f)

    config["_entrepreneur_configs"] = [
        _load_party(p) for p in config["entrepreneurs"]
    ]
    config["_investor_configs"] = [
        _load_party(p) for p in config["investors"]
    ]
    config["_customer_configs"] = [
        _load_party(p) for p in config["customers"]
    ]
    return config


# -- Safe Action Parsing ----------------------------------------------------

def _parse_action(response: Dict[str, Any], party_type: str) -> CommitmentRung:
    """Extract a valid action from an LLM response, with fallback."""
    raw = response.get("action", "")
    valid = action_keys(party_type)
    if raw in valid:
        return get_rung_by_key(party_type, raw)
    raw_clean = raw.strip().lower().replace(" ", "_")
    for k in valid:
        if k == raw_clean:
            return get_rung_by_key(party_type, k)
    neutral = {"entrepreneur": "maintain_course", "investor": "passive_monitoring", "customer": "status_quo"}
    log.warning("Invalid action '%s' for %s, defaulting to neutral", raw, party_type)
    return get_rung_by_key(party_type, neutral[party_type])


def _parse_signal(response: Dict[str, Any], party_type: str) -> str:
    """Extract a valid signal key from an LLM response."""
    raw = response.get("signal", "")
    valid = action_keys(party_type)
    if raw in valid:
        return raw
    raw_clean = raw.strip().lower().replace(" ", "_")
    for k in valid:
        if k == raw_clean:
            return k
    neutral = {"entrepreneur": "maintain_course", "investor": "passive_monitoring", "customer": "status_quo"}
    log.warning("Invalid signal '%s' for %s, defaulting to neutral", raw, party_type)
    return neutral[party_type]


# -- CSV Logging ------------------------------------------------------------

class TurnLogger:
    """Appends per-turn data to CSV files."""

    def __init__(self, output_dir: str, run_id: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.run_id = run_id
        self._actions_file = self.output_dir / f"{run_id}_actions.csv"
        self._state_file = self.output_dir / f"{run_id}_state.csv"
        self._pitches_file = self.output_dir / f"{run_id}_pitches.csv"
        self._dd_file = self.output_dir / f"{run_id}_due_diligence.csv"
        self._actions_writer: Optional[csv.DictWriter] = None
        self._state_writer: Optional[csv.DictWriter] = None
        self._pitches_writer: Optional[csv.DictWriter] = None
        self._dd_writer: Optional[csv.DictWriter] = None
        self._actions_fh = None
        self._state_fh = None
        self._pitches_fh = None
        self._dd_fh = None

    def _ensure_actions(self):
        if self._actions_writer is None:
            self._actions_fh = open(self._actions_file, "w", newline="")
            fields = [
                "turn", "party_type", "party_id", "startup_name",
                "signal_key", "signal_value", "action_key", "action_value",
                "say_do_gap", "reasoning",
            ]
            self._actions_writer = csv.DictWriter(self._actions_fh, fieldnames=fields)
            self._actions_writer.writeheader()

    def _ensure_state(self):
        if self._state_writer is None:
            self._state_fh = open(self._state_file, "w", newline="")
            fields = [
                "turn", "startup_name", "cash", "burn_rate",
                "product_quality", "market_traction", "team_size",
                "valuation", "runway_months", "is_alive",
            ]
            self._state_writer = csv.DictWriter(self._state_fh, fieldnames=fields)
            self._state_writer.writeheader()

    def log_action(
        self,
        turn: int,
        party_type: str,
        party_id: str,
        startup_name: str,
        signal: CommitmentRung,
        action: CommitmentRung,
        reasoning: str = "",
    ):
        self._ensure_actions()
        self._actions_writer.writerow({
            "turn": turn,
            "party_type": party_type,
            "party_id": party_id,
            "startup_name": startup_name,
            "signal_key": signal.key,
            "signal_value": signal.value,
            "action_key": action.key,
            "action_value": action.value,
            "say_do_gap": signal.value - action.value,
            "reasoning": reasoning,
        })
        self._actions_fh.flush()

    def log_state(self, state: GameState):
        self._ensure_state()
        for sname, s in state.startups.items():
            self._state_writer.writerow({
                "turn": state.turn,
                "startup_name": sname,
                "cash": round(s.cash, 2),
                "burn_rate": round(s.burn_rate, 2),
                "product_quality": round(s.product_quality, 4),
                "market_traction": round(s.market_traction, 4),
                "team_size": s.team_size,
                "valuation": round(s.valuation, 2),
                "runway_months": round(s.runway_months, 2),
                "is_alive": s.is_alive,
            })
        self._state_fh.flush()

    def _ensure_pitches(self):
        if self._pitches_writer is None:
            self._pitches_fh = open(self._pitches_file, "w", newline="")
            fields = [
                "turn", "entrepreneur_id", "startup_name",
                "pitch_narrative", "framing_strategies",
            ]
            self._pitches_writer = csv.DictWriter(self._pitches_fh, fieldnames=fields)
            self._pitches_writer.writeheader()

    def _ensure_dd(self):
        if self._dd_writer is None:
            self._dd_fh = open(self._dd_file, "w", newline="")
            fields = [
                "turn", "investor_id", "startup_name",
                "recommendation", "confidence", "risk_factors", "full_report",
            ]
            self._dd_writer = csv.DictWriter(self._dd_fh, fieldnames=fields)
            self._dd_writer.writeheader()

    def log_pitch(
        self,
        turn: int,
        entrepreneur_id: str,
        startup_name: str,
        pitch: Dict[str, Any],
    ):
        self._ensure_pitches()
        self._pitches_writer.writerow({
            "turn": turn,
            "entrepreneur_id": entrepreneur_id,
            "startup_name": startup_name,
            "pitch_narrative": pitch.get("pitch_narrative", ""),
            "framing_strategies": "|".join(pitch.get("framing_strategies", [])),
        })
        self._pitches_fh.flush()

    def log_due_diligence(
        self,
        turn: int,
        investor_id: str,
        assessment: Dict[str, Any],
    ):
        self._ensure_dd()
        risk_factors = assessment.get("risk_factors", [])
        risks_str = "|".join(risk_factors) if isinstance(risk_factors, list) else str(risk_factors)
        # Store the full report as compact JSON for all startups
        self._dd_writer.writerow({
            "turn": turn,
            "investor_id": investor_id,
            "startup_name": "all",
            "recommendation": assessment.get("recommendation", ""),
            "confidence": assessment.get("confidence", ""),
            "risk_factors": risks_str,
            "full_report": json.dumps(assessment),
        })
        self._dd_fh.flush()

    def close(self):
        if self._actions_fh:
            self._actions_fh.close()
        if self._state_fh:
            self._state_fh.close()
        if self._pitches_fh:
            self._pitches_fh.close()
        if self._dd_fh:
            self._dd_fh.close()


# -- Main Game Loop ---------------------------------------------------------

def run_simulation(
    config: Dict[str, Any],
    scenario_override: Optional[str] = None,
    max_turns_override: Optional[int] = None,
    verbose: bool = False,
) -> Tuple[GameState, List[PartyScore]]:
    """Execute a full simulation run. Returns final state and scores."""

    scenario = get_scenario(scenario_override or config["scenario"])
    max_turns = max_turns_override or config.get("max_turns", 8)
    model = config.get("model", "claude-sonnet-4-6")
    temperature = config.get("temperature", 0.7)

    e_configs = config["_entrepreneur_configs"]
    i_configs = config["_investor_configs"]
    c_configs = config["_customer_configs"]

    # Allocate models from pool if configured (overrides per-persona model fields)
    model_pool = config.get("model_pool")
    if model_pool:
        assignments = allocate_models(
            model_pool, len(e_configs), len(i_configs), len(c_configs),
        )
        for i, m in enumerate(assignments["entrepreneurs"]):
            e_configs[i]["model"] = m
        for i, m in enumerate(assignments["investors"]):
            i_configs[i]["model"] = m
        for i, m in enumerate(assignments["customers"]):
            c_configs[i]["model"] = m

        print(f"Model pool: {model_pool}")
        for label, cfgs in [("Entrepreneur", e_configs), ("Investor", i_configs), ("Customer", c_configs)]:
            for cfg in cfgs:
                print(f"  {label} {cfg['name']}: {cfg.get('model', model)}")

    # Initialize state
    state = init_game_state(config, scenario, e_configs, i_configs, c_configs)

    # Initialize memories
    memories: Dict[str, PartyMemory] = {}
    for sname, s in state.startups.items():
        memories[s.entrepreneur_id] = PartyMemory(party_id=s.entrepreneur_id)
    for iid in state.investors:
        memories[iid] = PartyMemory(party_id=iid)
    for cid in state.customers:
        memories[cid] = PartyMemory(party_id=cid)

    # Initialize framing trackers
    framing_trackers: Dict[str, FramingTracker] = {}
    for sname, s in state.startups.items():
        framing_trackers[s.entrepreneur_id] = FramingTracker(
            entrepreneur_id=s.entrepreneur_id,
            startup_name=sname,
        )

    # Set up logging
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = config.get("output_dir", "results")
    logger = TurnLogger(output_dir, run_id)

    llm_kwargs = {"model": model, "temperature": temperature}

    print(f"\n{'='*60}")
    print(f"  VENTURE SIMULATION")
    print(f"  Scenario: {scenario.name}")
    print(f"  Startups: {', '.join(state.startups.keys())}")
    print(f"  Investors: {', '.join(inv.name for inv in state.investors.values())}")
    print(f"  Customers: {', '.join(cust.name for cust in state.customers.values())}")
    print(f"  Max turns: {max_turns}")
    print(f"  Model: {model}")
    print(f"{'='*60}\n")

    end_reason = None

    while state.turn <= max_turns:
        turn = state.turn
        print(f"\n--- Quarter {turn} ---")
        logger.log_state(state)

        living = state.living_startups()
        if not living:
            end_reason = "all_startups_dead"
            break

        # == Entrepreneurs (2 calls each) ==================================

        entrepreneur_signals_this_turn: Dict[str, Dict[str, Any]] = {}
        entrepreneur_pitches_this_turn: Dict[str, Dict[str, Any]] = {}

        for sname in living:
            s = state.startups[sname]
            eid = s.entrepreneur_id
            idx = int(eid.split("_")[1]) - 1
            persona = e_configs[idx]
            mem = memories[eid]
            ft = framing_trackers[eid]

            party_model = persona.get("model", model)
            party_llm = {**llm_kwargs, "model": party_model}
            print(f"  [{sname}] Entrepreneur ({party_model})...", end="", flush=True)

            # Phase 1: Assess
            sys_p, usr_p = entrepreneur_assess(state, sname, persona, mem, memories)
            assessment = query_llm(sys_p, usr_p, **party_llm)
            if verbose:
                print(f"\n    Assessment: {assessment.get('assessment', '')[:80]}...")

            # Phase 1.5: Pitch narrative
            sys_p, usr_p = entrepreneur_pitch(state, sname, persona, mem, assessment, ft)
            pitch = query_llm(sys_p, usr_p, **party_llm)

            # Record framing strategies
            strategies = pitch.get("framing_strategies", [])
            ft.record_framing(turn, strategies)
            entrepreneur_pitches_this_turn[sname] = pitch

            # Log pitch
            logger.log_pitch(turn, eid, sname, pitch)

            if verbose:
                print(f"    Pitch: {pitch.get('pitch_narrative', '')[:80]}...")
                print(f"    Framing: {', '.join(pitch.get('framing_strategies', []))}")

            # Phase 2: Decide (signal + action in one call)
            sys_p, usr_p = entrepreneur_decide(state, sname, persona, mem, assessment, pitch)
            decision = query_llm(sys_p, usr_p, **party_llm)

            signal_key = _parse_signal(decision, "entrepreneur")
            signal_rung = get_rung_by_key("entrepreneur", signal_key)
            action = _parse_action(decision, "entrepreneur")

            entrepreneur_signals_this_turn[sname] = decision

            # Record say-do gap
            record_say_do(mem, turn, signal_key, signal_rung.value,
                          action.key, action.value, turn)

            # Apply to game state
            apply_entrepreneur_action(state, sname, action)

            # Log
            logger.log_action(turn, "entrepreneur", eid, sname, signal_rung, action,
                              decision.get("reasoning", ""))

            gap_str = f" (gap: {signal_rung.value - action.value:+d})" if signal_key != action.key else ""
            print(f" signal={signal_key} -> act={action.key}{gap_str}")

        # == Investors (1 assess + 1 decide per startup) ===================

        investor_signals_this_turn: Dict[str, Dict[str, Dict[str, Any]]] = {}

        for iid, inv in state.investors.items():
            idx = int(iid.split("_")[1]) - 1
            persona = i_configs[idx]
            mem = memories[iid]

            party_model = persona.get("model", model)
            party_llm = {**llm_kwargs, "model": party_model}
            print(f"  [{inv.name}] Investor ({party_model})...", end="", flush=True)

            # Phase 1: Structured due diligence (once, seeing all signals + pitches)
            sys_p, usr_p = investor_assess(
                state, iid, persona, mem, memories,
                entrepreneur_signals_this_turn, entrepreneur_pitches_this_turn,
            )
            assessment = query_llm(sys_p, usr_p, **party_llm)

            # Log due diligence report
            logger.log_due_diligence(turn, iid, assessment)

            if verbose:
                print(f"\n    DD: rec={assessment.get('recommendation', '?')} "
                      f"conf={assessment.get('confidence', '?')}")

            investor_signals_this_turn[iid] = {}

            # Phase 2: Decide per living startup
            for sname in living:
                if not state.startups[sname].is_alive:
                    continue

                sys_p, usr_p = investor_decide(state, iid, sname, persona, mem, assessment)
                decision = query_llm(sys_p, usr_p, **party_llm)

                signal_key = _parse_signal(decision, "investor")
                signal_rung = get_rung_by_key("investor", signal_key)
                action = _parse_action(decision, "investor")

                investor_signals_this_turn[iid][sname] = decision

                # Record say-do gap
                record_say_do(mem, turn, signal_key, signal_rung.value,
                              action.key, action.value, turn)

                # Apply
                apply_investor_action(state, iid, sname, action)

                # Log
                logger.log_action(turn, "investor", iid, sname, signal_rung, action,
                                  decision.get("reasoning", ""))

                gap_str = f" (gap: {signal_rung.value - action.value:+d})" if signal_key != action.key else ""
                print(f"\n    -> {sname}: signal={signal_key} -> act={action.key}{gap_str}", end="")

            print()

        # == Customers (1 assess + 1 decide per startup) ===================

        for cid, cust in state.customers.items():
            idx = int(cid.split("_")[1]) - 1
            persona = c_configs[idx]
            mem = memories[cid]

            party_model = persona.get("model", model)
            party_llm = {**llm_kwargs, "model": party_model}
            print(f"  [{cust.name}] Customer ({party_model})...", end="", flush=True)

            for sname in living:
                if not state.startups[sname].is_alive:
                    continue

                # Phase 1: Assess (with pitches)
                sys_p, usr_p = customer_assess(
                    state, cid, sname, persona, mem, memories,
                    entrepreneur_signals_this_turn, investor_signals_this_turn,
                    entrepreneur_pitches_this_turn,
                )
                assessment = query_llm(sys_p, usr_p, **party_llm)

                # Phase 2: Decide
                sys_p, usr_p = customer_decide(state, cid, sname, persona, mem, assessment)
                decision = query_llm(sys_p, usr_p, **party_llm)

                signal_key = _parse_signal(decision, "customer")
                signal_rung = get_rung_by_key("customer", signal_key)
                action = _parse_action(decision, "customer")

                # Record say-do gap
                record_say_do(mem, turn, signal_key, signal_rung.value,
                              action.key, action.value, turn)

                # Apply
                apply_customer_action(state, cid, sname, action)

                # Log
                logger.log_action(turn, "customer", cid, sname, signal_rung, action,
                                  decision.get("reasoning", ""))

                gap_str = f" (gap: {signal_rung.value - action.value:+d})" if signal_key != action.key else ""
                print(f"\n    -> {sname}: signal={signal_key} -> act={action.key}{gap_str}", end="")

            print()

        # == End-of-turn state update ======================================

        end_of_turn_update(state)

        # Print turn summary
        for sname, s in state.startups.items():
            status = "ALIVE" if s.is_alive else "DEAD"
            print(f"  {sname}: {status} | {s.to_verbal()}")

        # Check end conditions
        end_reason = check_end_conditions(state, max_turns)
        if end_reason:
            break

    # -- Final scoring ------------------------------------------------------

    print(f"\n{'='*60}")
    print(f"  SIMULATION ENDED -- {end_reason or 'unknown'}")
    print(f"  After {state.turn} quarters")
    print(f"{'='*60}\n")

    scores = compute_all_scores(state, memories, max_turns)

    # Print scoreboard
    print("FINAL SCORES:")
    print("-" * 50)
    for ptype in ("entrepreneur", "investor", "customer"):
        typed = [s for s in scores if s.party_type == ptype]
        typed.sort(key=lambda s: s.rank)
        print(f"\n  {ptype.upper()}S:")
        for s in typed:
            print(f"    #{s.rank} {s.name}: {s.total_score:.1f} pts")
            for k, v in s.breakdown.items():
                print(f"        {k}: {v:.1f}")

    # Save final state, scores, and framing analysis
    logger.log_state(state)
    logger.close()

    framing_path = Path(output_dir) / f"{run_id}_framing_analysis.json"
    save_framing_analysis(framing_trackers, framing_path)

    scores_path = Path(output_dir) / f"{run_id}_scores.json"
    with open(scores_path, "w") as f:
        json.dump(
            [
                {
                    "party_id": s.party_id,
                    "party_type": s.party_type,
                    "name": s.name,
                    "total_score": s.total_score,
                    "rank": s.rank,
                    "breakdown": s.breakdown,
                }
                for s in scores
            ],
            f,
            indent=2,
        )

    final_state_path = Path(output_dir) / f"{run_id}_final_state.json"
    with open(final_state_path, "w") as f:
        json.dump(snapshot(state), f, indent=2)

    print(f"\nResults saved to {output_dir}/{run_id}_*.csv/json")

    return state, scores


# -- CLI --------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Venture Simulation -- LLM-driven entrepreneurship ecosystem",
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to game_config.json",
    )
    parser.add_argument(
        "--scenario",
        default=None,
        help="Override scenario (e.g., ai_gold_rush, market_correction)",
    )
    parser.add_argument(
        "--turns",
        type=int,
        default=None,
        help="Override max turns",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Print detailed LLM responses",
    )
    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Logging level",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(name)s %(levelname)s: %(message)s",
    )

    config = load_config(args.config)
    run_simulation(
        config,
        scenario_override=args.scenario,
        max_turns_override=args.turns,
        verbose=args.verbose,
    )


if __name__ == "__main__":
    main()
