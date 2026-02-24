"""
penalty_engine.py — Configurable rule-based penalty system.

Each rule checks speaker attributes and flags, and returns a PenaltyDetail
if the penalty applies. Penalties are expressed as fractions of the
total possible score (0–1 scale) and are capped by max_total_penalty.
"""

from __future__ import annotations
from app.models import PenaltyConfig, PenaltyDetail, Speaker


# ---------------------------------------------------------------------------
# Individual penalty evaluators
# ---------------------------------------------------------------------------

def _penalty_battery_volume_claim(speaker: Speaker, cfg: PenaltyConfig) -> PenaltyDetail | None:
    """Battery hours claimed at 50–60% volume only."""
    if cfg.enable_battery_volume_claim and speaker.flags.battery_at_low_volume:
        return PenaltyDetail(
            rule_id="battery_volume_claim",
            description="Battery runtime tested at 50–60% volume (not realistic)",
            deduction=cfg.battery_volume_claim,
        )
    return None


def _penalty_clarity_degradation(speaker: Speaker, cfg: PenaltyConfig) -> PenaltyDetail | None:
    """Known brand/model clarity drop after 6–8 months of use."""
    if cfg.enable_clarity_degradation and speaker.flags.known_clarity_drop:
        return PenaltyDetail(
            rule_id="clarity_degradation",
            description="Known long-term clarity degradation (6–8 months) reported",
            deduction=cfg.clarity_degradation,
        )
    return None


def _penalty_old_bluetooth(speaker: Speaker, cfg: PenaltyConfig) -> PenaltyDetail | None:
    """Bluetooth version older than 5.0 — reduced range, speed, efficiency."""
    if cfg.enable_old_bluetooth and speaker.bluetooth_version < 5.0:
        return PenaltyDetail(
            rule_id="old_bluetooth",
            description=f"Bluetooth {speaker.bluetooth_version} < 5.0 (older protocol)",
            deduction=cfg.old_bluetooth,
        )
    return None


def _penalty_micro_usb(speaker: Speaker, cfg: PenaltyConfig) -> PenaltyDetail | None:
    """Micro-USB charging is outdated and inconvenient."""
    if cfg.enable_micro_usb and speaker.charging_type_score == 0:
        return PenaltyDetail(
            rule_id="micro_usb",
            description="Micro-USB charging (outdated, fragile connector)",
            deduction=cfg.micro_usb,
        )
    return None


def _penalty_no_usb_c(speaker: Speaker, cfg: PenaltyConfig) -> PenaltyDetail | None:
    """Not using USB-C (modern standard) — minor penalty unless micro-USB already penalised."""
    if cfg.enable_no_usb_c and speaker.charging_type_score < 3:
        # Skip if micro-USB penalty already applies (avoid double-stacking)
        if speaker.charging_type_score == 0:
            return None
        return PenaltyDetail(
            rule_id="no_usb_c",
            description="Speaker does not use USB-C charging",
            deduction=cfg.no_usb_c,
        )
    return None


# ---------------------------------------------------------------------------
# Penalty evaluation registry — order matters for double-penalty guards
# ---------------------------------------------------------------------------

_PENALTY_EVALUATORS = [
    _penalty_battery_volume_claim,
    _penalty_clarity_degradation,
    _penalty_old_bluetooth,
    _penalty_micro_usb,
    _penalty_no_usb_c,
]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def compute_penalties(speaker: Speaker, cfg: PenaltyConfig) -> tuple[list[PenaltyDetail], float]:
    """
    Evaluate all penalty rules for a speaker.

    Returns:
        (penalty_details, total_penalty_fraction)
    """
    details: list[PenaltyDetail] = []
    total = 0.0

    for evaluator in _PENALTY_EVALUATORS:
        result = evaluator(speaker, cfg)
        if result is not None:
            details.append(result)
            total += result.deduction

    # Cap total penalty
    if total > cfg.max_total_penalty:
        # Scale all deductions proportionally so they sum to cap
        scale = cfg.max_total_penalty / total
        details = [
            PenaltyDetail(
                rule_id=d.rule_id,
                description=d.description + f" (scaled to cap {cfg.max_total_penalty})",
                deduction=round(d.deduction * scale, 4),
            )
            for d in details
        ]
        total = cfg.max_total_penalty

    return details, round(total, 4)
