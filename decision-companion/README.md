# Speaker Decision Companion System

A deterministic, explainable decision-support system for comparing and ranking Bluetooth speakers based on weighted criteria.

## Features

- **20 configurable criteria** (benefit and cost types)
- **Weighted Scoring Model** with min-max normalization
- **AHP module** for deriving weights from pairwise comparisons
- **Penalty system** for misleading specs (battery volume claims, old BT, micro-USB, etc.)
- **Rule-based explanation engine** — no AI used
- **Dynamic JSON input** — no hardcoded speakers

## Project Structure

```
decision-companion/
├── app/
│   ├── main.py               # FastAPI app + routes
│   ├── models.py             # Pydantic data models
│   ├── normalization.py      # Min-max normalization
│   ├── penalty_engine.py     # Configurable penalty rules
│   ├── scoring_engine.py     # Weighted scoring + ranking
│   ├── explanation_engine.py # Rule-based explanations
│   ├── ahp_module.py         # AHP pairwise matrix + CR
│   └── static/
│       ├── index.html        # Web UI
│       ├── style.css         # Minimal CSS
│       └── app.js            # Dynamic form + API calls
├── README.md
├── DESIGN.md
└── requirements.txt
```

## Setup

```bash
pip install -r requirements.txt
cd decision-companion
uvicorn app.main:app --reload
```

Open browser at `http://localhost:8000`

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Serve web UI |
| POST | `/api/rank` | Rank speakers (weighted scoring) |
| POST | `/api/ahp/weights` | Derive weights from AHP pairwise matrix |
| GET | `/api/criteria` | Get list of available criteria |
| GET | `/api/penalties` | Get configurable penalty rules |

## Scoring Logic

1. Normalize all numeric attributes to 0–1 scale
2. Invert cost criteria (lower = better → higher score)
3. Apply user-defined weight multipliers
4. Subtract configurable penalties
5. Sum weighted scores → final score
6. Rank descending

## Penalty Examples

- Battery tested at 50–60% volume → −15% penalty
- Bluetooth version < 5.0 → −10% penalty
- Micro-USB charging → −8% penalty
- Known 6-month clarity degradation → −12% penalty
