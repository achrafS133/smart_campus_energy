"""
pipeline_2_ai/optimization/rules_engine.py

Rule-based optimization layer.
Converts energy consumption predictions into operational actions.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from loguru import logger


class AlertLevel(str, Enum):
    NOMINAL      = "NOMINAL"
    SURVEILLANCE = "SURVEILLANCE"
    PREVENTIVE   = "PREVENTIVE"
    CRITICAL     = "CRITICAL"


@dataclass
class OptimizationAction:
    building_id:   int
    site_id:       int
    alert_level:   AlertLevel
    predicted_kwh: float
    capacity_kwh:  float
    load_ratio:    float
    actions:       list[str]
    priority:      str
    triggered_at:  str
    message:       str


# ── Grid capacity registry (kWh per site) ─────────────────────────────────────
# In production: fetch from a config store or database
SITE_CAPACITY: dict[int, float] = {
    0:  5_000.0,
    1:  8_000.0,
    2:  12_000.0,
    3:  7_500.0,
    4:  9_000.0,
    5:  6_500.0,
    6:  11_000.0,
    7:  4_500.0,
    8:  8_500.0,
    9:  7_000.0,
    10: 10_000.0,
    11: 9_500.0,
    12: 6_000.0,
    13: 8_000.0,
    14: 7_200.0,
    15: 5_800.0,
}
DEFAULT_CAPACITY = 8_000.0

# ── Thresholds ────────────────────────────────────────────────────────────────
THRESHOLD_CRITICAL    = 0.90
THRESHOLD_PREVENTIVE  = 0.80
THRESHOLD_SURVEILLANCE= 0.70

# ── Action catalogs ───────────────────────────────────────────────────────────
CRITICAL_ACTIONS = [
    "Shed non-essential loads (L3, L4) in all sections",
    "Reduce HVAC setpoint by -3°C (heating) or +3°C (cooling)",
    "Activate demand response program — notify grid operator",
    "Send high-priority alert to operations team (PagerDuty)",
    "Defer deferrable loads (EV charging, industrial processes)",
]

PREVENTIVE_ACTIONS = [
    "Reduce secondary zone lighting by 30%",
    "Reschedule deferrable loads to off-peak hours",
    "Pre-cool / pre-heat building to reduce peak demand",
    "Alert operations team (low priority notification)",
]

SURVEILLANCE_ACTIONS = [
    "Increase monitoring frequency to every 15 minutes",
    "Prepare demand response plan for activation",
]


def evaluate(
    building_id: int,
    site_id: int,
    predicted_kwh: float,
    capacity_override: Optional[float] = None,
) -> OptimizationAction:
    """
    Evaluate a prediction and return the corresponding optimization action.

    Args:
        building_id:       Building identifier
        site_id:           Site identifier (used to look up grid capacity)
        predicted_kwh:     Model prediction for next hour (kWh)
        capacity_override: Override site capacity (for testing)

    Returns:
        OptimizationAction dataclass
    """
    capacity = capacity_override or SITE_CAPACITY.get(site_id, DEFAULT_CAPACITY)
    ratio    = predicted_kwh / capacity if capacity > 0 else 0.0

    if ratio > THRESHOLD_CRITICAL:
        level   = AlertLevel.CRITICAL
        actions = CRITICAL_ACTIONS
        priority = "HIGH"
        msg = (f"CRITICAL: predicted load {ratio:.1%} of capacity. "
               f"Immediate load shedding required.")
    elif ratio > THRESHOLD_PREVENTIVE:
        level   = AlertLevel.PREVENTIVE
        actions = PREVENTIVE_ACTIONS
        priority = "MEDIUM"
        msg = (f"PREVENTIVE: predicted load {ratio:.1%} of capacity. "
               f"Initiate demand reduction measures.")
    elif ratio > THRESHOLD_SURVEILLANCE:
        level   = AlertLevel.SURVEILLANCE
        actions = SURVEILLANCE_ACTIONS
        priority = "LOW"
        msg = (f"SURVEILLANCE: predicted load {ratio:.1%} of capacity. "
               f"Increase monitoring cadence.")
    else:
        level   = AlertLevel.NOMINAL
        actions = []
        priority = "NONE"
        msg = f"NOMINAL: predicted load {ratio:.1%} of capacity. No action required."

    action = OptimizationAction(
        building_id   = building_id,
        site_id       = site_id,
        alert_level   = level,
        predicted_kwh = round(predicted_kwh, 2),
        capacity_kwh  = capacity,
        load_ratio    = round(ratio, 4),
        actions       = actions,
        priority      = priority,
        triggered_at  = datetime.now(timezone.utc).isoformat(),
        message       = msg,
    )

    if level != AlertLevel.NOMINAL:
        logger.warning("[OPT] Building {} Site {} | {} | {}", building_id, site_id, level, msg)
    else:
        logger.debug("[OPT] Building {} | {}", building_id, msg)

    return action


def evaluate_batch(predictions: list[dict]) -> list[OptimizationAction]:
    """
    Evaluate a list of predictions.
    Each dict must have: building_id, site_id, predicted_kwh.
    """
    return [
        evaluate(p["building_id"], p["site_id"], p["predicted_kwh"])
        for p in predictions
    ]


if __name__ == "__main__":
    # Quick demo
    test_cases = [
        {"building_id": 100, "site_id": 0, "predicted_kwh": 4800},   # 96% → CRITICAL
        {"building_id": 200, "site_id": 1, "predicted_kwh": 6900},   # 86% → PREVENTIVE
        {"building_id": 300, "site_id": 2, "predicted_kwh": 9500},   # 79% → SURVEILLANCE
        {"building_id": 400, "site_id": 3, "predicted_kwh": 3000},   # 40% → NOMINAL
    ]
    results = evaluate_batch(test_cases)
    for r in results:
        print(f"\nBuilding {r.building_id} | {r.alert_level} | ratio={r.load_ratio:.1%}")
        for a in r.actions:
            print(f"  → {a}")
