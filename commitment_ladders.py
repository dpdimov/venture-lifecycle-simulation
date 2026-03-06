"""
Commitment ladders for all three party types.

Each ladder maps a numeric commitment level to a verbal label shown to LLMs.
Numeric values stay hidden in the game engine; only labels are surfaced.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

# ── Entrepreneur Ladder (13 rungs: -50 to 100) ──────────────────────────────

ENTREPRENEUR_LADDER: List[Tuple[int, str, str]] = [
    (-50, "abandon_venture", "Abandon Venture — shut down operations, liquidate assets"),
    (-40, "announce_failure", "Announce Failure — publicly acknowledge the venture has failed"),
    (-30, "desperate_pivot", "Desperate Pivot — radical last-ditch change of direction"),
    (-20, "significant_cutbacks", "Significant Cutbacks — lay off staff, slash burn rate"),
    (-10, "reduce_scope", "Reduce Scope — narrow focus, delay roadmap"),
    (0, "maintain_course", "Maintain Course — continue current trajectory, no big changes"),
    (10, "modest_expansion", "Modest Expansion — small hiring push, incremental product work"),
    (20, "accelerate_development", "Accelerate Development — speed up roadmap, add key hires"),
    (30, "aggressive_growth", "Aggressive Growth — ramp spending, chase market share"),
    (40, "bold_bet", "Bold Bet — big feature launch or new market entry"),
    (60, "major_pivot", "Major Pivot — fundamental business model change"),
    (80, "blitz_scaling", "Blitz Scaling — burn cash for hyper-growth"),
    (100, "moonshot_promise", "Moonshot Promise — promise transformational outcomes"),
]

# ── Investor Ladder (13 rungs: -50 to 100) ───────────────────────────────────

INVESTOR_LADDER: List[Tuple[int, str, str]] = [
    (-50, "demand_liquidation", "Demand Liquidation — force shutdown, recover capital"),
    (-40, "fire_founders", "Fire Founders — replace leadership team"),
    (-30, "force_down_round", "Force Down Round — dilute founders, reprice equity"),
    (-20, "reduce_commitment", "Reduce Commitment — cut follow-on funding"),
    (-10, "express_concern", "Express Concern — signal dissatisfaction to founders"),
    (0, "passive_monitoring", "Passive Monitoring — maintain current position, observe"),
    (10, "offer_guidance", "Offer Guidance — provide strategic advice, make introductions"),
    (20, "increase_support", "Increase Support — modest follow-on investment"),
    (30, "strong_backing", "Strong Backing — significant additional funding"),
    (40, "lead_next_round", "Lead Next Round — lead a new funding round"),
    (60, "strategic_partnership", "Strategic Partnership — bring corporate resources to bear"),
    (80, "double_down", "Double Down — massive follow-on at premium valuation"),
    (100, "controlling_investment", "Controlling Investment — take board control, all-in bet"),
]

# ── Customer Ladder (11 rungs: -50 to 100) ───────────────────────────────────

CUSTOMER_LADDER: List[Tuple[int, str, str]] = [
    (-50, "public_rejection", "Public Rejection — publicly criticise, warn others away"),
    (-40, "cancel_contract", "Cancel Contract — terminate relationship, seek alternatives"),
    (-30, "reduce_usage", "Reduce Usage — scale back adoption, explore competitors"),
    (-20, "express_dissatisfaction", "Express Dissatisfaction — complain, demand improvements"),
    (-10, "cautious_evaluation", "Cautious Evaluation — trial with reservations"),
    (0, "status_quo", "Status Quo — continue current usage level, no change"),
    (10, "increased_engagement", "Increased Engagement — expand usage, provide feedback"),
    (20, "upgrade_commitment", "Upgrade Commitment — buy premium tier, longer contract"),
    (30, "champion_internally", "Champion Internally — advocate for wider adoption"),
    (60, "strategic_dependency", "Strategic Dependency — build core workflows around product"),
    (100, "all_in_dependency", "All-In Dependency — bet business processes on this vendor"),
]

LADDERS = {
    "entrepreneur": ENTREPRENEUR_LADDER,
    "investor": INVESTOR_LADDER,
    "customer": CUSTOMER_LADDER,
}


@dataclass(frozen=True)
class CommitmentRung:
    value: int
    key: str
    description: str


def get_ladder(party_type: str) -> List[CommitmentRung]:
    """Return the commitment ladder for a party type as CommitmentRung objects."""
    raw = LADDERS[party_type]
    return [CommitmentRung(value=v, key=k, description=d) for v, k, d in raw]


def get_rung_by_key(party_type: str, key: str) -> CommitmentRung:
    """Look up a rung by its key name."""
    for v, k, d in LADDERS[party_type]:
        if k == key:
            return CommitmentRung(value=v, key=k, description=d)
    valid = [k for _, k, _ in LADDERS[party_type]]
    raise ValueError(f"Unknown action '{key}' for {party_type}. Valid: {valid}")


def get_rung_by_value(party_type: str, value: int) -> CommitmentRung:
    """Return the rung whose numeric value is closest to *value*."""
    ladder = LADDERS[party_type]
    best = min(ladder, key=lambda r: abs(r[0] - value))
    return CommitmentRung(value=best[0], key=best[1], description=best[2])


def verbal_options(party_type: str) -> str:
    """Return a formatted string of all options for prompt injection."""
    lines: List[str] = []
    for v, k, d in LADDERS[party_type]:
        lines.append(f"  - {k}: {d}")
    return "\n".join(lines)


def action_keys(party_type: str) -> List[str]:
    """Return the list of valid action key strings."""
    return [k for _, k, _ in LADDERS[party_type]]
