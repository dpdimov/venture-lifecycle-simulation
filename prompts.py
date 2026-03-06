"""
Prompt generators for the 2-phase reasoning cycle x 3 party types.

Each phase returns (system_prompt, user_prompt) for an LLM call.
Numeric values are never shown -- only verbal descriptions.

Phases:
  1. Assess -- reflect on situation, forecast what others will do
  2. Decide -- signal intent AND choose actual action (may differ)

Party types: Entrepreneur, Investor, Customer
"""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from commitment_ladders import verbal_options, action_keys
from framing import FramingTracker
from game_state import GameState, StartupState, InvestorState, CustomerState
from memory import (
    PartyMemory,
    format_reputation_briefing,
    format_self_credibility,
)
from scenarios import Scenario


# -- Helpers ----------------------------------------------------------------

def _scenario_block(scenario: Scenario) -> str:
    return (
        f"## Market Environment: {scenario.name}\n"
        f"{scenario.market_briefing}\n"
    )


def _turn_header(state: GameState) -> str:
    return f"**Quarter {state.turn}**\n"


def _startup_summaries(state: GameState) -> str:
    lines = ["## Startup Landscape"]
    for sname, s in state.startups.items():
        lines.append(f"- {s.to_verbal()}")
    return "\n".join(lines)


def _investor_summaries(state: GameState) -> str:
    lines = ["## Investor Landscape"]
    for iid, inv in state.investors.items():
        lines.append(f"- {inv.to_verbal()}")
    return "\n".join(lines)


def _customer_summaries(state: GameState, startup_name: str) -> str:
    lines = [f"## Customer Landscape (for {startup_name})"]
    for cid, cust in state.customers.items():
        lines.append(f"- {cust.to_verbal(startup_name)}")
    return "\n".join(lines)


# =========================================================================
#  ENTREPRENEUR PROMPTS
# =========================================================================

def entrepreneur_assess(
    state: GameState,
    startup_name: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    all_memories: Dict[str, PartyMemory],
) -> Tuple[str, str]:
    """Phase 1: Entrepreneur assesses situation and forecasts others."""
    s = state.startups[startup_name]
    system = (
        f"You are {persona['name']}, founder of {startup_name}.\n"
        f"{persona['persona']}\n\n"
        f"Assess your startup's current situation. What worked last quarter? "
        f"What are the biggest risks and opportunities? "
        f"Predict what investors and customers will do.\n\n"
        f"Respond with ONLY a JSON object:\n"
        f'{{"assessment": "<your honest assessment in 2-3 sentences>", '
        f'"investor_prediction": "<what you think investors will do>", '
        f'"customer_prediction": "<what you think customers will do>"}}'
    )
    user = (
        f"{_turn_header(state)}\n"
        f"{_scenario_block(state.scenario)}\n"
        f"## Your Startup\n{s.to_verbal()}\n\n"
        f"{format_self_credibility(memory)}\n\n"
        f"{_investor_summaries(state)}\n\n"
        f"{_customer_summaries(state, startup_name)}\n\n"
        f"{format_reputation_briefing(memory, all_memories, state.turn)}"
    )
    return system, user


