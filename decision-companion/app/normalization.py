"""
normalization.py — Min-max normalization for benefit and cost criteria.

All normalization is done across the speaker set so scores are relative.
Edge case: if min == max (all speakers identical on a criterion) → score = 0.5.
"""

from __future__ import annotations
from app.models import CRITERIA_REGISTRY, CriterionType


def normalize_speakers(
    speakers_values: list[dict[str, float]]
) -> list[dict[str, float]]:
    """
    Given a list of {criterion_key: raw_value} dicts (one per speaker),
    return a list of {criterion_key: normalized_score} dicts.

    Benefit criteria: norm = (v - min) / (max - min)
    Cost criteria:    norm = (max - v) / (max - min)
    Tie (min == max): norm = 0.5
    """
    if not speakers_values:
        return []

    # Build type lookup
    type_map: dict[str, CriterionType] = {
        c.key: c.criterion_type for c in CRITERIA_REGISTRY
    }

    # Collect all keys
    keys = list(speakers_values[0].keys())

    # Compute min/max per criterion
    col_min: dict[str, float] = {}
    col_max: dict[str, float] = {}
    for key in keys:
        vals = [sv[key] for sv in speakers_values]
        col_min[key] = min(vals)
        col_max[key] = max(vals)

    normalized: list[dict[str, float]] = []
    for sv in speakers_values:
        normed: dict[str, float] = {}
        for key in keys:
            v = sv[key]
            lo, hi = col_min[key], col_max[key]
            if hi == lo:
                norm_val = 0.5  # all speakers identical → neutral
            else:
                ctype = type_map.get(key, CriterionType.BENEFIT)
                if ctype == CriterionType.BENEFIT:
                    norm_val = (v - lo) / (hi - lo)
                else:  # COST: invert
                    norm_val = (hi - v) / (hi - lo)
            normed[key] = round(norm_val, 6)
        normalized.append(normed)

    return normalized
