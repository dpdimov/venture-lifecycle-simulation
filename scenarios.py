"""
Six market scenarios that shape the simulation environment.

Each scenario modifies base game parameters and provides narrative context
that is injected into LLM prompts.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict


@dataclass(frozen=True)
class Scenario:
    name: str
    slug: str
    description: str
    # Multipliers applied to base game parameters
    investor_capital_multiplier: float = 1.0
    customer_budget_multiplier: float = 1.0
    burn_rate_multiplier: float = 1.0
    quality_growth_multiplier: float = 1.0
    traction_growth_multiplier: float = 1.0
    # Narrative blurb shown to all parties each turn
    market_briefing: str = ""


SCENARIOS: Dict[str, Scenario] = {
    "baseline_saas": Scenario(
        name="Baseline SaaS",
        slug="baseline_saas",
        description="A normal B2B SaaS market. Moderate competition, steady demand, rational investors.",
        market_briefing=(
            "The market is stable. Enterprise software spending grows at 8% annually. "
            "Investors are looking for sustainable unit economics and clear paths to profitability. "
            "Customers evaluate products on ROI and reliability."
        ),
    ),
    "ai_gold_rush": Scenario(
        name="AI Gold Rush",
        slug="ai_gold_rush",
        description="Hype-driven AI market. Capital is abundant, valuations inflated, customers eager to adopt.",
        investor_capital_multiplier=2.0,
        customer_budget_multiplier=1.5,
        burn_rate_multiplier=1.3,
        quality_growth_multiplier=0.8,
        traction_growth_multiplier=1.5,
        market_briefing=(
            "AI is the hottest sector in a decade. Investors are flooding the space with capital, "
            "terrified of missing the next big thing. Customers are eager to adopt AI solutions "
            "even without proven ROI. Valuations are sky-high but so are expectations. "
            "Talent is expensive and hard to retain."
        ),
    ),
    "market_correction": Scenario(
        name="Market Correction",
        slug="market_correction",
        description="Economic downturn. Funding dries up, customers tighten budgets, survival mode.",
        investor_capital_multiplier=0.5,
        customer_budget_multiplier=0.6,
        burn_rate_multiplier=0.9,
        quality_growth_multiplier=1.0,
        traction_growth_multiplier=0.7,
        market_briefing=(
            "A market correction is underway. Interest rates have risen sharply, public market "
            "multiples have compressed, and venture funding has dropped 60% from peak. "
            "Customers are freezing new software purchases and renegotiating existing contracts. "
            "Runway is everything — survival is the new growth."
        ),
    ),
    "platform_disruption": Scenario(
        name="Platform Disruption",
        slug="platform_disruption",
        description="A major platform shift. Existing products face obsolescence, new opportunities emerge.",
        investor_capital_multiplier=1.2,
        customer_budget_multiplier=1.0,
        burn_rate_multiplier=1.2,
        quality_growth_multiplier=1.3,
        traction_growth_multiplier=0.9,
        market_briefing=(
            "A major platform shift is disrupting the industry. Legacy solutions are losing relevance "
            "as customers migrate to new paradigms. Startups that adapt quickly can capture enormous "
            "value, but the technical risk is high. Investors reward bold technical bets "
            "but punish execution failures harshly."
        ),
    ),
    "regulatory_gauntlet": Scenario(
        name="Regulatory Gauntlet",
        slug="regulatory_gauntlet",
        description="Heavy regulation incoming. Compliance costs rise, but barriers protect incumbents.",
        investor_capital_multiplier=0.8,
        customer_budget_multiplier=0.9,
        burn_rate_multiplier=1.4,
        quality_growth_multiplier=0.7,
        traction_growth_multiplier=0.8,
        market_briefing=(
            "New regulations are reshaping the industry. Compliance requirements are increasing costs "
            "and slowing product development. However, startups that achieve compliance first gain "
            "a durable moat. Customers prioritise vendors who can guarantee regulatory compliance. "
            "Investors are cautious but willing to back companies with clear compliance strategies."
        ),
    ),
    "network_effects_battle": Scenario(
        name="Network Effects Battle",
        slug="network_effects_battle",
        description="Winner-take-most market driven by network effects. Early traction compounds.",
        investor_capital_multiplier=1.5,
        customer_budget_multiplier=1.2,
        burn_rate_multiplier=1.5,
        quality_growth_multiplier=0.9,
        traction_growth_multiplier=1.4,
        market_briefing=(
            "This market exhibits strong network effects — the value of the product increases "
            "with each additional user. Early leaders can build insurmountable advantages, "
            "but the race to critical mass burns enormous capital. Investors understand this is "
            "a winner-take-most dynamic and will fund aggressively — but only the perceived leader. "
            "Customers gravitate toward the platform with the most participants."
        ),
    ),
}


def get_scenario(slug: str) -> Scenario:
    """Look up a scenario by slug."""
    if slug not in SCENARIOS:
        raise ValueError(f"Unknown scenario '{slug}'. Valid: {list(SCENARIOS.keys())}")
    return SCENARIOS[slug]


def list_scenarios() -> list[str]:
    """Return all available scenario slugs."""
    return list(SCENARIOS.keys())
