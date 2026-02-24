"""
scoring_engine.py — Weighted Scoring Model (WSM) core engine.

Orchestrates: normalization → weighted sum → penalty deduction → ranking.
"""

from __future__ import annotations
from app.models import (
    RankRequest, RankResponse, SpeakerResult, Speaker,
    Weights, PenaltyConfig, CRITERIA_REGISTRY
)
from app.normalization import normalize_speakers
from app.penalty_engine import compute_penalties


# ---------------------------------------------------------------------------
# Label lookup for explanations
# ---------------------------------------------------------------------------
_LABEL: dict[str, str] = {c.key: c.label for c in CRITERIA_REGISTRY}


# ---------------------------------------------------------------------------
# Core scoring
# ---------------------------------------------------------------------------

def rank_speakers(request: RankRequest) -> RankResponse:
    """
    Full scoring pipeline:
    1. Extract raw values per speaker.
    2. Normalise across the speaker set.
    3. Apply weight multipliers per criterion.
    4. Compute and subtract penalties.
    5. Sort by final score descending.
    6. Build structured result objects.
    """
    speakers: list[Speaker] = request.speakers
    weights: Weights = request.weights
    penalty_cfg: PenaltyConfig = request.penalty_config

    # Step 1 — Raw values
    raw_values: list[dict[str, float]] = [s.criteria_values() for s in speakers]

    # Step 2 — Normalisation
    normalised: list[dict[str, float]] = normalize_speakers(raw_values)

    # Steps 3 & 4 — Weighted scores and penalties
    intermediates: list[dict] = []
    for idx, speaker in enumerate(speakers):
        norm = normalised[idx]
        weight_dict = weights.as_dict()

        # Weighted breakdown per criterion
        weighted: dict[str, float] = {
            key: round(norm[key] * weight_dict[key], 6)
            for key in norm
        }
        raw_weighted_score = sum(weighted.values())

        # Penalties
        penalty_details, total_penalty = compute_penalties(speaker, penalty_cfg)

        final_score = max(0.0, raw_weighted_score - total_penalty)

        intermediates.append({
            "speaker": speaker,
            "weighted_breakdown": weighted,
            "raw_weighted_score": round(raw_weighted_score, 6),
            "penalty_breakdown": penalty_details,
            "total_penalty": total_penalty,
            "final_score": round(final_score, 6),
        })

    # Step 5 — Sort descending by final_score
    intermediates.sort(key=lambda x: x["final_score"], reverse=True)

    # Step 6 — Build results with explanation
    from app.explanation_engine import generate_explanation  # late import avoids circular

    results: list[SpeakerResult] = []
    for rank_idx, item in enumerate(intermediates, start=1):
        spk: Speaker = item["speaker"]
        top_contributors = _top_contributors(item["weighted_breakdown"], n=3)
        explanation = generate_explanation(
            rank=rank_idx,
            speaker=spk,
            weighted_breakdown=item["weighted_breakdown"],
            penalty_details=item["penalty_breakdown"],
            total_penalty=item["total_penalty"],
            final_score=item["final_score"],
            raw_weighted_score=item["raw_weighted_score"],
            top_contributors=top_contributors,
        )
        results.append(SpeakerResult(
            rank=rank_idx,
            speaker_name=spk.name,
            brand=spk.brand,
            final_score=item["final_score"],
            raw_weighted_score=item["raw_weighted_score"],
            total_penalty=item["total_penalty"],
            weighted_breakdown=item["weighted_breakdown"],
            penalty_breakdown=item["penalty_breakdown"],
            top_contributors=top_contributors,
            explanation=explanation,
        ))

    return RankResponse(
        rankings=results,
        total_speakers_evaluated=len(speakers),
    )


def _top_contributors(weighted_breakdown: dict[str, float], n: int = 3) -> list[str]:
    """Return the top-n criterion keys by weighted score contribution, highest first."""
    sorted_items = sorted(weighted_breakdown.items(), key=lambda kv: kv[1], reverse=True)
    return [_LABEL.get(k, k) for k, _ in sorted_items[:n]]
