
"""
main.py — FastAPI application entry point.

Routes:
  GET  /                → serve index.html
  GET  /api/criteria    → list all criteria with metadata
  GET  /api/penalties   → list default penalty rules
  POST /api/rank        → rank speakers (WSM)
  POST /api/ahp/weights → derive AHP weights from pairwise matrix
"""

from __future__ import annotations
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.models import (
    RankRequest, RankResponse,
    AHPRequest, AHPResponse,
    CRITERIA_REGISTRY, PenaltyConfig,
)
from app.scoring_engine import rank_speakers
from app.ahp_module import compute_ahp_weights

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = FastAPI(
    title="Speaker Decision Companion System",
    description=(
        "Deterministic, explainable decision-support system for ranking "
        "Bluetooth speakers using Weighted Scoring Model (WSM) with optional AHP."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve static files (HTML / CSS / JS)
_STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(_STATIC_DIR)), name="static")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", include_in_schema=False)
def serve_ui():
    index = _STATIC_DIR / "index.html"
    if not index.exists():
        raise HTTPException(status_code=404, detail="index.html not found")
    return FileResponse(str(index))


@app.get("/api/criteria", summary="List all available criteria")
def get_criteria():
    """Return the full criteria registry with labels, types, and descriptions."""
    return {
        "criteria": [c.model_dump() for c in CRITERIA_REGISTRY],
        "count": len(CRITERIA_REGISTRY),
    }


@app.get("/api/penalties", summary="List default penalty configuration")
def get_penalties():
    """Return the default penalty config with all rule deductions."""
    cfg = PenaltyConfig()
    rules = [
        {"id": "battery_volume_claim", "description": "Battery tested at 50–60% volume only",         "default_deduction": cfg.battery_volume_claim,  "enabled": cfg.enable_battery_volume_claim},
        {"id": "clarity_degradation",  "description": "Known clarity drop after 6–8 months",            "default_deduction": cfg.clarity_degradation,   "enabled": cfg.enable_clarity_degradation},
        {"id": "old_bluetooth",        "description": "Bluetooth version < 5.0",                        "default_deduction": cfg.old_bluetooth,          "enabled": cfg.enable_old_bluetooth},
        {"id": "micro_usb",            "description": "Micro-USB charging connector",                   "default_deduction": cfg.micro_usb,              "enabled": cfg.enable_micro_usb},
        {"id": "no_usb_c",             "description": "Not using USB-C (non micro-USB chargers only)",  "default_deduction": cfg.no_usb_c,               "enabled": cfg.enable_no_usb_c},
    ]
    return {"penalties": rules, "max_total_penalty": cfg.max_total_penalty}


@app.post("/api/rank", response_model=RankResponse, summary="Rank speakers")
def api_rank(request: RankRequest):
    """
    Rank speakers using Weighted Scoring Model (WSM).

    Steps internally:
    1. Normalise all numeric attributes (min-max, benefit & cost).
    2. Apply user-defined weights.
    3. Deduct configurable penalties.
    4. Return sorted rankings with explanations.
    """
    if len(request.speakers) < 2:
        raise HTTPException(status_code=422, detail="At least 2 speakers required for comparison.")
    try:
        return rank_speakers(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.post("/api/ahp/weights", response_model=AHPResponse, summary="Derive weights via AHP")
def api_ahp_weights(request: AHPRequest):
    """
    Derive criterion weights from a pairwise comparison matrix (Saaty scale 1–9).

    Returns derived weights, λ_max, Consistency Index, and Consistency Ratio.
    CR > 0.10 means the matrix is inconsistent — a warning is included.
    """
    # Validate criteria keys
    from app.models import CRITERIA_KEYS
    invalid = [c for c in request.criteria if c not in CRITERIA_KEYS]
    if invalid:
        raise HTTPException(
            status_code=422,
            detail=f"Unknown criterion key(s): {invalid}. Valid keys: {CRITERIA_KEYS}",
        )
    try:
        return compute_ahp_weights(request)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
