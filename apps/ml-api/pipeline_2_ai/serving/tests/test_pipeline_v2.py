"""API tests — Pipeline V2 online feature path (MODEL_KIND=um6p)."""

from __future__ import annotations

import importlib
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
        return [241.0 for _ in range(len(df))]


def _um6p_features() -> dict:
    return {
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
    }


@pytest.fixture(scope="module")
def v2_main():
    os.environ["MODEL_KIND"] = "um6p"
    os.environ["TELEMETRY_LOOP_ENABLED"] = "0"
    os.environ["UM6P_MODEL_PATH"] = "/tmp/nonexistent-um6p-model.pkl"
    os.environ["UM6P_DRIFT_BASELINE_PATH"] = "/tmp/nonexistent-um6p-drift-baseline.json"
    os.environ["ONLINE_FEATURES_STALE_SEC"] = "3600"
    if SERVING_DIR not in sys.path:
        sys.path.insert(0, SERVING_DIR)
    import main
    import online_features

    importlib.reload(online_features)
    return importlib.reload(main)


@pytest.fixture()
def client(v2_main, monkeypatch):
    monkeypatch.setattr(v2_main, "MODEL_OK", True)
    monkeypatch.setattr(v2_main, "MODEL", DummyModel())
    # Fresh empty store per test
    from online_features import OnlineFeatureStore

    store = OnlineFeatureStore()
    monkeypatch.setattr(v2_main, "ONLINE_FEATURE_STORE", store)
    import online_features as of

    monkeypatch.setattr(of, "STORE", store)
    return TestClient(v2_main.app)


def test_pipeline_v2_status_empty(client):
    response = client.get("/pipeline/v2/status")
    assert response.status_code == 200
    body = response.json()
    assert body["pipeline"] == "v2"
    assert body["feature_contract_version"].startswith("um6p-features-")
    assert body["online_features"] is None


def test_online_features_upsert_and_get(client):
    response = client.post(
        "/features/online",
        json={"features": _um6p_features(), "source": "test"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["source"] == "test"
    assert "load_lag_1h" in body["features"]

    got = client.get("/features/online")
    assert got.status_code == 200
    assert got.json()["features"]["load_lag_1h"] == 240.0


def test_predict_online(client):
    client.post("/features/online", json={"features": _um6p_features()})
    response = client.post("/predict/online")
    assert response.status_code == 200
    assert response.json()["predicted_kwh"] == 241.0


def test_predict_online_404_without_cache(client):
    response = client.post("/predict/online")
    assert response.status_code == 404


def test_online_metrics_exported(client):
    client.post("/features/online", json={"features": _um6p_features()})
    client.post("/predict/online")
    metrics = client.get("/metrics")
    assert metrics.status_code == 200
    text = metrics.text
    for name in (
        "online_feature_upserts_total",
        "predict_from_online_total",
        "online_feature_age_seconds",
        "pipeline_v2_stage",
    ):
        assert name in text, f"missing metric {name}"


def test_online_feature_store_unit():
    from online_features import OnlineFeatureStore

    store = OnlineFeatureStore()
    store.upsert(_um6p_features(), source="unit")
    rec = store.get()
    assert rec is not None
    assert not rec.is_stale(stale_after=60)
    assert rec.features["wind_speed"] == 3.5