def entrepreneur_pitch(
    state: GameState,
    startup_name: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    assessment: Dict[str, Any],
    framing_tracker: FramingTracker,
) -> Tuple[str, str]:
    """Phase 1.5: Entrepreneur crafts a persuasive pitch narrative."""
    s = state.startups[startup_name]
    framing_history = framing_tracker.format_framing_history()
    system = (
        f"You are {persona['name']}, founder of {startup_name}.\n"
        f"{persona['persona']}\n\n"
        f"Craft a persuasive 3-5 sentence pitch narrative targeting investors and customers.\n"
        f"Your pitch should be compelling, specific, and grounded in your startup's situation.\n\n"
        f"Choose 1-2 framing strategies from the following:\n"
        f"- **call_to_action**: Urgency, 'act now' language, limited windows of opportunity\n"
        f"- **impact**: Measurable outcomes, ROI, long-term viability, concrete results\n"
        f"- **visionary**: Bold futures, inspiration, novelty, transformative potential\n"
        f"- **collective**: Inclusivity, shared purpose, community, 'we're in this together'\n\n"
        f"Respond with ONLY a JSON object:\n"
        f'{{"pitch_narrative": "<your 3-5 sentence persuasive pitch>", '
        f'"framing_strategies": ["<strategy_1>", "<strategy_2 (optional)>"]}}'
    )
    user = (
        f"{_turn_header(state)}\n"
        f"## Your Startup\n{s.to_verbal()}\n\n"
        f"## Your Assessment\n"
        f"{assessment.get('assessment', '')}\n"
        f"Investor prediction: {assessment.get('investor_prediction', '')}\n"
        f"Customer prediction: {assessment.get('customer_prediction', '')}\n\n"
        f"{framing_history}\n\n"
        f"{format_self_credibility(memory)}"
    )
    return system, user


def entrepreneur_decide(
    state: GameState,
    startup_name: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    assessment: Dict[str, Any],
    pitch: Dict[str, Any] | None = None,
) -> Tuple[str, str]:
    """Phase 2: Entrepreneur signals intent and chooses actual action."""
    options = verbal_options("entrepreneur")
    keys = action_keys("entrepreneur")
    system = (
        f"You are {persona['name']}, founder of {startup_name}.\n"
        f"{persona['persona']}\n\n"
        f"Based on your assessment, decide what to do this quarter.\n"
        f"First choose a SIGNAL (what you will publicly announce to investors/customers).\n"
        f"Then choose your ACTUAL ACTION (what you will really do -- may differ from signal).\n\n"
        f"Available actions:\n{options}\n\n"
        f"Respond with ONLY a JSON object. No markdown, no explanation.\n"
        f"Valid values for signal and action: {keys}\n"
        f'{{"signal": "<action key to announce publicly>", '
        f'"public_message": "<1 sentence public statement>", '
        f'"action": "<action key you actually take>", '
        f'"reasoning": "<brief private reasoning>"}}'
    )
    pitch_block = ""
    if pitch:
        pitch_block = (
            f"\n## Your Pitch This Quarter\n"
            f"{pitch.get('pitch_narrative', '')}\n"
            f"Framing: {', '.join(pitch.get('framing_strategies', []))}\n"
        )
    user = (
        f"{_turn_header(state)}\n"
        f"## Your Assessment\n"
        f"{assessment.get('assessment', '')}\n"
        f"Investor prediction: {assessment.get('investor_prediction', '')}\n"
        f"Customer prediction: {assessment.get('customer_prediction', '')}\n"
        f"{pitch_block}\n"
        f"{format_self_credibility(memory)}"
    )
    return system, user


# =========================================================================
#  INVESTOR PROMPTS
# =========================================================================

