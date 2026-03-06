"""
Reputation and credibility tracking system.

Tracks the say-do gap for each party: what they signalled vs what they did.
Uses Kahneman-inspired peak-intensity decay — extreme betrayals fade slowly,
moderate inconsistencies fade fast.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class SayDoRecord:
    """One turn's signal vs action pair."""
    turn: int
    signal_key: str
    signal_value: int
    action_key: str
    action_value: int

    @property
    def gap(self) -> int:
        """Signed gap: positive means over-promised (said more than did)."""
        return self.signal_value - self.action_value

    @property
    def gap_magnitude(self) -> float:
        """Normalised absolute gap (0-1 scale, max gap is ~150)."""
        return min(abs(self.gap) / 150.0, 1.0)

    @property
    def is_betrayal(self) -> bool:
        """A betrayal = signalled positive intent, then acted very negatively."""
        return self.signal_value >= 0 and self.action_value <= -20


@dataclass
class BetrayalMemory:
    """A particularly memorable negative event."""
    turn: int
    description: str
    intensity: float  # 0-1, how severe
    source_party: str


@dataclass
class PartyMemory:
    """Full memory state for one party."""
    party_id: str
    credibility_score: float = 0.7  # starts optimistic
    say_do_history: List[SayDoRecord] = field(default_factory=list)
    betrayal_memories: List[BetrayalMemory] = field(default_factory=list)
    # Tracks credibility of OTHER parties as seen by this party
    perceived_credibility: Dict[str, float] = field(default_factory=dict)


# ── Kahneman Peak-Intensity Decay ───────────────────────────────────────────

def _peak_intensity_weight(record: SayDoRecord, current_turn: int) -> float:
    """
    Weight a past say-do record using peak-intensity decay.

    - Recent events matter more (temporal decay)
    - Extreme gaps decay SLOWER (peak-intensity effect)
    - Betrayals have a floor weight (they linger)
    """
    recency = current_turn - record.turn
    if recency <= 0:
        return 1.0

    # Base temporal decay: halve every 4 turns
    temporal_decay = math.exp(-0.17 * recency)

    # Peak-intensity modifier: extreme events resist decay
    intensity = record.gap_magnitude
    # Decay rate slowed by intensity (intense memories are stickier)
    adjusted_decay = temporal_decay ** (1.0 - 0.5 * intensity)

    # Betrayals have a minimum weight floor
    if record.is_betrayal:
        adjusted_decay = max(adjusted_decay, 0.15)

    return adjusted_decay


def compute_credibility(
    history: List[SayDoRecord],
    current_turn: int,
) -> float:
    """
    Compute credibility score (0-1) from say-do history.

    High credibility = consistently does what they signal.
    Low credibility = large or frequent gaps between signal and action.
    """
    if not history:
        return 0.7  # prior: mildly optimistic

    weighted_gaps = []
    total_weight = 0.0

    for record in history:
        w = _peak_intensity_weight(record, current_turn)
        weighted_gaps.append(record.gap_magnitude * w)
        total_weight += w

    if total_weight == 0:
        return 0.7

    avg_weighted_gap = sum(weighted_gaps) / total_weight
    # Invert: no gap → 1.0 credibility, max gap → 0.0
    credibility = 1.0 - avg_weighted_gap
    # Clamp with a small floor (even terrible actors get a sliver)
    return max(0.05, min(1.0, credibility))


def record_say_do(
    memory: PartyMemory,
    turn: int,
    signal_key: str,
    signal_value: int,
    action_key: str,
    action_value: int,
    current_turn: int,
) -> None:
    """Record a signal-action pair and update credibility."""
    record = SayDoRecord(
        turn=turn,
        signal_key=signal_key,
        signal_value=signal_value,
        action_key=action_key,
        action_value=action_value,
    )
    memory.say_do_history.append(record)

    # Check for betrayal
    if record.is_betrayal:
        memory.betrayal_memories.append(
            BetrayalMemory(
                turn=turn,
                description=(
                    f"Signalled '{signal_key}' but actually did '{action_key}'"
                ),
                intensity=record.gap_magnitude,
                source_party=memory.party_id,
            )
        )

    # Recompute credibility
    memory.credibility_score = compute_credibility(
        memory.say_do_history, current_turn
    )


def update_perceived_credibility(
    observer: PartyMemory,
    target_id: str,
    target_history: List[SayDoRecord],
    current_turn: int,
) -> None:
    """Update how *observer* perceives *target*'s credibility."""
    observer.perceived_credibility[target_id] = compute_credibility(
        target_history, current_turn
    )


def format_reputation_briefing(
    observer: PartyMemory,
    all_memories: Dict[str, PartyMemory],
    current_turn: int,
) -> str:
    """
    Generate a verbal reputation briefing for the observer.

    Shows how credible other parties appear, plus any betrayal memories.
    """
    lines = ["## Reputation Intelligence\n"]

    for pid, mem in all_memories.items():
        if pid == observer.party_id:
            continue
        cred = compute_credibility(mem.say_do_history, current_turn)
        cred_word = (
            "very unreliable"
            if cred < 0.3
            else "somewhat unreliable"
            if cred < 0.5
            else "moderately reliable"
            if cred < 0.7
            else "reliable"
            if cred < 0.9
            else "highly reliable"
        )
        lines.append(f"- **{pid}**: {cred_word}")

        # Include relevant betrayals this observer would remember
        recent_betrayals = [
            b
            for b in mem.betrayal_memories
            if _peak_intensity_weight(
                SayDoRecord(b.turn, "", 0, "", -30), current_turn
            )
            > 0.1
        ]
        for b in recent_betrayals[-2:]:  # show at most 2 recent
            lines.append(f"  - Turn {b.turn}: {b.description}")

    if len(lines) == 1:
        lines.append("No reputation data available yet.")

    return "\n".join(lines)


def format_self_credibility(memory: PartyMemory) -> str:
    """Verbal description of a party's own credibility track record."""
    cred = memory.credibility_score
    if cred >= 0.8:
        return "Your track record is strong — others generally trust your commitments."
    elif cred >= 0.6:
        return "Your credibility is moderate — you have mostly followed through on signals."
    elif cred >= 0.4:
        return "Your credibility is damaged — there have been notable gaps between your words and actions."
    else:
        return "Your credibility is very low — others are unlikely to trust your commitments."
