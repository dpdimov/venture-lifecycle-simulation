"""
Victory scoring per party type.

Computes a final score for each party at the end of the simulation,
reflecting how well they achieved their type-specific goals.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from game_state import GameState, StartupState, InvestorState, CustomerState


@dataclass
class PartyScore:
    party_id: str
    party_type: str
    name: str
    total_score: float
    breakdown: Dict[str, float]
    rank: int = 0  # filled in after sorting


def score_entrepreneur(
    startup: StartupState,
    entrepreneur_id: str,
    credibility: float,
    max_turns: int,
) -> PartyScore:
    """
    Entrepreneur scoring:
    - Survival bonus (0-20): longer survival → more points
    - Product quality (0-25): final quality score
    - Market traction (0-25): final traction score
    - Valuation multiple (0-20): final valuation / total funding
    - Credibility bonus (0-10): reputation
    """
    breakdown: Dict[str, float] = {}

    # Survival: 1 point per turn survived, max 20
    if startup.is_alive:
        survival_turns = max_turns
    else:
        survival_turns = startup.death_turn or 0
    breakdown["survival"] = min(20.0, survival_turns)

    # Product quality (0-25)
    breakdown["product_quality"] = startup.product_quality * 25.0

    # Market traction (0-25)
    breakdown["market_traction"] = startup.market_traction * 25.0

    # Valuation multiple (0-20)
    if startup.total_funding_received > 0:
        multiple = startup.valuation / startup.total_funding_received
        breakdown["valuation_multiple"] = min(20.0, multiple * 2.0)
    else:
        # Bootstrapped: bonus for not needing funding
        breakdown["valuation_multiple"] = 10.0 if startup.is_alive else 0.0

    # Credibility (0-10)
    breakdown["credibility"] = credibility * 10.0

    # Exit bonus
    if startup.exit_turn is not None:
        breakdown["exit_bonus"] = 15.0
    else:
        breakdown["exit_bonus"] = 0.0

    total = sum(breakdown.values())
    return PartyScore(
        party_id=entrepreneur_id,
        party_type="entrepreneur",
        name=startup.name,
        total_score=round(total, 2),
        breakdown={k: round(v, 2) for k, v in breakdown.items()},
    )


def score_investor(
    investor: InvestorState,
    state: GameState,
    credibility: float,
) -> PartyScore:
    """
    Investor scoring:
    - Portfolio return (0-40): portfolio value / capital deployed
    - Capital preservation (0-20): capital remaining / starting capital
    - Portfolio diversity (0-15): number of successful investments
    - Credibility (0-10): reputation
    - Picking winners (0-15): bonus for backing startups that survived/exited
    """
    breakdown: Dict[str, float] = {}

    total_capital = investor.capital_available + investor.capital_deployed

    # Portfolio return
    if investor.capital_deployed > 0:
        roi = investor.portfolio_value / investor.capital_deployed
        breakdown["portfolio_return"] = min(40.0, roi * 10.0)
    else:
        breakdown["portfolio_return"] = 5.0  # didn't invest = meh

    # Capital preservation
    if total_capital > 0:
        preservation = investor.capital_available / total_capital
        breakdown["capital_preservation"] = preservation * 20.0
    else:
        breakdown["capital_preservation"] = 0.0

    # Portfolio diversity
    living_investments = sum(
        1
        for sname in investor.ownership_stakes
        if state.startups.get(sname, StartupState(name="", entrepreneur_id="")).is_alive
    )
    breakdown["portfolio_diversity"] = min(15.0, living_investments * 5.0)

    # Picking winners
    winner_bonus = 0.0
    for sname, stake in investor.ownership_stakes.items():
        su = state.startups.get(sname)
        if su and su.is_alive and su.market_traction > 0.5:
            winner_bonus += 7.5
    breakdown["picking_winners"] = min(15.0, winner_bonus)

    # Credibility
    breakdown["credibility"] = credibility * 10.0

    total = sum(breakdown.values())
    return PartyScore(
        party_id=investor.investor_id,
        party_type="investor",
        name=investor.name,
        total_score=round(total, 2),
        breakdown={k: round(v, 2) for k, v in breakdown.items()},
    )


def score_customer(
    customer: CustomerState,
    state: GameState,
    credibility: float,
) -> PartyScore:
    """
    Customer scoring:
    - Satisfaction (0-30): how happy they ended up
    - Value obtained (0-25): adoption * product quality of adopted products
    - Budget efficiency (0-20): value obtained per dollar spent
    - Credibility (0-10): reputation
    - Avoided disasters (0-15): bonus for not being dependent on dead startups
    """
    breakdown: Dict[str, float] = {}

    # Satisfaction
    breakdown["satisfaction"] = customer.satisfaction * 30.0

    # Value obtained: weighted sum of adoption * quality
    value = 0.0
    for sname, adoption in customer.adoption_levels.items():
        su = state.startups.get(sname)
        if su and su.is_alive:
            value += adoption * su.product_quality
    breakdown["value_obtained"] = min(25.0, value * 25.0)

    # Budget efficiency
    spent = 200_000 - customer.budget_remaining  # rough estimate
    if spent > 0 and value > 0:
        efficiency = value / (spent / 100_000)
        breakdown["budget_efficiency"] = min(20.0, efficiency * 10.0)
    else:
        breakdown["budget_efficiency"] = 10.0  # didn't spend = neutral

    # Credibility
    breakdown["credibility"] = credibility * 10.0

    # Avoided disasters: lose points for dependency on dead startups
    disaster_penalty = 0.0
    for sname, adoption in customer.adoption_levels.items():
        su = state.startups.get(sname)
        if su and not su.is_alive and adoption > 0.3:
            disaster_penalty += adoption * 15.0
    breakdown["avoided_disasters"] = max(0.0, 15.0 - disaster_penalty)

    total = sum(breakdown.values())
    return PartyScore(
        party_id=customer.customer_id,
        party_type="customer",
        name=customer.name,
        total_score=round(total, 2),
        breakdown={k: round(v, 2) for k, v in breakdown.items()},
    )


def compute_all_scores(
    state: GameState,
    memories: Dict[str, "PartyMemory"],  # type: ignore
    max_turns: int,
) -> List[PartyScore]:
    """Score all parties and rank them within their type."""
    from memory import PartyMemory

    scores: List[PartyScore] = []

    # Entrepreneurs
    for sname, startup in state.startups.items():
        eid = startup.entrepreneur_id
        cred = memories.get(eid, PartyMemory(party_id=eid)).credibility_score
        scores.append(score_entrepreneur(startup, eid, cred, max_turns))

    # Investors
    for iid, inv in state.investors.items():
        cred = memories.get(iid, PartyMemory(party_id=iid)).credibility_score
        scores.append(score_investor(inv, state, cred))

    # Customers
    for cid, cust in state.customers.items():
        cred = memories.get(cid, PartyMemory(party_id=cid)).credibility_score
        scores.append(score_customer(cust, state, cred))

    # Rank within each type
    for ptype in ("entrepreneur", "investor", "customer"):
        typed = [s for s in scores if s.party_type == ptype]
        typed.sort(key=lambda s: s.total_score, reverse=True)
        for rank, s in enumerate(typed, 1):
            s.rank = rank

    return scores
