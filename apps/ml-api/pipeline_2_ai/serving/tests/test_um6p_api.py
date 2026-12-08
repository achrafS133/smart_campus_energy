"""API integration tests — UM6P campus schema (MODEL_KIND=um6p)."""

import importlib
import json
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SERVING_DIR = str(Path(__file__).resolve().parents[1])
if SERVING_DIR not in sys.path:
    sys.path.insert(0, SERVING_DIR)


class DummyModel:
    def predict(self, df):
        return [240.5 for _ in range(len(df))]


class DummyAnomalyModel:
    """Flags a row as anomalous when campus_load_kw > 500 (test stub).

    Receives a numpy array; campus_load_kw is column 0 (see UM6P_ANOMALY_COLS).
    """

    def predict(self, X):
        return [-1 if row[0] > 500 else 1 for row in X]

    def decision_function(self, X):
        return [-0.12 if row[0] > 500 else 0.08 for row in X]


def _anomaly_payload(load_kw: float = 235.0) -> dict:
    return {
        "building_id": 1,
        "features": {
            "campus_load_kw": load_kw,
            "load_lag_1h": 240.0,
            "load_lag_24h": 235.0,
            "load_lag_168h": 230.0,
            "rolling_mean_24h": 238.0,
            "rolling_std_24h": 10.0,
            "load_residual_24h": -3.0,
            "load_zscore_24h": -0.3,
            "hour_sin": 0.5,
            "hour_cos": 0.866,
            "dow_sin": 0.782,
            "is_break": 0,
            "temperature_c": 24.0,
            "gu_share": 0.4,
            "science_share": 0.35,
            "engineering_share": 0.25,
        },
    }


def _um6p_payload() -> dict:
    return {
        "building_id": 1,
        "features": {
            "hour_sin": 0.5,
            "hour_cos": 0.866,
            "dow_sin": 0.782,
            "dow_cos": 0.623,
            "month_sin": -0.5,
            "month_cos": -0.866,
            "doy_sin": 0.3,
            "doy_cos": 0.95,
            "is_weekend": 0,
            "is_break": 0,
            "load_lag_1h": 240.0,
            "load_lag_24h": 235.0,
            "load_lag_168h": 230.0,
            "rolling_mean_24h": 238.0,
            "rolling_std_24h": 10.0,
            "rolling_mean_168h": 236.0,
            "temperature_c": 24.0,
            "relative_humidity_pct": 40.0,
            "temp_x_hour": 336.0,
            "HDD": 0.0,
            "CDD": 6.0,
            "temp_x_humidity": 960.0,
            "wind_speed": 3.5,
        },
    }


@pytest.fixture(scope="module")
def um6p_main():
    os.environ["MODEL_KIND"] = "um6p"
    os.environ["TELEMETRY_LOOP_ENABLED"] = "0"
    os.environ["UM6P_MODEL_PATH"] = "/tmp/nonexistent-um6p-model.pkl"
    os.environ["UM6P_DRIFT_BASELINE_PATH"] = "/tmp/nonexistent-um6p-drift-baseline.json"
    if SERVING_DIR not in sys.path:
        sys.path.insert(0, SERVING_DIR)
    import main

    return importlib.reload(main)


@pytest.fixture()
def client(um6p_main, monkeypatch):
    monkeypatch.setattr(um6p_main, "MODEL_OK", True)
    monkeypatch.setattr(um6p_main, "MODEL", DummyModel())
    monkeypatch.setattr(um6p_main, "ANOMALY_OK", True)
    monkeypatch.setattr(um6p_main, "ANOMALY_MODEL", DummyAnomalyModel())
    return TestClient(um6p_main.app)


def test_um6p_mode_active(um6p_main):
    assert um6p_main.MODEL_KIND == "um6p"
    assert um6p_main.MODEL_NAME == "um6p-lightgbm-campus"
    assert len(um6p_main.FEATURE_COLS) == 23


def test_um6p_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["model_name"] == "um6p-lightgbm-campus"


