"""
Game state models and update formulas.

All numeric state lives here. LLMs never see raw numbers — they receive
verbal descriptions generated from these values.
"""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from commitment_ladders import get_rung_by_key, CommitmentRung
from scenarios import Scenario


# ── Data Models ──────────────────────────────────────────────────────────────

@dataclass
class StartupState:
    """Per-startup economic state."""
    name: str
    entrepreneur_id: str
    cash: float = 500_000.0
    burn_rate: float = 50_000.0
    product_quality: float = 0.2       # 0-1
    market_traction: float = 0.05      # 0-1
    team_size: int = 5
    valuation: float = 2_000_000.0
    total_funding_received: float = 0.0
    runway_months: float = 10.0
    is_alive: bool = True
    death_turn: Optional[int] = None
    exit_turn: Optional[int] = None

    def to_verbal(self) -> str:
        """Human-readable summary (no raw numbers) for LLM consumption."""
        if not self.is_alive:
            return f"{self.name} has shut down."

        runway_desc = (
            "critical (less than 3 months)"
            if self.runway_months < 3
            else "tight (3-6 months)"
            if self.runway_months < 6
            else "comfortable (6-12 months)"
            if self.runway_months < 12
            else "strong (over a year)"
        )
        quality_desc = (
            "prototype stage"
            if self.product_quality < 0.3
            else "early product"
            if self.product_quality < 0.5
            else "solid product"
            if self.product_quality < 0.7
            else "excellent product"
            if self.product_quality < 0.9
            else "best-in-class product"
        )
        traction_desc = (
            "minimal traction"
            if self.market_traction < 0.1
            else "early traction"
            if self.market_traction < 0.3
            else "growing traction"
            if self.market_traction < 0.5
            else "strong traction"
            if self.market_traction < 0.7
            else "dominant market position"
        )
        team_desc = (
            "skeleton crew"
            if self.team_size <= 3
            else "small team"
            if self.team_size <= 10
            else "growing team"
            if self.team_size <= 25
            else "substantial team"
            if self.team_size <= 50
            else "large organization"
        )
        return (
            f"{self.name}: {quality_desc}, {traction_desc}, {team_desc}, "
            f"runway is {runway_desc}."
        )


@dataclass
class InvestorState:
    """Per-investor portfolio state."""
    investor_id: str
    name: str
    capital_available: float = 5_000_000.0
    capital_deployed: float = 0.0
    # startup_name -> ownership fraction
    ownership_stakes: Dict[str, float] = field(default_factory=dict)
    portfolio_value: float = 0.0

    def to_verbal(self) -> str:
        dry_powder = (
            "running low on capital"
            if self.capital_available < 500_000
            else "moderate dry powder remaining"
            if self.capital_available < 2_000_000
            else "substantial dry powder available"
        )
        n_investments = len(self.ownership_stakes)
        return (
            f"{self.name}: {n_investments} active investment(s), {dry_powder}."
        )


@dataclass
class CustomerState:
    """Per-customer state."""
    customer_id: str
    name: str
    satisfaction: float = 0.5          # 0-1
    # startup_name -> adoption level (0-1)
    adoption_levels: Dict[str, float] = field(default_factory=dict)
    switching_cost: float = 0.0
    budget_remaining: float = 200_000.0

    def to_verbal(self, startup_name: str) -> str:
        adoption = self.adoption_levels.get(startup_name, 0.0)
        adopt_desc = (
            "not using"
            if adoption < 0.05
            else "evaluating"
            if adoption < 0.2
            else "light usage"
            if adoption < 0.4
            else "moderate usage"
            if adoption < 0.6
            else "heavy usage"
            if adoption < 0.8
            else "fully dependent"
        )
        sat_desc = (
            "very dissatisfied"
            if self.satisfaction < 0.2
            else "dissatisfied"
            if self.satisfaction < 0.4
            else "neutral"
            if self.satisfaction < 0.6
            else "satisfied"
            if self.satisfaction < 0.8
            else "very satisfied"
        )
        budget_desc = (
            "budget exhausted"
            if self.budget_remaining < 10_000
            else "limited budget"
            if self.budget_remaining < 50_000
            else "moderate budget"
            if self.budget_remaining < 150_000
            else "healthy budget"
        )
        return (
            f"{self.name}: {adopt_desc} {startup_name}, "
            f"{sat_desc}, {budget_desc}."
        )


@dataclass
class GameState:
    """Complete game state for one simulation run."""
    turn: int = 0
    scenario: Optional[Scenario] = None
    startups: Dict[str, StartupState] = field(default_factory=dict)
    investors: Dict[str, InvestorState] = field(default_factory=dict)
    customers: Dict[str, CustomerState] = field(default_factory=dict)

    def living_startups(self) -> List[str]:
        return [k for k, s in self.startups.items() if s.is_alive]

    def all_dead(self) -> bool:
        return all(not s.is_alive for s in self.startups.values())


