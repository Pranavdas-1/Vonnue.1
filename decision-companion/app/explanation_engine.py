"""
explanation_engine.py — 100% deterministic, rule-based explanation generator.

No AI/LLM involved. Explanations are derived purely from score data and rules.
"""

from __future__ import annotations
from app.models import PenaltyDetail, Speaker, CRITERIA_REGISTRY

_LABEL: dict[str, str] = {c.key: c.label for c in CRITERIA_REGISTRY}


def generate_explanation(
    rank: int,
    speaker: Speaker,
    weighted_breakdown: dict[str, float],
    penalty_details: list[PenaltyDetail],
    total_penalty: float,
    final_score: float,
    raw_weighted_score: float,
    top_contributors: list[str],
) -> str:
    """
    Generate a structured, human-readable explanation for a speaker's ranking.

    Format:
      [Rank #N] Speaker Name — Score: X.XXX
        ✔ Top contributors: ...
        ⚠ Penalties: ...
        → Why this rank: ...
    """
    lines: list[str] = []

    # --- Rank header ---
    rank_label = _ordinal(rank)
    lines.append(f"Ranked {rank_label} with a final score of {final_score:.4f}.")

    # --- Top contributing criteria ---
    if top_contributors:
        top_str = ", ".join(top_contributors)
        lines.append(f"Strongest criteria: {top_str}.")

    # --- Penalty commentary ---
    if penalty_details:
        pen_lines = [f"  • {p.description} (−{p.deduction:.0%})" for p in penalty_details]
        lines.append(f"Penalties applied (total −{total_penalty:.0%}):")
        lines.extend(pen_lines)
    else:
        lines.append("No penalties applied — all specifications appear reliable.")

    # --- Rank-specific narrative ---
    if rank == 1:
        lines.append(
            _rank1_narrative(top_contributors, penalty_details, raw_weighted_score, final_score)
        )
    elif rank == 2:
        lines.append(
            "Ranked 2nd — strong overall performer but narrowly outscored by the top-ranked speaker "
            "on one or more high-weight criteria."
        )
    else:
        lines.append(
            f"Ranked {rank_label} — performed below average on enough high-weight criteria to "
            "fall behind the top contenders."
        )

    # --- Weak criterion note ---
    weakest_key, weakest_val = min(weighted_breakdown.items(), key=lambda kv: kv[1])
    weakest_label = _LABEL.get(weakest_key, weakest_key)
    lines.append(f"Lowest-contributing criterion: {weakest_label} (score: {weakest_val:.4f}).")

    return " ".join(lines)


def _rank1_narrative(
    top_contributors: list[str],
    penalty_details: list[PenaltyDetail],
    raw_weighted_score: float,
    final_score: float,
) -> str:
    if not penalty_details:
        return (
            f"Top-ranked because it led in the highest-weight criteria "
            f"({', '.join(top_contributors)}) with no specification penalties."
        )
    gap = raw_weighted_score - final_score
    return (
        f"Top-ranked despite {len(penalty_details)} penalty(ies) (−{gap:.4f} total). "
        f"Its strength in {', '.join(top_contributors)} was sufficient to overcome the deductions."
    )


def _ordinal(n: int) -> str:
    suffixes = {1: "st", 2: "nd", 3: "rd"}
    suffix = suffixes.get(n if n < 20 else n % 10, "th")
    return f"{n}{suffix}"
