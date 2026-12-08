"""
Quality gates for Pipeline V2.

Checks:
  - feature contract / Gold schema
  - WAPE ceiling on trained forecast meta
  - optional PSI baseline presence + max PSI vs threshold
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.feature_contract import (  # noqa: E402
    CONTRACT_VERSION,
    validate_feature_frame,
)

DEFAULT_WAPE_MAX = 3.0
DEFAULT_PSI_MAX = 0.25
DEFAULT_GOLD_DIR = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p" / "gold"
DEFAULT_META = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p" / "um6p_forecast_meta.json"
DEFAULT_BASELINE = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p" / "um6p_drift_baseline.json"


@dataclass
class GateResult:
    name: str
    passed: bool
    detail: str
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass
class GateReport:
    results: list[GateResult] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return all(r.passed for r in self.results)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "gates": [
                {
                    "name": r.name,
                    "passed": r.passed,
                    "detail": r.detail,
                    "metrics": r.metrics,
                }
                for r in self.results
            ],
        }


def gate_gold_contract(gold_dir: Path = DEFAULT_GOLD_DIR) -> GateResult:
    """Gold parquet exists, contract version matches, schema valid."""
    parquet = gold_dir / "um6p_gold_features.parquet"
    manifest_path = gold_dir / "um6p_gold_manifest.json"
    if not parquet.exists():
        return GateResult("gold_contract", False, f"missing {parquet}")
    try:
        import pandas as pd

        df = pd.read_parquet(parquet)
    except Exception as exc:  # noqa: BLE001
        return GateResult("gold_contract", False, f"cannot read parquet: {exc}")

    validation = validate_feature_frame(df.columns, kind="forecast", require_target=True)
    if not validation.ok:
        return GateResult(
            "gold_contract",
            False,
            f"schema invalid: {validation.errors}",
            {"n_rows": int(len(df))},
        )

    version = CONTRACT_VERSION
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        version = str(manifest.get("version", ""))
        if version != CONTRACT_VERSION:
            return GateResult(
                "gold_contract",
                False,
                f"contract version mismatch gold={version} expected={CONTRACT_VERSION}",
                {"n_rows": int(len(df)), "version": version},
            )

    return GateResult(
        "gold_contract",
        True,
        f"OK ({len(df)} rows, {version})",
        {"n_rows": int(len(df)), "version": version},
    )


def gate_wape(
    meta_path: Path = DEFAULT_META,
    *,
    max_wape: float = DEFAULT_WAPE_MAX,
) -> GateResult:
    """Best-model WAPE from forecast meta must stay under the ceiling."""
    if not meta_path.exists():
        return GateResult("wape", False, f"missing forecast meta: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    wape = meta.get("best_wape")
    if wape is None:
        return GateResult("wape", False, "best_wape missing in meta")
    wape_f = float(wape)
    passed = wape_f < max_wape
    return GateResult(
        "wape",
        passed,
        f"best_wape={wape_f} (max={max_wape}) model={meta.get('best_model')}",
        {"best_wape": wape_f, "max_wape": max_wape, "best_model": meta.get("best_model")},
    )


def gate_psi_baseline(
    baseline_path: Path = DEFAULT_BASELINE,
    *,
    max_psi: float = DEFAULT_PSI_MAX,
    require_file: bool = True,
) -> GateResult:
    """Drift baseline must exist; if it embeds per-feature PSI, enforce max."""
    if not baseline_path.exists():
        if require_file:
            return GateResult("psi_baseline", False, f"missing baseline: {baseline_path}")
        return GateResult("psi_baseline", True, "baseline optional — skipped")

    try:
        data = json.loads(baseline_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return GateResult("psi_baseline", False, f"invalid JSON: {exc}")

    features = data.get("features") or list((data.get("baselines") or {}).keys())
    n_feat = len(features) if isinstance(features, list) else 0
    if n_feat == 0 and isinstance(data.get("baselines"), dict):
        n_feat = len(data["baselines"])

    # Some baselines only store training histograms (no live PSI). Presence is enough.
    live_psi = data.get("psi") or data.get("scores") or {}
    max_observed = None
    if isinstance(live_psi, dict) and live_psi:
        vals = []
        for v in live_psi.values():
            if isinstance(v, dict) and "psi" in v:
                vals.append(float(v["psi"]))
            elif isinstance(v, int | float):
                vals.append(float(v))
        if vals:
            max_observed = max(vals)
            if max_observed > max_psi:
                return GateResult(
                    "psi_baseline",
                    False,
                    f"max PSI {max_observed} > {max_psi}",
                    {"n_features": n_feat, "max_psi": max_observed},
                )

    detail = f"baseline OK ({n_feat} features)"
    if max_observed is not None:
        detail += f" | max_psi={max_observed}"
    return GateResult(
        "psi_baseline",
        True,
        detail,
        {"n_features": n_feat, "max_psi_observed": max_observed},
    )


def run_all_gates(
    *,
    gold_dir: Path = DEFAULT_GOLD_DIR,
    meta_path: Path = DEFAULT_META,
    baseline_path: Path = DEFAULT_BASELINE,
    max_wape: float = DEFAULT_WAPE_MAX,
    max_psi: float = DEFAULT_PSI_MAX,
    require_wape: bool = True,
    require_baseline: bool = True,
) -> GateReport:
    report = GateReport()
    report.results.append(gate_gold_contract(gold_dir))
    if require_wape:
        report.results.append(gate_wape(meta_path, max_wape=max_wape))
    report.results.append(
        gate_psi_baseline(baseline_path, max_psi=max_psi, require_file=require_baseline)
    )
    return report