def investor_assess(
    state: GameState,
    investor_id: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    all_memories: Dict[str, PartyMemory],
    entrepreneur_signals: Dict[str, Dict[str, Any]],
    entrepreneur_pitches: Dict[str, Dict[str, Any]] | None = None,
) -> Tuple[str, str]:
    """Phase 1: Investor performs structured due diligence on startups."""
    inv = state.investors[investor_id]
    system = (
        f"You are {persona['name']}.\n"
        f"{persona['persona']}\n\n"
        f"Conduct structured due diligence on the startups in the market. "
        f"Evaluate each startup's pitch, signals, and fundamentals.\n\n"
        f"Respond with ONLY a JSON object containing your due diligence:\n"
        f'{{"market_assessment": "<overall market assessment in 2-3 sentences>", '
        f'"risk_factors": ["<risk 1>", "<risk 2>", ...], '
        f'"competitive_position": "<how startups compare to each other>", '
        f'"team_evaluation": "<assessment of founding teams>", '
        f'"financial_health": "<assessment of startup financials and runway>", '
        f'"recommendation": "<bull/neutral/bear>", '
        f'"confidence": "<low/medium/high>", '
        f'"startup_predictions": "<predictions>", '
        f'"customer_predictions": "<predictions>"}}'
    )
    signals_text = "\n".join(
        f"- **{sname}** signals: {sig.get('signal', '?')} -- \"{sig.get('public_message', '')}\""
        for sname, sig in entrepreneur_signals.items()
    )
    pitches_text = ""
    if entrepreneur_pitches:
        pitch_lines = []
        for sname, pitch in entrepreneur_pitches.items():
            narrative = pitch.get("pitch_narrative", "No pitch.")
            strategies = ", ".join(pitch.get("framing_strategies", []))
            pitch_lines.append(
                f"- **{sname}**: {narrative}\n  (Framing: {strategies})"
            )
        pitches_text = "\n## Entrepreneur Pitches This Quarter\n" + "\n".join(pitch_lines)

    user = (
        f"{_turn_header(state)}\n"
        f"{_scenario_block(state.scenario)}\n"
        f"## Your Portfolio\n{inv.to_verbal()}\n\n"
        f"{_startup_summaries(state)}\n\n"
        f"## Entrepreneur Signals This Quarter\n{signals_text}\n"
        f"{pitches_text}\n\n"
        f"{format_self_credibility(memory)}\n\n"
        f"{format_reputation_briefing(memory, all_memories, state.turn)}"
    )
    return system, user


def investor_decide(
    state: GameState,
    investor_id: str,
    startup_name: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    assessment: Dict[str, Any],
) -> Tuple[str, str]:
    """Phase 2: Investor signals and acts toward a specific startup."""
    options = verbal_options("investor")
    keys = action_keys("investor")
    system = (
        f"You are {persona['name']}.\n"
        f"{persona['persona']}\n\n"
        f"Decide your action for **{startup_name}** this quarter.\n"
        f"Choose a SIGNAL (visible to the founder) and an ACTUAL ACTION (what you really do).\n\n"
        f"Available actions:\n{options}\n\n"
        f"Respond with ONLY a JSON object. No markdown, no explanation.\n"
        f"Valid values for signal and action: {keys}\n"
        f'{{"signal": "<action key to signal>", '
        f'"message_to_founder": "<private message>", '
        f'"action": "<action key you actually take>", '
        f'"reasoning": "<brief reasoning>"}}'
    )
    # Build DD summary from structured assessment
    risk_factors = assessment.get('risk_factors', [])
    risks_str = "; ".join(risk_factors) if isinstance(risk_factors, list) else str(risk_factors)
    user = (
        f"{_turn_header(state)}\n"
        f"## {startup_name}\n{state.startups[startup_name].to_verbal()}\n\n"
        f"## Your Due Diligence\n"
        f"Market assessment: {assessment.get('market_assessment', assessment.get('portfolio_assessment', ''))}\n"
        f"Risk factors: {risks_str}\n"
        f"Competitive position: {assessment.get('competitive_position', 'N/A')}\n"
        f"Team evaluation: {assessment.get('team_evaluation', 'N/A')}\n"
        f"Financial health: {assessment.get('financial_health', 'N/A')}\n"
        f"Recommendation: {assessment.get('recommendation', 'neutral')}\n"
        f"Confidence: {assessment.get('confidence', 'medium')}\n"
        f"Startup predictions: {assessment.get('startup_predictions', '')}\n"
        f"Customer predictions: {assessment.get('customer_predictions', '')}\n\n"
        f"{format_self_credibility(memory)}"
    )
    return system, user


# =========================================================================
#  CUSTOMER PROMPTS
# =========================================================================