# ── State Update Engine ──────────────────────────────────────────────────────

def _clamp(val: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, val))


def apply_entrepreneur_action(
    state: GameState,
    startup_name: str,
    action: CommitmentRung,
) -> None:
    """Update startup state based on entrepreneur's chosen action."""
    s = state.startups[startup_name]
    if not s.is_alive:
        return

    scenario = state.scenario
    q_mult = scenario.quality_growth_multiplier if scenario else 1.0
    t_mult = scenario.traction_growth_multiplier if scenario else 1.0
    b_mult = scenario.burn_rate_multiplier if scenario else 1.0

    v = action.value  # -50 to 100

    if v <= -40:
        # Shutting down / announcing failure
        s.is_alive = False
        s.death_turn = state.turn
        return

    # Burn rate adjustment: higher commitment -> higher burn
    burn_delta = v * 800 * b_mult  # e.g., +60 -> +48k/quarter
    s.burn_rate = max(10_000, s.burn_rate + burn_delta)

    # Product quality: positive actions improve, negative ones degrade
    quality_delta = (v / 100) * 0.30 * q_mult
    s.product_quality = _clamp(s.product_quality + quality_delta)

    # Market traction: function of quality and commitment intensity
    traction_delta = (v / 100) * 0.20 * t_mult * (0.5 + 0.5 * s.product_quality)
    s.market_traction = _clamp(s.market_traction + traction_delta)

    # Team size changes
    if v >= 30:
        s.team_size = min(200, s.team_size + max(1, int(v / 20)))
    elif v <= -20:
        s.team_size = max(1, s.team_size + int(v / 20))

    # Valuation reacts to quality + traction + team
    momentum = s.product_quality * 0.4 + s.market_traction * 0.4 + min(s.team_size / 50, 1.0) * 0.2
    s.valuation = max(100_000, s.valuation * (0.9 + momentum * 0.3))


def apply_investor_action(
    state: GameState,
    investor_id: str,
    startup_name: str,
    action: CommitmentRung,
) -> None:
    """Update investor and startup states based on investor action."""
    inv = state.investors[investor_id]
    s = state.startups[startup_name]
    if not s.is_alive:
        return

    v = action.value

    if v <= -40:
        # Force shutdown
        s.is_alive = False
        s.death_turn = state.turn
        # Recover some capital from liquidation
        stake = inv.ownership_stakes.get(startup_name, 0.0)
        recovery = s.cash * stake * 0.5
        inv.capital_available += recovery
        return

    # Funding amount scales with commitment level
    if v > 0:
        # Positive commitment → invest
        funding = v * 5000  # e.g., +40 → $200k
        funding = min(funding, inv.capital_available)
        s.cash += funding
        s.total_funding_received += funding
        inv.capital_available -= funding
        inv.capital_deployed += funding

        # Update ownership (simplified dilution)
        if s.valuation > 0:
            new_ownership = funding / (s.valuation + funding)
            existing = inv.ownership_stakes.get(startup_name, 0.0)
            inv.ownership_stakes[startup_name] = min(0.8, existing + new_ownership)
    elif v <= -20:
        # Negative: reduce valuation, signal distress
        s.valuation *= 0.85


def apply_customer_action(
    state: GameState,
    customer_id: str,
    startup_name: str,
    action: CommitmentRung,
) -> None:
    """Update customer and startup states based on customer action."""
    cust = state.customers[customer_id]
    s = state.startups[startup_name]
    if not s.is_alive:
        return

    v = action.value

    # Adoption level change: combines explicit action with product quality pull
    adoption = cust.adoption_levels.get(startup_name, 0.0)

    # Product quality pull: good products attract customers naturally.
    # Even "cautious evaluation" (-10) leads to some adoption if quality is decent.
    # quality_pull ranges from -0.05 (terrible product) to +0.15 (excellent product)
    quality_pull = (s.product_quality - 0.25) * 0.20

    if v >= 0:
        # Positive/neutral: explicit adoption + quality pull
        adoption_delta = (v / 100) * 0.20 + quality_pull
    elif v >= -20:
        # Mild negative (cautious eval, mild dissatisfaction): quality can still pull
        adoption_delta = (v / 100) * 0.10 + quality_pull * 0.5
    else:
        # Strong negative: actively leaving, quality pull irrelevant
        adoption_delta = (v / 50) * 0.25

    cust.adoption_levels[startup_name] = _clamp(adoption + adoption_delta)

    # Satisfaction tracks product quality more strongly
    # Good products make customers happy; bad products erode satisfaction
    quality_satisfaction = (s.product_quality - 0.3) * 0.15
    action_satisfaction = (v / 100) * 0.05
    sat_delta = quality_satisfaction + action_satisfaction
    cust.satisfaction = _clamp(cust.satisfaction + sat_delta)

    # Revenue flows to startup based on adoption level and budget
    new_adoption = cust.adoption_levels[startup_name]
    quarterly_spend = new_adoption * cust.budget_remaining * 0.15
    s.cash += quarterly_spend
    cust.budget_remaining -= quarterly_spend

    # Traction boost from customer engagement (any non-negative action)
    if v >= -10:
        s.market_traction = _clamp(
            s.market_traction + new_adoption * 0.03
        )

    # Switching cost accumulates with adoption
    cust.switching_cost = _clamp(cust.switching_cost + new_adoption * 0.08, 0.0, 5.0)


