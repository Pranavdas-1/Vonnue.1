"""
models.py — Pydantic data models for the Speaker Decision Companion System.

Defines all input/output schemas and the criteria registry.
"""

from __future__ import annotations
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field, model_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class CriterionType(str, Enum):
    BENEFIT = "benefit"   # higher value → better score
    COST = "cost"         # lower value → better score


class ChargingType(str, Enum):
    USB_C = "usb-c"
    USB_A = "usb-a"
    MICRO_USB = "micro-usb"
    PROPRIETARY = "proprietary"


class OrientationSupport(str, Enum):
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"
    BOTH = "both"


# ---------------------------------------------------------------------------
# Criteria Registry
# Every criterion the system knows about.  Add new ones here only.
# ---------------------------------------------------------------------------

class CriterionMeta(BaseModel):
    key: str
    label: str
    criterion_type: CriterionType
    description: str
    value_range: str  # human-readable hint, e.g. "1–10" or "boolean"


CRITERIA_REGISTRY: list[CriterionMeta] = [
    CriterionMeta(key="brand_priority",       label="Brand Priority",             criterion_type=CriterionType.BENEFIT, description="Brand reputation / priority score",          value_range="1–5"),
    CriterionMeta(key="sound_clarity",        label="Sound Clarity",              criterion_type=CriterionType.BENEFIT, description="Perceived sound clarity at normal volume",    value_range="1–10"),
    CriterionMeta(key="distortion_max_vol",   label="Distortion at Max Volume",   criterion_type=CriterionType.COST,    description="THD or perceived distortion at 100% volume",  value_range="1–10 (lower=better)"),
    CriterionMeta(key="aesthetics",           label="Aesthetics / Look",          criterion_type=CriterionType.BENEFIT, description="Visual design and build aesthetics",           value_range="1–10"),
    CriterionMeta(key="size_score",           label="Size",                       criterion_type=CriterionType.BENEFIT, description="Portability-adjusted size preference (1=tiny, 10=large/powerful)", value_range="1–10"),
    CriterionMeta(key="orientation_support",  label="Orientation Support",        criterion_type=CriterionType.BENEFIT, description="0=portrait only, 1=landscape only, 2=both",   value_range="0–2"),
    CriterionMeta(key="heaviness",            label="Heaviness",                  criterion_type=CriterionType.COST,    description="Weight in grams (lower = more portable)",      value_range="grams"),
    CriterionMeta(key="battery_backup_hours", label="Battery Backup (hours)",     criterion_type=CriterionType.BENEFIT, description="Tested battery life at realistic volume",      value_range="hours"),
    CriterionMeta(key="multi_pairing",        label="Multi-pairing Support",      criterion_type=CriterionType.BENEFIT, description="Supports simultaneous pairing to 2+ devices", value_range="0 or 1"),
    CriterionMeta(key="bass_quality",         label="Bass Quality",               criterion_type=CriterionType.BENEFIT, description="Bass richness and depth",                     value_range="1–10"),
    CriterionMeta(key="accessories_count",    label="Accessories Included",       criterion_type=CriterionType.BENEFIT, description="Number of useful accessories in box",          value_range="count"),
    CriterionMeta(key="ip_rating",            label="IP Rating",                  criterion_type=CriterionType.BENEFIT, description="Numeric IP suffix, e.g. IPX7 → 7",            value_range="0–9"),
    CriterionMeta(key="charging_type_score",  label="Charging Type",              criterion_type=CriterionType.BENEFIT, description="USB-C=3, USB-A=2, Proprietary=1, Micro-USB=0",value_range="0–3"),
    CriterionMeta(key="charging_wattage",     label="Charging Wattage",           criterion_type=CriterionType.BENEFIT, description="Maximum supported charging wattage",           value_range="watts"),
    CriterionMeta(key="num_drivers",          label="Number of Drivers",          criterion_type=CriterionType.BENEFIT, description="Total number of speaker drivers",              value_range="count"),
    CriterionMeta(key="durability",           label="Durability / Build Quality", criterion_type=CriterionType.BENEFIT, description="Build quality and long-term durability",       value_range="1–10"),
    CriterionMeta(key="bluetooth_version",    label="Bluetooth Version",          criterion_type=CriterionType.BENEFIT, description="Bluetooth protocol version",                   value_range="e.g. 5.3"),
    CriterionMeta(key="app_support",          label="App Support",                criterion_type=CriterionType.BENEFIT, description="Companion app available (1) or not (0)",        value_range="0 or 1"),
]

CRITERIA_KEYS: list[str] = [c.key for c in CRITERIA_REGISTRY]


# ---------------------------------------------------------------------------
# Speaker input model
# ---------------------------------------------------------------------------

class SpeakerFlags(BaseModel):
    """Boolean flags that feed into the penalty engine."""
    battery_at_low_volume: bool = Field(False, description="Battery spec measured at 50–60% volume")
    known_clarity_drop: bool = Field(False, description="Known clarity degradation after 6–8 months")


