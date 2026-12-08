"""
pipeline_2_ai/serving/drift.py

Lightweight data-drift monitor for the UM6P forecast service.

Compares the distribution of recent live feature values against a training
baseline (decile bins) using the Population Stability Index (PSI). Designed to
be cheap and dependency-free (numpy only) so it can run inline on /predict.

PSI reference:
    < 0.10  -> no significant drift
    0.10-0.25 -> moderate drift (watch)
    > 0.25  -> significant drift (retrain candidate)
"""

from __future__ import annotations

import json
from collections import deque
from pathlib import Path

import numpy as np

_EPS = 1e-6


class DriftMonitor:
    """Rolling PSI monitor over a fixed set of baseline-defined features."""

    def __init__(self, baseline_path: str, window: int = 500, min_samples: int = 50):
        self.window = window
        self.min_samples = min_samples
        self.enabled = False
        self.features: dict[str, dict] = {}
        self.thresholds = {"moderate": 0.10, "significant": 0.25}
        self._buffers: dict[str, deque] = {}

        path = Path(baseline_path)
        if path.exists():
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                self.features = payload.get("features", {})
                self.thresholds = payload.get("psi_thresholds", self.thresholds)
                self._buffers = {f: deque(maxlen=window) for f in self.features}
                self.enabled = bool(self.features)
            except Exception:  # pragma: no cover - corrupt baseline shouldn't crash serving
                self.enabled = False

    def record(self, feature_row: dict) -> None:
        """Append the monitored values from one prediction request."""
        if not self.enabled:
            return
        for feat, buf in self._buffers.items():
            val = feature_row.get(feat)
            if val is not None:
                try:
                    buf.append(float(val))
                except (TypeError, ValueError):
                    pass

    @staticmethod
    def _psi(expected: list[float], edges: list[float], values: np.ndarray) -> float:
        counts, _ = np.histogram(values, bins=edges)
        actual = counts / max(counts.sum(), 1)
        exp = np.asarray(expected, dtype=float)
        act = np.asarray(actual, dtype=float)
        exp = np.clip(exp, _EPS, None)
        act = np.clip(act, _EPS, None)
        return float(np.sum((act - exp) * np.log(act / exp)))

    def _status(self, psi: float) -> str:
        if psi >= self.thresholds["significant"]:
            return "significant"
        if psi >= self.thresholds["moderate"]:
            return "moderate"
        return "none"

    def scores(self) -> dict[str, dict]:
        """Current PSI per feature (only those with enough samples)."""
        out: dict[str, dict] = {}
        for feat, spec in self.features.items():
            buf = self._buffers.get(feat)
            if not buf or len(buf) < self.min_samples:
                continue
            psi = self._psi(spec["expected"], spec["edges"], np.asarray(buf, dtype=float))
            out[feat] = {
                "psi": round(psi, 4),
                "status": self._status(psi),
                "n_samples": len(buf),
            }
        return out

    def summary(self) -> dict:
        scores = self.scores()
        max_psi = max((s["psi"] for s in scores.values()), default=0.0)
        return {
            "enabled": self.enabled,
            "window": self.window,
            "min_samples": self.min_samples,
            "monitored_features": list(self.features.keys()),
            "max_psi": round(max_psi, 4),
            "overall_status": self._status(max_psi) if scores else "insufficient_data",
            "features": scores,
        }
