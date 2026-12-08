"""API integration tests — ASHRAE schema (MODEL_KIND=ashrae)."""

import importlib
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

SERVING_DIR = str(Path(__file__).resolve().parents[1])


class DummyModel:
    def predict(self, df):
        return [42.0 for _ in range(len(df))]


@pytest.fixture(scope="module")
def ashrae_main():
    os.environ["MODEL_KIND"] = "ashrae"
    os.environ["MODEL_URI"] = "/tmp/nonexistent-model"
    if SERVING_DIR not in sys.path:
        sys.path.insert(0, SERVING_DIR)
    import main

    return importlib.reload(main)


@pytest.fixture()
def client(ashrae_main, monkeypatch):
    monkeypatch.setattr(ashrae_main, "MODEL_OK", True)
    monkeypatch.setattr(ashrae_main, "MODEL", DummyModel())
    return TestClient(ashrae_main.app)


def test_health_returns_status(client, ashrae_main):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] in {"healthy", "degraded"}
    assert payload["model_name"] == "ashrae-xgboost-elec"


def test_predict_returns_prediction(client):
    payload = {
        "building_id": 1,
        "features": {
            "hour_sin": 0.0,
            "hour_cos": 1.0,
            "dow_sin": 0.0,
            "dow_cos": 1.0,
            "month_sin": 0.0,
            "month_cos": 1.0,
            "is_weekend": 0,
            "is_holiday": 0,
            "lag_1h": 10.0,
            "lag_24h": 12.0,
            "lag_168h": 11.0,
            "rolling_mean_24h": 11.0,
            "rolling_std_24h": 0.5,
            "rolling_mean_168h": 10.5,
            "rolling_std_168h": 0.6,
            "air_temperature": 20.0,
            "dew_temperature": 10.0,
            "wind_speed": 1.0,
            "cloud_coverage": 0.0,
            "sea_level_pressure": 1013.25,
            "HDD": 0.0,
            "CDD": 0.0,
            "temp_x_hour": 0.0,
            "square_feet": 1000.0,
        },
    }
    response = client.post("/predict", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["predicted_kwh"] == 42.0
    assert body["building_id"] == 1