class Speaker(BaseModel):
    name: str = Field(..., description="Speaker model name")
    brand: str = Field(..., description="Brand name")

    # Criteria values (all numeric after encoding)
    brand_priority: float = Field(..., ge=1, le=5)
    sound_clarity: float = Field(..., ge=1, le=10)
    distortion_max_vol: float = Field(..., ge=1, le=10)
    aesthetics: float = Field(..., ge=1, le=10)
    size_score: float = Field(..., ge=1, le=10)
    orientation_support: float = Field(..., ge=0, le=2)
    heaviness: float = Field(..., ge=0, description="Weight in grams")
    battery_backup_hours: float = Field(..., ge=0)
    multi_pairing: float = Field(..., ge=0, le=1, description="0 or 1")
    bass_quality: float = Field(..., ge=1, le=10)
    accessories_count: float = Field(..., ge=0)
    ip_rating: float = Field(..., ge=0, le=9)
    charging_type_score: float = Field(..., ge=0, le=3, description="USB-C=3, USB-A=2, Proprietary=1, Micro-USB=0")
    charging_wattage: float = Field(..., ge=0)
    num_drivers: float = Field(..., ge=1)
    durability: float = Field(..., ge=1, le=10)
    bluetooth_version: float = Field(..., ge=1.0)
    app_support: float = Field(..., ge=0, le=1, description="0 or 1")

    flags: SpeakerFlags = Field(default_factory=SpeakerFlags)

    def criteria_values(self) -> dict[str, float]:
        """Return only the scoreable criterion key→value mapping."""
        return {k: getattr(self, k) for k in CRITERIA_KEYS}


# ---------------------------------------------------------------------------
# Weights
# ---------------------------------------------------------------------------

class Weights(BaseModel):
    """User-defined weights per criterion. Must sum to ~1.0 (auto-normalised)."""
    brand_priority: float = Field(0.05, ge=0)
    sound_clarity: float = Field(0.12, ge=0)
    distortion_max_vol: float = Field(0.08, ge=0)
    aesthetics: float = Field(0.04, ge=0)
    size_score: float = Field(0.03, ge=0)
    orientation_support: float = Field(0.03, ge=0)
    heaviness: float = Field(0.04, ge=0)
    battery_backup_hours: float = Field(0.10, ge=0)
    multi_pairing: float = Field(0.04, ge=0)
    bass_quality: float = Field(0.08, ge=0)
    accessories_count: float = Field(0.03, ge=0)
    ip_rating: float = Field(0.06, ge=0)
    charging_type_score: float = Field(0.05, ge=0)
    charging_wattage: float = Field(0.04, ge=0)
    num_drivers: float = Field(0.04, ge=0)
    durability: float = Field(0.07, ge=0)
    bluetooth_version: float = Field(0.05, ge=0)
    app_support: float = Field(0.05, ge=0)

    @model_validator(mode="after")
    def normalise_weights(self) -> "Weights":
        total = sum(getattr(self, k) for k in CRITERIA_KEYS)
        if total == 0:
            raise ValueError("All weights cannot be zero.")
        if abs(total - 1.0) > 0.001:
            for k in CRITERIA_KEYS:
                setattr(self, k, getattr(self, k) / total)
        return self

    def as_dict(self) -> dict[str, float]:
        return {k: getattr(self, k) for k in CRITERIA_KEYS}


# ---------------------------------------------------------------------------
# Penalty configuration
# ---------------------------------------------------------------------------

class PenaltyRule(BaseModel):
    id: str
    description: str
    deduction: float = Field(..., ge=0, le=1, description="Score fraction to deduct (0–1)")
    enabled: bool = True


class PenaltyConfig(BaseModel):
    battery_volume_claim: float = Field(0.15, ge=0, le=1)
    clarity_degradation: float = Field(0.12, ge=0, le=1)
    old_bluetooth: float = Field(0.10, ge=0, le=1)
    micro_usb: float = Field(0.08, ge=0, le=1)
    no_usb_c: float = Field(0.05, ge=0, le=1)
    max_total_penalty: float = Field(0.50, ge=0, le=1)

    enable_battery_volume_claim: bool = True
    enable_clarity_degradation: bool = True
    enable_old_bluetooth: bool = True
    enable_micro_usb: bool = True
    enable_no_usb_c: bool = True


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class RankRequest(BaseModel):
    speakers: list[Speaker] = Field(..., min_length=2)
    weights: Weights = Field(default_factory=Weights)
    penalty_config: PenaltyConfig = Field(default_factory=PenaltyConfig)


class PenaltyDetail(BaseModel):
    rule_id: str
    description: str
    deduction: float


class SpeakerResult(BaseModel):
    rank: int
    speaker_name: str
    brand: str
    final_score: float
    raw_weighted_score: float
    total_penalty: float
    weighted_breakdown: dict[str, float]
    penalty_breakdown: list[PenaltyDetail]
    top_contributors: list[str]
    explanation: str


class RankResponse(BaseModel):
    rankings: list[SpeakerResult]
    method: str = "Weighted Scoring Model (WSM) with Min-Max Normalization"
    total_speakers_evaluated: int


# ---------------------------------------------------------------------------
# AHP models
# ---------------------------------------------------------------------------

class AHPRequest(BaseModel):
    criteria: list[str] = Field(..., min_length=2, description="Ordered list of criterion keys")
    matrix: list[list[float]] = Field(..., description="n×n pairwise comparison matrix (Saaty scale 1–9)")

    @model_validator(mode="after")
    def validate_matrix(self) -> "AHPRequest":
        n = len(self.criteria)
        if len(self.matrix) != n or any(len(row) != n for row in self.matrix):
            raise ValueError(f"Matrix must be {n}×{n} matching criteria count.")
        return self


class AHPResponse(BaseModel):
    weights: dict[str, float]
    lambda_max: float
    consistency_index: float
    consistency_ratio: float
    is_consistent: bool
    warning: Optional[str] = None