def test_um6p_predict(client):
    response = client.post("/predict", json=_um6p_payload())
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_kwh"] == 240.5
    assert body["model_name"] == "um6p-lightgbm-campus"


def test_prometheus_metric_names(client):
    """Grafana panels require these exact /metrics names."""
    response = client.get("/metrics")
    assert response.status_code == 200
    text = response.text
    for name in (
        "predictions_total",
        "prediction_latency_seconds",
        "predict_latency_seconds",
        "anomaly_predictions_total",
        "anomaly_checks_total",
        "anomalies_detected_total",
        "app_predictions_total",
        "app_anomalies_detected_total",
        "app_prediction_latency_seconds",
        "app_model_drift_psi",
        "app_estimated_co2_saved_kg",
    ):
        assert name in text, f"missing metric {name}"


def test_um6p_model_info(client):
    response = client.get("/model-info")
    assert response.status_code == 200
    info = response.json()
    assert info["name"] == "um6p-lightgbm-campus"
    assert info["n_features"] == 23


def test_um6p_rejects_ashrae_fields(client):
    bad = _um6p_payload()
    bad["features"]["lag_1h"] = 10.0
    response = client.post("/predict", json=bad)
    assert response.status_code == 422


def test_anomaly_normal(client):
    response = client.post("/anomaly", json=_anomaly_payload(load_kw=235.0))
    assert response.status_code == 200
    body = response.json()
    assert body["is_anomaly"] is False
    assert body["label"] == "normal"
    assert body["model_name"] == "um6p-anomaly-if"


def test_anomaly_detected(client):
    response = client.post("/anomaly", json=_anomaly_payload(load_kw=900.0))
    assert response.status_code == 200
    body = response.json()
    assert body["is_anomaly"] is True
    assert body["label"] == "anomaly"
    assert body["anomaly_score"] < body["threshold"]


def test_anomaly_rejects_missing_field(client):
    bad = _anomaly_payload()
    del bad["features"]["campus_load_kw"]
    response = client.post("/anomaly", json=bad)
    assert response.status_code == 422


def test_drift_endpoint_disabled_without_baseline(client):
    # Default baseline path doesn't exist in the test env → monitor disabled.
    response = client.get("/drift")
    assert response.status_code == 503


def _write_baseline(tmp_path: Path) -> str:
    # Uniform baseline over [0, 10] in 10 unit-width bins (expected 0.1 each).
    edges = [float("-inf")] + [float(i) for i in range(1, 10)] + [float("inf")]
    baseline = {
        "n_bins": 10,
        "psi_thresholds": {"moderate": 0.10, "significant": 0.25},
        "features": {
            "temperature_c": {
                "edges": edges,
                "expected": [0.1] * 10,
                "mean": 5.0,
                "std": 2.9,
            }
        },
    }
    p = tmp_path / "baseline.json"
    p.write_text(json.dumps(baseline), encoding="utf-8")
    return str(p)


def test_drift_monitor_psi_low_when_matching(tmp_path):
    from drift import DriftMonitor

    mon = DriftMonitor(_write_baseline(tmp_path), window=500, min_samples=50)
    assert mon.enabled
    # Feed values spread uniformly across the baseline range → PSI near 0.
    for i in range(200):
        mon.record({"temperature_c": (i % 10) + 0.5})
    scores = mon.scores()
    assert "temperature_c" in scores
    assert scores["temperature_c"]["psi"] < 0.1
    assert scores["temperature_c"]["status"] == "none"


def test_drift_monitor_psi_high_when_shifted(tmp_path):
    from drift import DriftMonitor

    mon = DriftMonitor(_write_baseline(tmp_path), window=500, min_samples=50)
    # All live values fall in a single bin → strong distribution shift.
    for _ in range(200):
        mon.record({"temperature_c": 9.5})
    scores = mon.scores()
    assert scores["temperature_c"]["psi"] >= 0.25
    assert scores["temperature_c"]["status"] == "significant"