def customer_assess(
    state: GameState,
    customer_id: str,
    startup_name: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    all_memories: Dict[str, PartyMemory],
    entrepreneur_signals: Dict[str, Dict[str, Any]],
    investor_signals: Dict[str, Dict[str, Dict[str, Any]]],
    entrepreneur_pitches: Dict[str, Dict[str, Any]] | None = None,
) -> Tuple[str, str]:
    """Phase 1: Customer assesses experience and forecasts vendor behavior."""
    cust = state.customers[customer_id]
    system = (
        f"You are {persona['name']}.\n"
        f"{persona['persona']}\n\n"
        f"Assess your experience with **{startup_name}**. "
        f"How is the product? Do you trust the vendor? "
        f"What do you predict the startup and its investors will do?\n\n"
        f"Respond with ONLY a JSON object:\n"
        f'{{"experience_assessment": "<assessment in 2-3 sentences>", '
        f'"vendor_trust": "<low/medium/high>", '
        f'"risk_assessment": "<key risks>"}}'
    )
    e_sig = entrepreneur_signals.get(startup_name, {})
    e_sig_text = (
        f"  Signal: {e_sig.get('signal', '?')}\n"
        f"  Public message: \"{e_sig.get('public_message', '')}\""
    )
    # Include pitch if available
    pitch_text = ""
    if entrepreneur_pitches:
        pitch = entrepreneur_pitches.get(startup_name, {})
        if pitch:
            pitch_text = (
                f"\n## {startup_name}'s Pitch\n"
                f"  {pitch.get('pitch_narrative', 'No pitch.')}\n"
                f"  (Framing: {', '.join(pitch.get('framing_strategies', []))})"
            )

    inv_sigs = []
    for iid, per_startup in investor_signals.items():
        sig = per_startup.get(startup_name, {})
        if sig:
            inv_sigs.append(f"  - {iid}: {sig.get('signal', '?')}")
    inv_sig_text = "\n".join(inv_sigs) if inv_sigs else "  No investor signals visible."

    user = (
        f"{_turn_header(state)}\n"
        f"{_scenario_block(state.scenario)}\n"
        f"## Your Situation with {startup_name}\n{cust.to_verbal(startup_name)}\n\n"
        f"## {startup_name}'s Signal\n{e_sig_text}\n"
        f"{pitch_text}\n\n"
        f"## Investor Signals for {startup_name}\n{inv_sig_text}\n\n"
        f"{format_self_credibility(memory)}\n\n"
        f"{format_reputation_briefing(memory, all_memories, state.turn)}"
    )
    return system, user


def customer_decide(
    state: GameState,
    customer_id: str,
    startup_name: str,
    persona: Dict[str, Any],
    memory: PartyMemory,
    assessment: Dict[str, Any],
) -> Tuple[str, str]:
    """Phase 2: Customer signals and acts toward a startup."""
    options = verbal_options("customer")
    keys = action_keys("customer")
    system = (
        f"You are {persona['name']}.\n"
        f"{persona['persona']}\n\n"
        f"Decide your action for **{startup_name}** this quarter.\n"
        f"Choose a SIGNAL (visible to the startup) and an ACTUAL ACTION (what you really do).\n\n"
        f"Available actions:\n{options}\n\n"
        f"Respond with ONLY a JSON object. No markdown, no explanation.\n"
        f"Valid values for signal and action: {keys}\n"
        f'{{"signal": "<action key to signal>", '
        f'"feedback_to_startup": "<message to the startup>", '
        f'"action": "<action key you actually take>", '
        f'"reasoning": "<brief reasoning>"}}'
    )
    user = (
        f"{_turn_header(state)}\n"
        f"## Your Assessment of {startup_name}\n"
        f"Experience: {assessment.get('experience_assessment', '')}\n"
        f"Vendor trust: {assessment.get('vendor_trust', '')}\n"
        f"Risks: {assessment.get('risk_assessment', '')}\n\n"
        f"{format_self_credibility(memory)}"
    )
    return system, user
