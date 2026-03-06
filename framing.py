"""
Framing Strategy Tracker for entrepreneur pitch narratives.

Tracks which rhetorical strategies each entrepreneur uses per turn,
based on the framing taxonomy from Ramoglou et al. (JBV 2026):

1. Call-to-Action — urgency, "act now" language
2. Impact — measurable outcomes, ROI, long-term viability
3. Visionary — bold futures, inspiration, novelty
4. Collective — inclusivity, shared purpose, community
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

VALID_STRATEGIES = {"call_to_action", "impact", "visionary", "collective"}

STRATEGY_LABELS = {
    "call_to_action": "Call-to-Action",
    "impact": "Impact",
    "visionary": "Visionary",
    "collective": "Collective",
}


@dataclass
class FramingTracker:
    """Accumulates per-entrepreneur framing history across turns."""

    entrepreneur_id: str
    startup_name: str
    # turn -> list of strategy keys used that turn
    history: Dict[int, List[str]] = field(default_factory=dict)

    def record_framing(self, turn: int, strategies: List[str]) -> None:
        """Record which framing strategies were used in a given turn."""
        cleaned = [s.strip().lower().replace("-", "_").replace(" ", "_")
                   for s in strategies]
        valid = [s for s in cleaned if s in VALID_STRATEGIES]
        self.history[turn] = valid if valid else ["impact"]  # default fallback

    def format_framing_history(self) -> str:
        """Verbal summary of framing history for inclusion in prompts."""
        if not self.history:
            return "No pitch history yet."
        lines = []
        for turn in sorted(self.history):
            labels = [STRATEGY_LABELS.get(s, s) for s in self.history[turn]]
            lines.append(f"  Quarter {turn}: {', '.join(labels)}")
        return "Your past framing strategies:\n" + "\n".join(lines)

    def compute_framing_stats(self) -> Dict[str, Any]:
        """Compute summary statistics for end-of-run analysis."""
        freq: Dict[str, int] = {s: 0 for s in VALID_STRATEGIES}
        total = 0
        for strategies in self.history.values():
            for s in strategies:
                freq[s] = freq.get(s, 0) + 1
                total += 1

        pct = {s: round(c / total, 3) if total else 0.0 for s, c in freq.items()}

        # Track strategy shifts: turns where the set of strategies changed
        turns = sorted(self.history)
        shifts = []
        for i in range(1, len(turns)):
            prev = set(self.history[turns[i - 1]])
            curr = set(self.history[turns[i]])
            if prev != curr:
                shifts.append({
                    "from_turn": turns[i - 1],
                    "to_turn": turns[i],
                    "old": sorted(prev),
                    "new": sorted(curr),
                })

        return {
            "entrepreneur_id": self.entrepreneur_id,
            "startup_name": self.startup_name,
            "frequency": freq,
            "percentage": pct,
            "total_uses": total,
            "num_turns": len(self.history),
            "shifts": shifts,
        }


def save_framing_analysis(
    trackers: Dict[str, FramingTracker],
    output_path: Path,
) -> None:
    """Save end-of-run framing analysis JSON."""
    analysis = {
        eid: tracker.compute_framing_stats()
        for eid, tracker in trackers.items()
    }
    with open(output_path, "w") as f:
        json.dump(analysis, f, indent=2)