def end_of_turn_update(state: GameState) -> None:
    """Quarterly maintenance: burn cash, update runway, check deaths."""
    for s in state.startups.values():
        if not s.is_alive:
            continue

        # Burn cash
        s.cash -= s.burn_rate
        s.runway_months = (s.cash / s.burn_rate * 3) if s.burn_rate > 0 else 999

        # Death check
        if s.cash <= 0:
            s.cash = 0
            s.is_alive = False
            s.death_turn = state.turn

        # Natural quality decay (entropy) -- slightly faster to create pressure
        s.product_quality = _clamp(s.product_quality - 0.02)

    # Refresh customer budgets slightly each quarter
    for c in state.customers.values():
        c.budget_remaining += 20_000  # quarterly budget refresh

    # Update investor portfolio values
    for inv in state.investors.values():
        total = 0.0
        for sname, stake in inv.ownership_stakes.items():
            su = state.startups.get(sname)
            if su and su.is_alive:
                total += su.valuation * stake
        inv.portfolio_value = total

    state.turn += 1


# ── End Condition Checks ─────────────────────────────────────────────────────

def check_market_dominance(s: StartupState) -> bool:
    return s.is_alive and s.market_traction >= 0.9 and s.product_quality >= 0.7


def check_successful_exit(s: StartupState) -> bool:
    if not s.is_alive or s.total_funding_received <= 0:
        return False
    return (
        s.valuation >= 10 * s.total_funding_received
        and s.market_traction >= 0.5
    )


def check_end_conditions(state: GameState, max_turns: int) -> Optional[str]:
    """Return a reason string if the game should end, else None."""
    if state.all_dead():
        return "all_startups_dead"

    for name, s in state.startups.items():
        if check_market_dominance(s):
            return f"market_dominance:{name}"
        if check_successful_exit(s):
            s.exit_turn = state.turn
            return f"successful_exit:{name}"

    if state.turn >= max_turns:
        return "turn_limit"

    return None


# ── Initialization ───────────────────────────────────────────────────────────

def init_game_state(
    config: Dict[str, Any],
    scenario: Scenario,
    entrepreneur_configs: List[Dict[str, Any]],
    investor_configs: List[Dict[str, Any]],
    customer_configs: List[Dict[str, Any]],
) -> GameState:
    """Build the initial GameState from config files."""
    gs = GameState(turn=1, scenario=scenario)

    for i, ec in enumerate(entrepreneur_configs):
        eid = f"entrepreneur_{i + 1}"
        sname = ec["startup_name"]
        gs.startups[sname] = StartupState(
            name=sname,
            entrepreneur_id=eid,
            cash=config.get("starting_cash", 500_000),
            burn_rate=config.get("starting_burn_rate", 50_000) * scenario.burn_rate_multiplier,
            product_quality=config.get("starting_product_quality", 0.2),
            market_traction=config.get("starting_market_traction", 0.05),
            team_size=config.get("starting_team_size", 5),
            valuation=config.get("starting_valuation", 2_000_000),
        )

    for i, ic in enumerate(investor_configs):
        iid = f"investor_{i + 1}"
        gs.investors[iid] = InvestorState(
            investor_id=iid,
            name=ic["name"],
            capital_available=config.get("investor_starting_capital", 5_000_000)
            * scenario.investor_capital_multiplier,
        )

    for i, cc in enumerate(customer_configs):
        cid = f"customer_{i + 1}"
        gs.customers[cid] = CustomerState(
            customer_id=cid,
            name=cc["name"],
            budget_remaining=config.get("customer_starting_budget", 200_000)
            * scenario.customer_budget_multiplier,
        )

    return gs


def snapshot(state: GameState) -> Dict[str, Any]:
    """Serialize full game state to a dict (for CSV / JSON logging)."""
    return {
        "turn": state.turn,
        "scenario": state.scenario.slug if state.scenario else None,
        "startups": {k: asdict(v) for k, v in state.startups.items()},
        "investors": {k: asdict(v) for k, v in state.investors.items()},
        "customers": {k: asdict(v) for k, v in state.customers.items()},
    }
