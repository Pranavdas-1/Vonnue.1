"""
ahp_module.py — Analytic Hierarchy Process (AHP) weight derivation.

Given a pairwise comparison matrix (Saaty scale 1–9), computes:
 - Priority vector (normalised weights)
 - λ_max (principal eigenvalue)
 - Consistency Index (CI)
 - Consistency Ratio (CR)  [should be ≤ 0.10]

Reference random consistency indices (Saaty, 1980):
  n:  1    2    3    4    5    6    7    8    9    10
  RI: 0.00 0.00 0.58 0.90 1.12 1.24 1.32 1.41 1.45 1.49
"""

from __future__ import annotations
import math
from app.models import AHPRequest, AHPResponse, CRITERIA_KEYS

# Saaty random consistency index table
_RI: dict[int, float] = {
    1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
    6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49,
}

_CONSISTENCY_THRESHOLD = 0.10


def _geometric_mean(row: list[float]) -> float:
    """Geometric mean of a list of positive floats."""
    product = 1.0
    for v in row:
        product *= v
    return product ** (1.0 / len(row))


def compute_ahp_weights(request: AHPRequest) -> AHPResponse:
    """
    Derive weights and consistency metrics from an n×n pairwise matrix.

    Steps:
    1. Compute geometric mean of each row.
    2. Normalise geometric means → priority vector (weights).
    3. Compute weighted sum vector Aw.
    4. Compute λ_max = mean(Aw_i / w_i).
    5. CI = (λ_max - n) / (n - 1).
    6. CR = CI / RI[n].
    """
    n = len(request.criteria)
    matrix = request.matrix

    # Step 1 & 2: Geometric mean + normalise
    geo_means = [_geometric_mean(row) for row in matrix]
    total_geo = sum(geo_means)
    weights = [gm / total_geo for gm in geo_means]

    # Step 3: Weighted sum vector (matrix × weight vector)
    weighted_sum = []
    for i in range(n):
        ws = sum(matrix[i][j] * weights[j] for j in range(n))
        weighted_sum.append(ws)

    # Step 4: λ_max
    lambda_values = [weighted_sum[i] / weights[i] for i in range(n) if weights[i] > 0]
    lambda_max = float(sum(lambda_values) / len(lambda_values) if lambda_values else 0.0)

    # Step 5: CI
    ci = float((lambda_max - n) / (n - 1) if n > 1 else 0.0)

    # Step 6: CR
    ri = float(_RI.get(n, 1.49))   # fallback for n > 10
    cr = float(ci / ri if ri > 0 else 0.0)

    is_consistent = cr <= _CONSISTENCY_THRESHOLD
    warning = None if is_consistent else (
        f"Consistency Ratio CR = {cr:.4f} > {_CONSISTENCY_THRESHOLD}. "
        "Please revise your pairwise comparisons to reduce inconsistency."
    )

    # Map weights to criterion keys
    weight_map = {
        request.criteria[i]: float(round(weights[i], 6))
        for i in range(n)
    }
    # Fill zero weights for criteria not in the matrix
    for key in CRITERIA_KEYS:
        if key not in weight_map:
            weight_map[key] = 0.0

    return AHPResponse(
        weights=weight_map,
        lambda_max=round(lambda_max, 6),
        consistency_index=round(ci, 6),
        consistency_ratio=round(cr, 6),
        is_consistent=is_consistent,
        warning=warning,
    )
