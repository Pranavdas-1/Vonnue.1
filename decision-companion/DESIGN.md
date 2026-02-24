# Design Document — Speaker Decision Companion System

## 1. Architecture Overview

The system follows a strict separation of concerns across six core modules:

```
Input (JSON)
    │
    ▼
models.py          ← Pydantic models: Speaker, Criteria, Weights, PenaltyConfig
    │
    ├──► normalization.py     ← Min-max normalization per criterion
    │
    ├──► penalty_engine.py    ← Rule-based penalty deduction
    │
    ├──► scoring_engine.py    ← Weighted sum + penalty integration + ranking
    │
    ├──► explanation_engine.py ← Deterministic, rule-based text explanations
    │
    └──► ahp_module.py        ← Optional: AHP pairwise → weights + CR check

Output: Ranked list with scores, breakdown, penalties, explanations
```

## 2. Decision Method: Weighted Scoring Model (WSM)

**Why WSM over pure AHP?**  
AHP is excellent for deriving weights from expert comparisons, but for per-speaker scoring, WSM with normalization is more transparent and computationally sound. We support both:

- **Mode A (default)**: User provides weights manually → WSM applied
- **Mode B (AHP)**: User provides pairwise comparison matrix → AHP derives weights → WSM applied

### WSM Formula

```
FinalScore(s) = Σ [ w_i * norm_i(s) ] - Σ penalties(s)
```

Where:
- `w_i`      = weight for criterion i (user-defined or AHP-derived, sums to 1)
- `norm_i(s)` = normalized score [0,1] for speaker s on criterion i
- `penalties(s)` = sum of all applicable penalty deductions (as fraction of total)

## 3. Normalization Strategy

### Benefit Criteria (higher = better)
```
norm = (value - min) / (max - min)
```

### Cost Criteria (lower = better)
```
norm = (max - value) / (max - min)
```

**Criteria classification:**

| Criterion | Type |
|-----------|------|
| Brand Priority | Benefit (ordinal 1–5) |
| Sound Clarity | Benefit (1–10) |
| Distortion at Max Volume | **Cost** (lower = better) |
| Aesthetics | Benefit (1–10) |
| Size | Configurable |
| Orientation Support | Benefit (enum: 0=portrait, 1=landscape, 2=both) |
| Heaviness | **Cost** (lower = better) |
| Battery Backup (tested hours) | Benefit |
| Multi-pairing Support | Benefit (boolean 0/1) |
| Bass Quality | Benefit (1–10) |
| Accessories | Benefit (count) |
| IP Rating | Benefit (numeric IPxx) |
| Charging Type | Benefit (USB-C=2, USB-A=1, micro-USB=0) |
| Charging Wattage | Benefit |
| Number of Drivers | Benefit |
| Durability | Benefit (1–10) |
| Bluetooth Version | Benefit |
| App Support | Benefit (boolean 0/1) |

## 4. Penalty Engine Design

Penalties are expressed as additive deductions on the final score.

Each penalty rule has:
```json
{
  "id": "battery_volume_claim",
  "description": "Battery claimed at 50–60% volume only",
  "deduction": 0.15,
  "enabled": true
}
```

**Built-in penalty rules:**

| Rule ID | Trigger | Deduction |
|---------|---------|-----------|
| `battery_volume_claim` | `battery_at_low_volume = true` | −0.15 |
| `clarity_degradation` | `known_clarity_drop = true` | −0.12 |
| `old_bluetooth` | `bluetooth_version < 5.0` | −0.10 |
| `micro_usb` | `charging_type = "micro-usb"` | −0.08 |
| `no_usb_c` | `charging_type != "usb-c"` | −0.05 |

Penalties stack additively and are capped at 0.50 max total deduction per speaker to avoid negative scores.

## 5. AHP Module Design

When the user provides a pairwise comparison matrix:

1. **Construct matrix** from user comparisons (e.g., Criterion A vs B on 1–9 Saaty scale)
2. **Compute priority vector** via geometric mean of rows, then normalize
3. **Compute Consistency Ratio (CR)**:
   - CR = CI / RI where CI = (λ_max - n) / (n - 1)
   - If CR > 0.10: warn user (matrix is inconsistent)
4. **Output derived weights** → passed to WSM scoring

## 6. Explanation Engine

The explanation engine is **100% deterministic** — no LLM/AI involved.

Rules:
- Speaker at rank 1: "Scored highest due to strong performance in [top 3 criteria by weighted contribution]"
- Penalty present: "Penalized for [penalty description]"
- Cost criterion: "Lower [criterion] contributed positively as it is a cost criterion"
- Weight 0: Criterion excluded from ranking

Output format per speaker:
```
[Rank #1] Brand X Model Y — Score: 0.847
  ✔ Top contributors: Sound Clarity (0.18), Battery (0.14), IP Rating (0.11)
  ⚠ Penalties applied: Battery volume claim (−0.15)
  ✘ Weaknesses: High distortion at max volume
  → Ranked #1 because it outperformed others on the highest-weighted criteria
     despite a battery specification penalty.
```

## 7. API Design

### POST /api/rank
Input:
```json
{
  "speakers": [...],
  "weights": {...},
  "penalties_config": {...},
  "normalize": true
}
```

Output:
```json
{
  "rankings": [
    {
      "rank": 1,
      "speaker": {...},
      "final_score": 0.847,
      "weighted_breakdown": {...},
      "penalty_breakdown": [...],
      "explanation": "..."
    }
  ]
}
```

### POST /api/ahp/weights
Input: Pairwise matrix + criteria names  
Output: Derived weights + consistency ratio

## 8. Extensibility

- Add new criteria: add entry to `CRITERIA_REGISTRY` in `models.py`
- Add new penalties: add entry to `DEFAULT_PENALTIES` in `penalty_engine.py`
- New scoring modes: extend `scoring_engine.py` with new strategy
