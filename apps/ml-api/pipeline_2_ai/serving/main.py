"""
pipeline_2_ai/serving/main.py

FastAPI prediction service.
Endpoints: POST /predict, POST /predict/batch, POST /anomaly,
           GET /health, GET /model-info
"""

import asyncio
import json
import os
import subprocess
import sys
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path

import joblib
import mlops_status
import numpy as np
import pandas as pd
import uvicorn
from audit_generator import assemble_audit_data, generate_audit
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from online_features import CONTRACT_VERSION as FEATURE_CONTRACT_VERSION
from online_features import STORE as ONLINE_FEATURE_STORE
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    REGISTRY,
    Counter,
    Gauge,
    Histogram,
    disable_created_metrics,
    generate_latest,
)
from pydantic import BaseModel, Field
from starlette.responses import RedirectResponse, Response, StreamingResponse
from telemetry_loop import TELEMETRY_DATA_MODE, TelemetryLoop, telemetry_enabled_for_kind

# ── Model kind selection ──────────────────────────────────────────────────────
# MODEL_KIND=ashrae -> MLflow pyfunc (ASHRAE features, default legacy behaviour)
# MODEL_KIND=um6p   -> joblib bundle of the UM6P campus forecast model
MODEL_KIND = os.getenv("MODEL_KIND", "ashrae").lower()

_DESC = {
    "ashrae": "Predicts hourly electricity consumption using ASHRAE-trained models.",
    "um6p": "Predicts hourly campus load for the UM6P Benguerir digital twin "
    "(LightGBM, WAPE ~2.07%, outage-filtered timeline).",
}

# Avoid *_created gauges — they trigger "out of bounds" scrapes when Docker/host clocks drift.
disable_created_metrics()


# ── Prometheus metrics (idempotent — safe for importlib.reload in tests) ─────
def _metric(cls, name: str, documentation: str, **kwargs):
    existing = REGISTRY._names_to_collectors.get(name)
    if existing is not None:
        return existing
    return cls(name, documentation, **kwargs)


PREDICT_COUNTER = _metric(Counter, "predictions_total", "Total predictions made")
# Canonical + Grafana alias histograms (both observed on every predict).
_LATENCY_BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0)
PREDICT_LATENCY = _metric(
    Histogram, "predict_latency_seconds", "Prediction latency", buckets=_LATENCY_BUCKETS
)
PREDICTION_LATENCY = _metric(
    Histogram,
    "prediction_latency_seconds",
    "Prediction latency (Grafana alias)",
    buckets=_LATENCY_BUCKETS,
)
ERROR_COUNTER = _metric(Counter, "prediction_errors_total", "Total prediction errors")
ANOMALY_COUNTER = _metric(Counter, "anomaly_checks_total", "Total anomaly checks made")
# Alias name used by some Grafana panels / docs.
ANOMALY_PREDICTIONS = _metric(
    Counter, "anomaly_predictions_total", "Total anomaly predictions (alias of checks)"
)
ANOMALY_DETECTED = _metric(Counter, "anomalies_detected_total", "Total anomalies detected")
ANOMALY_LATENCY = _metric(
    Histogram, "anomaly_latency_seconds", "Anomaly-check latency", buckets=_LATENCY_BUCKETS
)
DRIFT_PSI = _metric(
    Gauge,
    "feature_drift_psi",
    "Population Stability Index of recent inputs vs training baseline",
    labelnames=("feature",),
)
TELEMETRY_TICKS = _metric(Counter, "telemetry_ticks_total", "Background telemetry ticks")

# OMEGA / Grafana-standard aliases (kept in sync with legacy names above).
APP_PREDICTIONS = _metric(
    Counter,
    "app_predictions_total",
    "Total predictions (OMEGA standard)",
    labelnames=("model_version", "status"),
)
APP_ANOMALIES = _metric(
    Counter,
    "app_anomalies_detected_total",
    "Anomalies detected (OMEGA standard)",
    labelnames=("severity",),
)
APP_PREDICT_LATENCY = _metric(
    Histogram,
    "app_prediction_latency_seconds",
    "Prediction latency (OMEGA standard)",
    buckets=_LATENCY_BUCKETS,
)
APP_DRIFT_PSI = _metric(
    Gauge,
    "app_model_drift_psi",
    "Max feature PSI vs training baseline (OMEGA standard)",
)
APP_CO2_SAVED = _metric(
    Counter,
    "app_estimated_co2_saved_kg",
    "Estimated CO2 saved via forecast-driven optimization (kg)",
)
# Pipeline V2 — online feature path observability
ONLINE_FEATURE_UPSERTS = _metric(
    Counter, "online_feature_upserts_total", "Online feature cache upserts"
)
ONLINE_PREDICT_COUNTER = _metric(
    Counter, "predict_from_online_total", "Predictions served from online features"
)
ONLINE_FEATURE_AGE = _metric(
    Gauge,
    "online_feature_age_seconds",
    "Age of the latest online campus feature vector",
)
PIPELINE_V2_STAGE = _metric(
    Gauge,
    "pipeline_v2_stage",
    "Pipeline V2 stage marker (1=online_ready)",
    labelnames=("stage",),
)

# ── Background telemetry loop (started in lifespan) ───────────────────────────
TELEMETRY_LOOP: TelemetryLoop | None = None
WARMUP_BATCH_SIZE = int(os.getenv("TELEMETRY_WARMUP_BATCH", "10"))
_MODEL_VERSION_LABEL = os.getenv("MODEL_NAME", "um6p-lightgbm-campus")


def _observe_predict_metrics(latency_s: float, n: int = 1, status: str = "ok") -> None:
    """Always bump the Prometheus registry used by /metrics + Grafana."""
    PREDICT_COUNTER.inc(n)
    PREDICT_LATENCY.observe(latency_s)
    PREDICTION_LATENCY.observe(latency_s)
    APP_PREDICT_LATENCY.observe(latency_s)
    APP_PREDICTIONS.labels(model_version=_MODEL_VERSION_LABEL, status=status).inc(n)
    # Demo proxy: small CO2 credit per successful inference (forecast-driven ops).
    if status == "ok":
        APP_CO2_SAVED.inc(0.0004 * n)


def _observe_anomaly_metrics(latency_s: float, is_anomaly: bool, severity: str = "campus") -> None:
    ANOMALY_COUNTER.inc()
    ANOMALY_PREDICTIONS.inc()
    ANOMALY_LATENCY.observe(latency_s)
    if is_anomaly:
        ANOMALY_DETECTED.inc()
        APP_ANOMALIES.labels(severity=severity).inc()


@asynccontextmanager
async def _lifespan(_app: FastAPI):
    """Start OMEGA telemetry + inference loop so Prometheus/Grafana stay populated."""
    global TELEMETRY_LOOP
    if telemetry_enabled_for_kind(MODEL_KIND) and MODEL_OK:
        # Immediate non-zero metrics before the first 5s tick.
        await asyncio.to_thread(_warmup_prediction_batch, WARMUP_BATCH_SIZE)

        def _loop_predict(features: dict) -> None:
            predict(PredictRequest(building_id=1, features=Features(**features)))
            TELEMETRY_TICKS.inc()

        def _loop_anomaly(features: dict) -> None:
            if ANOMALY_OK:
                detect_anomaly(AnomalyRequest(building_id=1, features=AnomalyFeatures(**features)))

        TELEMETRY_LOOP = TelemetryLoop(
            on_predict=_loop_predict,
            on_anomaly=_loop_anomaly if ANOMALY_OK else None,
        )
        await TELEMETRY_LOOP.start()
        logger.info(
            "Telemetry loop ON | warmup_batch={} | metrics: app_predictions_total, "
            "app_anomalies_detected_total, app_prediction_latency_seconds",
            WARMUP_BATCH_SIZE,
        )

    yield

    if TELEMETRY_LOOP is not None:
        await TELEMETRY_LOOP.stop()
        TELEMETRY_LOOP = None


# ── App init ──────────────────────────────────────────────────────────────────
app = FastAPI(
    title="Smart-Eng Energy Prediction API",
    description=_DESC.get(MODEL_KIND, _DESC["ashrae"]),
    version="1.0.0",
    lifespan=_lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ── Feature schemas per model kind ─────────────────────────────────────────────
ASHRAE_FEATURE_COLS = [
    "hour_sin",
    "hour_cos",
    "dow_sin",
    "dow_cos",
    "month_sin",
    "month_cos",
    "is_weekend",
    "is_holiday",
    "lag_1h",
    "lag_24h",
    "lag_168h",
    "rolling_mean_24h",
    "rolling_std_24h",
    "rolling_mean_168h",
    "rolling_std_168h",
    "air_temperature",
    "dew_temperature",
    "wind_speed",
    "cloud_coverage",
    "sea_level_pressure",
    "HDD",
    "CDD",
    "temp_x_hour",
    "square_feet",
]

UM6P_FEATURE_COLS = [
    "hour_sin",
    "hour_cos",
    "dow_sin",
    "dow_cos",
    "month_sin",
    "month_cos",
    "doy_sin",
    "doy_cos",
    "is_weekend",
    "is_break",
    "load_lag_1h",
    "load_lag_24h",
    "load_lag_168h",
    "rolling_mean_24h",
    "rolling_std_24h",
    "rolling_mean_168h",
    "temperature_c",
    "relative_humidity_pct",
    "temp_x_hour",
    "HDD",
    "CDD",
    "temp_x_humidity",
    "wind_speed",
]

# Isolation-Forest anomaly detector (leaner set; campus load + context).
# Order must match the trained bundle; realigned from bundle["features"] at load.
UM6P_ANOMALY_COLS = [
    "campus_load_kw",
    "load_lag_1h",
    "load_lag_24h",
    "load_lag_168h",
    "rolling_mean_24h",
    "rolling_std_24h",
    "load_residual_24h",
    "load_zscore_24h",
    "hour_sin",
    "hour_cos",
    "dow_sin",
    "is_break",
    "temperature_c",
    "gu_share",
    "science_share",
    "engineering_share",
]

# ── Model loading ─────────────────────────────────────────────────────────────
MLFLOW_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
MODEL_URI = os.getenv("MODEL_URI") or None
MODEL_STAGE = os.getenv("MODEL_STAGE", "Production")
MODEL_VERSION = os.getenv("MODEL_VERSION", "")
_SERVING_DIR = Path(__file__).resolve().parent
_UM6P_ARTIFACTS = _SERVING_DIR.parent / "artifacts" / "um6p"


def _resolve_um6p_artifact(env_var: str, *candidates: str) -> str:
    """Pick the first existing UM6P artifact path (Docker mount or local dev tree).

    When the env var is set explicitly, honour it even if the file is missing
    (tests and custom deployments). Auto-discovery runs only when unset.
    """
    explicit = os.getenv(env_var)
    if explicit:
        return explicit
    for rel in candidates:
        for base in (Path("/app/um6p_artifacts"), _UM6P_ARTIFACTS):
            path = base / rel if not Path(rel).is_absolute() else Path(rel)
            if path.exists():
                return str(path)
    return str(_UM6P_ARTIFACTS / candidates[0])


UM6P_MODEL_PATH = _resolve_um6p_artifact(
    "UM6P_MODEL_PATH",
    "um6p_lightgbm_campus.pkl",
    "um6p_best_campus.pkl",
    "um6p_xgb_campus.pkl",
)
UM6P_ANOMALY_PATH = _resolve_um6p_artifact("UM6P_ANOMALY_PATH", "um6p_if_campus.pkl")
ANOMALY_MODEL_NAME = os.getenv("ANOMALY_MODEL_NAME", "um6p-anomaly-if")
MODEL_NAME = os.getenv(
    "MODEL_NAME",
    "um6p-lightgbm-campus" if MODEL_KIND == "um6p" else "ashrae-xgboost-elec",
)

FEATURE_COLS = UM6P_FEATURE_COLS if MODEL_KIND == "um6p" else ASHRAE_FEATURE_COLS


def _load_model():
    """Return the prediction model for the active MODEL_KIND.

    For UM6P we load a joblib bundle {"model", "features", ...} and align the
    active FEATURE_COLS to whatever the model was actually trained on.
    """
    global FEATURE_COLS
    if MODEL_KIND == "um6p":
        bundle = joblib.load(UM6P_MODEL_PATH)
        if isinstance(bundle, dict):
            if bundle.get("features"):
                FEATURE_COLS = list(bundle["features"])
            return bundle["model"]
        return bundle
    if MODEL_URI:
        import mlflow.pyfunc

        return mlflow.pyfunc.load_model(MODEL_URI)
    import mlflow

    mlflow.set_tracking_uri(MLFLOW_URI)
    return mlflow.pyfunc.load_model(f"models:/{MODEL_NAME}/{MODEL_STAGE}")


try:
    MODEL = _load_model()
    MODEL_OK = True
    if MODEL_KIND == "um6p":
        source = UM6P_MODEL_PATH
    else:
        source = MODEL_URI or f"models:/{MODEL_NAME}/{MODEL_STAGE}"
    logger.info("Model loaded ({}) from {}.", MODEL_KIND, source)
except Exception as e:
    MODEL_OK = False
    MODEL = None
    logger.error("Model load failed: {}", e)


# ── Anomaly model (UM6P Isolation Forest) ──────────────────────────────────────
ANOMALY_FEATURE_COLS = list(UM6P_ANOMALY_COLS)


def _load_anomaly_model():
    """Return the Isolation-Forest sklearn Pipeline for UM6P.

    Bundle shape (see train_um6p_anomaly.py):
        {"pipeline": Pipeline, "features": [...], "meta": {...}}
    Aligns ANOMALY_FEATURE_COLS to the order the pipeline was trained on.
    """
    global ANOMALY_FEATURE_COLS
    bundle = joblib.load(UM6P_ANOMALY_PATH)
    if isinstance(bundle, dict):
        if bundle.get("features"):
            ANOMALY_FEATURE_COLS = list(bundle["features"])
        return bundle.get("pipeline") or bundle.get("model")
    return bundle


# Anomaly detection is a UM6P-only capability; skip entirely for ASHRAE mode.
if MODEL_KIND == "um6p":
    try:
        ANOMALY_MODEL = _load_anomaly_model()
        ANOMALY_OK = True
        logger.info("Anomaly model loaded from {}.", UM6P_ANOMALY_PATH)
    except Exception as e:
        ANOMALY_MODEL = None
        ANOMALY_OK = False
        logger.warning("Anomaly model load failed: {}", e)
else:
    ANOMALY_MODEL = None
    ANOMALY_OK = False


# ── Data-drift monitor (UM6P only) ─────────────────────────────────────────────
UM6P_DRIFT_BASELINE_PATH = _resolve_um6p_artifact(
    "UM6P_DRIFT_BASELINE_PATH", "um6p_drift_baseline.json"
)
if MODEL_KIND == "um6p":
    from drift import DriftMonitor

    DRIFT = DriftMonitor(UM6P_DRIFT_BASELINE_PATH)
    logger.info(
        "Drift monitor {} ({} features).",
        "enabled" if DRIFT.enabled else "disabled",
        len(DRIFT.features),
    )
else:
    DRIFT = None


def _refresh_drift_metrics() -> None:
    """Push the latest PSI per feature into the Prometheus gauge."""
    if DRIFT is None or not DRIFT.enabled:
        return
    max_psi = 0.0
    for feat, score in DRIFT.scores().items():
        psi = float(score["psi"])
        DRIFT_PSI.labels(feature=feat).set(psi)
        max_psi = max(max_psi, psi)
    APP_DRIFT_PSI.set(max_psi)


# ── Schemas ───────────────────────────────────────────────────────────────────
class AshraeFeatures(BaseModel):
    hour_sin: float
    hour_cos: float
    dow_sin: float
    dow_cos: float
    month_sin: float
    month_cos: float
    is_weekend: int = Field(ge=0, le=1)
    is_holiday: int = Field(ge=0, le=1)
    lag_1h: float = Field(ge=0)
    lag_24h: float = Field(ge=0)
    lag_168h: float = Field(ge=0)
    rolling_mean_24h: float = Field(ge=0)
    rolling_std_24h: float = Field(ge=0)
    rolling_mean_168h: float = Field(ge=0)
    rolling_std_168h: float = Field(ge=0)
    air_temperature: float
    dew_temperature: float
    wind_speed: float = Field(ge=0)
    cloud_coverage: float = Field(ge=0, le=9)
    sea_level_pressure: float
    HDD: float = Field(ge=0)
    CDD: float = Field(ge=0)
    temp_x_hour: float
    square_feet: float = Field(gt=0)

    class Config:
        extra = "forbid"


class Um6pFeatures(BaseModel):
    """Feature schema for the UM6P Benguerir campus forecast model."""

    hour_sin: float
    hour_cos: float
    dow_sin: float
    dow_cos: float
    month_sin: float
    month_cos: float
    doy_sin: float
    doy_cos: float
    is_weekend: int = Field(ge=0, le=1)
    is_break: int = Field(ge=0, le=1)
    load_lag_1h: float = Field(ge=0)
    load_lag_24h: float = Field(ge=0)
    load_lag_168h: float = Field(ge=0)
    rolling_mean_24h: float = Field(ge=0)
    rolling_std_24h: float = Field(ge=0)
    rolling_mean_168h: float = Field(ge=0)
    temperature_c: float
    relative_humidity_pct: float = Field(ge=0, le=100)
    temp_x_hour: float
    HDD: float = Field(ge=0)
    CDD: float = Field(ge=0)
    temp_x_humidity: float
    wind_speed: float = Field(ge=0)

    class Config:
        extra = "forbid"


class AnomalyFeatures(BaseModel):
    """Feature schema for the UM6P Isolation-Forest anomaly detector.

    Leaner than the forecast schema: campus load + lags/rolling, load residual
    and z-score, minimal calendar/weather context, and pole load shares.
    """

    campus_load_kw: float = Field(ge=0, description="Observed campus load (kW) for the hour")
    load_lag_1h: float = Field(ge=0)
    load_lag_24h: float = Field(ge=0)
    load_lag_168h: float = Field(ge=0)
    rolling_mean_24h: float = Field(ge=0)
    rolling_std_24h: float = Field(ge=0)
    load_residual_24h: float = Field(description="load - rolling_mean_24h")
    load_zscore_24h: float = Field(description="(load - mean_24h) / std_24h")
    hour_sin: float
    hour_cos: float
    dow_sin: float
    is_break: int = Field(ge=0, le=1)
    temperature_c: float
    gu_share: float = Field(ge=0, le=1, description="Guelmim pole load share")
    science_share: float = Field(ge=0, le=1, description="Science pole load share")
    engineering_share: float = Field(ge=0, le=1, description="Engineering pole load share")

    class Config:
        extra = "forbid"


class AnomalyRequest(BaseModel):
    building_id: int = 0
    features: AnomalyFeatures


class AnomalyResponse(BaseModel):
    building_id: int
    is_anomaly: bool
    label: str
    anomaly_score: float
    threshold: float
    detection_ts: str
    model_name: str


# Active request feature schema (chosen at import from MODEL_KIND).
Features = Um6pFeatures if MODEL_KIND == "um6p" else AshraeFeatures


class PredictRequest(BaseModel):
    building_id: int
    features: Features


class PredictResponse(BaseModel):
    building_id: int
    predicted_kwh: float
    prediction_ts: str
    model_name: str
    model_stage: str


class BatchRequest(BaseModel):
    instances: list[PredictRequest]


# ── Helpers ───────────────────────────────────────────────────────────────────
def _predict_df(instances: list[PredictRequest]) -> np.ndarray:
    rows = [inst.features.dict() for inst in instances]
    df = pd.DataFrame(rows)[FEATURE_COLS]
    preds = MODEL.predict(df)
    return np.maximum(preds, 0.0)


# ── Endpoints ─────────────────────────────────────────────────────────────────
@app.get("/", include_in_schema=False)
def root():
    """Redirect browser visitors to Swagger UI (no handler on bare / otherwise)."""
    return RedirectResponse(url="/docs")


@app.get("/health", tags=["Monitoring"])
def health(validate: bool = False):
    """Basic health endpoint. Set `?validate=true` to run a quick sample prediction."""
    status = "healthy" if MODEL_OK else "degraded"
    info = {
        "status": status,
        "model_loaded": MODEL_OK,
        "model_name": MODEL_NAME,
        "model_stage": MODEL_STAGE,
        "anomaly_loaded": ANOMALY_OK,
        "telemetry_loop": TELEMETRY_LOOP.state.running if TELEMETRY_LOOP else False,
        "ts": datetime.now(UTC).isoformat(),
    }
    if validate:
        if not MODEL_OK:
            info.update({"validation": "skipped", "validation_error": "model not loaded"})
            return info
        # build a conservative sample input that satisfies validators
        sample = {c: 0.0 for c in FEATURE_COLS}
        if "square_feet" in sample:
            sample["square_feet"] = 1000.0
        if "sea_level_pressure" in sample:
            sample["sea_level_pressure"] = 1013.25
        try:
            df = pd.DataFrame([sample])[FEATURE_COLS]
            pred = float(MODEL.predict(df)[0])
            info.update({"validation": "ok", "sample_prediction": round(max(pred, 0.0), 4)})
        except Exception as e:
            info.update({"validation": "failed", "validation_error": str(e)})
    return info


@app.get("/model-info", tags=["Monitoring"])
def model_info():
    if not MODEL_OK:
        raise HTTPException(503, "Model not available")
    if MODEL_KIND == "um6p":
        metrics: dict = {}
        try:
            bundle = joblib.load(UM6P_MODEL_PATH)
            if isinstance(bundle, dict) and isinstance(bundle.get("metrics"), dict):
                metrics = dict(bundle["metrics"])
        except Exception:  # noqa: BLE001
            metrics = {}
        wape = metrics.get("WAPE_%", metrics.get("wape"))
        return {
            "name": MODEL_NAME,
            "version": MODEL_VERSION or "bundled",
            "stage": MODEL_STAGE,
            "source": UM6P_MODEL_PATH,
            "n_features": len(FEATURE_COLS),
            "metrics": metrics,
            "wape": wape,
            "model_kind": "um6p",
        }
    if MODEL_URI:
        return {
            "name": MODEL_NAME,
            "version": MODEL_VERSION or "bundled",
            "stage": MODEL_STAGE,
            "source": MODEL_URI,
        }
    import mlflow

    client = mlflow.tracking.MlflowClient()
    versions = client.get_latest_versions(MODEL_NAME, stages=[MODEL_STAGE])
    if not versions:
        raise HTTPException(404, f"No model version in stage {MODEL_STAGE}")
    mv = versions[0]
    return {"name": mv.name, "version": mv.version, "stage": mv.current_stage, "run_id": mv.run_id}


@app.post("/reload-model", tags=["Monitoring"])
def reload_model():
    """Attempt to reload the model from the MLflow model registry.
    Useful during development or when a new model is promoted.
    """
    global MODEL, MODEL_OK
    try:
        MODEL = _load_model()
        MODEL_OK = True
        logger.info("Model reloaded: '{}' stage='{}'", MODEL_NAME, MODEL_STAGE)
        return {
            "status": "reloaded",
            "model_name": MODEL_NAME,
            "model_stage": MODEL_STAGE,
            "ts": datetime.now(UTC).isoformat(),
        }
    except Exception as e:
        MODEL_OK = False
        logger.error("Model reload failed: {}", e)
        raise HTTPException(500, str(e)) from None


@app.post("/predict", response_model=PredictResponse, tags=["Prediction"])
def predict(req: PredictRequest):
    if not MODEL_OK:
        raise HTTPException(503, "Model not available")
    t0 = time.perf_counter()
    try:
        val = float(_predict_df([req])[0])
    except Exception as e:
        ERROR_COUNTER.inc()
        _observe_predict_metrics(time.perf_counter() - t0, n=1, status="error")
        raise HTTPException(500, str(e)) from None
    _observe_predict_metrics(time.perf_counter() - t0, n=1)
    if DRIFT is not None and DRIFT.enabled:
        DRIFT.record(req.features.dict())
        _refresh_drift_metrics()
    return PredictResponse(
        building_id=req.building_id,
        predicted_kwh=round(val, 4),
        prediction_ts=datetime.now(UTC).isoformat(),
        model_name=MODEL_NAME,
        model_stage=MODEL_STAGE,
    )


@app.post("/predict/batch", tags=["Prediction"])
def predict_batch(req: BatchRequest):
    if not MODEL_OK:
        raise HTTPException(503, "Model not available")
    if len(req.instances) > 1000:
        raise HTTPException(400, "Max 1000 instances per batch")
    t0 = time.perf_counter()
    try:
        preds = _predict_df(req.instances)
    except Exception as e:
        ERROR_COUNTER.inc()
        _observe_predict_metrics(time.perf_counter() - t0, n=len(req.instances), status="error")
        raise HTTPException(500, str(e)) from None
    _observe_predict_metrics(time.perf_counter() - t0, n=len(req.instances))
    if DRIFT is not None and DRIFT.enabled:
        for inst in req.instances:
            DRIFT.record(inst.features.dict())
        _refresh_drift_metrics()
    return {
        "predictions": [round(float(p), 4) for p in preds],
        "count": len(preds),
        "prediction_ts": datetime.now(UTC).isoformat(),
    }


class OnlineFeaturesUpsert(BaseModel):
    """Upsert latest campus features into the Pipeline V2 online cache."""

    features: Um6pFeatures
    anomaly_features: AnomalyFeatures | None = None
    source: str = "api"
    entity: str = "campus_um6p"


def _refresh_online_metrics() -> None:
    age = ONLINE_FEATURE_STORE.freshness_seconds()
    if age is not None:
        ONLINE_FEATURE_AGE.set(age)
    PIPELINE_V2_STAGE.labels(stage="online_ready").set(
        1.0 if ONLINE_FEATURE_STORE.get() is not None else 0.0
    )


@app.get("/features/online", tags=["Pipeline V2"])
def get_online_features(entity: str = "campus_um6p"):
    """Return the latest materialised campus feature vector (online store)."""
    rec = ONLINE_FEATURE_STORE.get(entity)
    _refresh_online_metrics()
    if rec is None:
        raise HTTPException(
            404,
            "No online features yet — wait for telemetry or POST /features/online",
        )
    return rec.to_dict()


@app.post("/features/online", tags=["Pipeline V2"])
def upsert_online_features(body: OnlineFeaturesUpsert):
    """Push a feature vector into the online cache (Kafka/telemetry alternative)."""
    if MODEL_KIND != "um6p":
        raise HTTPException(400, "Online features are UM6P-only")
    try:
        rec = ONLINE_FEATURE_STORE.upsert(
            body.features.dict(),
            entity=body.entity,
            anomaly_features=body.anomaly_features.dict() if body.anomaly_features else None,
            source=body.source,
            contract_version=FEATURE_CONTRACT_VERSION,
        )
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    ONLINE_FEATURE_UPSERTS.inc()
    _refresh_online_metrics()
    return {"status": "ok", **rec.to_dict()}


@app.post("/predict/online", response_model=PredictResponse, tags=["Pipeline V2"])
def predict_online(building_id: int = 1, entity: str = "campus_um6p"):
    """Predict using the latest online feature vector (no explicit features body)."""
    if not MODEL_OK:
        raise HTTPException(503, "Model not available")
    if MODEL_KIND != "um6p":
        raise HTTPException(400, "predict/online is UM6P-only")
    rec = ONLINE_FEATURE_STORE.get(entity)
    _refresh_online_metrics()
    if rec is None:
        raise HTTPException(404, "No online features available")
    if rec.is_stale():
        raise HTTPException(
            409,
            f"Online features stale (age={rec.age_seconds():.1f}s). "
            "POST /features/online or wait for telemetry.",
        )
    req = PredictRequest(building_id=building_id, features=Um6pFeatures(**rec.features))
    resp = predict(req)
    ONLINE_PREDICT_COUNTER.inc()
    return resp


@app.get("/pipeline/v2/status", tags=["Pipeline V2"])
def pipeline_v2_status():
    """Lightweight status of the Pipeline V2 online path."""
    rec = ONLINE_FEATURE_STORE.get()
    _refresh_online_metrics()
    return {
        "pipeline": "v2",
        "feature_contract_version": FEATURE_CONTRACT_VERSION,
        "model_kind": MODEL_KIND,
        "online_features": rec.to_dict() if rec else None,
        "upsert_count": ONLINE_FEATURE_STORE.upsert_count,
        "telemetry_loop": TELEMETRY_LOOP.state.running if TELEMETRY_LOOP else False,
    }


@app.post("/anomaly", response_model=AnomalyResponse, tags=["Anomaly"])
def detect_anomaly(req: AnomalyRequest):
    """Flag anomalous campus-load hours with the UM6P Isolation Forest.

    Returns the raw IF `anomaly_score` (sklearn `decision_function`): values
    below the threshold (0.0) are anomalies. `is_anomaly` mirrors the model's
    own `predict` label (-1 = anomaly, 1 = normal).
    """
    if not ANOMALY_OK or ANOMALY_MODEL is None:
        raise HTTPException(503, "Anomaly model not available (UM6P mode only)")
    t0 = time.perf_counter()
    try:
        row = req.features.dict()
        # Trained on a bare ndarray (RobustScaler fitted without feature
        # names) → pass values to keep sklearn from warning on names.
        X = pd.DataFrame([row])[ANOMALY_FEATURE_COLS].to_numpy(dtype=float)
        label = int(ANOMALY_MODEL.predict(X)[0])
        score = float(ANOMALY_MODEL.decision_function(X)[0])
    except Exception as e:
        ERROR_COUNTER.inc()
        raise HTTPException(500, str(e)) from None
    _observe_anomaly_metrics(time.perf_counter() - t0, is_anomaly=(label == -1))
    return AnomalyResponse(
        building_id=req.building_id,
        is_anomaly=(label == -1),
        label="anomaly" if label == -1 else "normal",
        anomaly_score=round(score, 6),
        threshold=0.0,
        detection_ts=datetime.now(UTC).isoformat(),
        model_name=ANOMALY_MODEL_NAME,
    )


def _warmup_prediction_batch(n: int = 10) -> None:
    """Run a seed batch so /metrics is non-zero before the first Grafana scrape."""
    if not MODEL_OK or MODEL_KIND != "um6p":
        return
    sample = {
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
    anomaly_sample = {
        "campus_load_kw": 235.0,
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
    }
    ok = 0
    for i in range(max(1, n)):
        jitter = 1.0 + 0.01 * i
        feats = dict(sample)
        feats["load_lag_1h"] = 240.0 * jitter
        feats["temperature_c"] = 24.0 + 0.1 * i
        try:
            predict(PredictRequest(building_id=1, features=Features(**feats)))
            if ANOMALY_OK:
                afeats = dict(anomaly_sample)
                afeats["campus_load_kw"] = 235.0 + i
                detect_anomaly(AnomalyRequest(building_id=1, features=AnomalyFeatures(**afeats)))
            ok += 1
        except Exception as exc:  # noqa: BLE001
            logger.warning("Warmup predict {} failed: {}", i, exc)
    logger.info("Warmup batch complete: {}/{} → predictions_total incremented", ok, n)


@app.get("/telemetry/status", tags=["Monitoring"])
def telemetry_status():
    """Background OMEGA telemetry producer state (MQTT/Kafka/inference loop)."""
    if TELEMETRY_LOOP is None:
        return {
            "enabled": telemetry_enabled_for_kind(MODEL_KIND),
            "running": False,
            "reason": "loop not started (disabled or model unavailable)",
        }
    s = TELEMETRY_LOOP.state
    return {
        "enabled": True,
        "running": s.running,
        "interval_sec": TELEMETRY_LOOP.interval_sec,
        "data_mode": TELEMETRY_DATA_MODE,
        "ticks": s.ticks,
        "predictions": s.predictions,
        "anomalies": s.anomalies,
        "mqtt_sent": s.mqtt_sent,
        "kafka_sent": s.kafka_sent,
        "last_tick_ts": s.last_tick_ts,
        "last_error": s.last_error,
    }


@app.get("/drift", tags=["Monitoring"])
def drift():
    """Data-drift status (PSI of recent inputs vs training baseline, UM6P only).

    PSI < 0.10 = no drift · 0.10-0.25 = moderate · > 0.25 = significant.
    Needs at least `min_samples` recent predictions to report a feature.
    """
    if DRIFT is None or not DRIFT.enabled:
        raise HTTPException(503, "Drift monitor not available (UM6P mode + baseline required)")
    _refresh_drift_metrics()
    return DRIFT.summary()


class RetrainRequest(BaseModel):
    force: bool = True
    source: str = "api"
    dry_run: bool = False


class MlopsStatusUpdate(BaseModel):
    state: str = Field(..., pattern="^(idle|running|success|failed)$")
    message: str = ""
    reason: str = ""
    source: str = "external"


class AuditRequest(BaseModel):
    push_notion: bool = True
    api_base: str | None = None


def _project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _run_retrain_job(force: bool, source: str, dry_run: bool) -> None:
    """Background worker: invoke drift_retrain_loop.py and update MLOps status."""
    script = _project_root() / "pipeline_2_ai" / "scripts" / "drift_retrain_loop.py"
    mlops_status.mark_running(reason="api_retrain", source=source)
    cmd = [sys.executable, str(script), "--api-url", "http://127.0.0.1:8000"]
    if force:
        cmd.append("--force")
    if dry_run:
        cmd.append("--dry-run")
    try:
        proc = subprocess.run(cmd, cwd=str(_project_root()), timeout=3600)
        if proc.returncode == 0:
            mlops_status.mark_success("Retrain chain finished OK")
        elif proc.returncode == 2:
            mlops_status.set_status(
                "idle",
                message="Dry-run: drift detected, retrain skipped",
                reason="dry_run",
                source=source,
            )
        else:
            mlops_status.mark_failed(f"Retrain exited with code {proc.returncode}")
    except Exception as exc:  # noqa: BLE001
        logger.exception("Retrain job crashed")
        mlops_status.mark_failed(str(exc))


@app.post("/retrain", tags=["MLOps"])
def retrain(req: RetrainRequest, background_tasks: BackgroundTasks):
    """Trigger the closed-loop retrain chain (async). Updates /mlops/status."""
    current = mlops_status.get_status()
    if current.get("state") == "running":
        return {"status": "already_running", **current}
    background_tasks.add_task(_run_retrain_job, req.force, req.source, req.dry_run)
    snap = mlops_status.mark_running(reason="queued", source=req.source)
    return {"status": "queued", **snap}


@app.get("/mlops/status", tags=["MLOps"])
def mlops_get_status():
    """Retrain lifecycle + node color hints for OMEGA OS."""
    return mlops_status.get_status()


@app.post("/mlops/status", tags=["MLOps"])
def mlops_post_status(body: MlopsStatusUpdate):
    """Allow the drift loop / CI to push retrain state (OMEGA node coloring)."""
    return mlops_status.set_status(
        body.state,
        reason=body.reason,
        source=body.source,
        message=body.message,
    )


@app.get("/mlops/events", tags=["MLOps"])
async def mlops_events():
    """SSE stream of MLOps status changes (retrain red→green for OMEGA)."""
    queue: asyncio.Queue = asyncio.Queue()
    loop = asyncio.get_event_loop()

    def _on_update(snap: dict) -> None:
        loop.call_soon_threadsafe(queue.put_nowait, snap)

    unsub = mlops_status.subscribe(_on_update)

    async def generate():
        try:
            # Immediate snapshot so clients sync on connect.
            yield f"data: {json.dumps(mlops_status.get_status())}\n\n"
            while True:
                try:
                    snap = await asyncio.wait_for(queue.get(), timeout=25.0)
                    yield f"data: {json.dumps(snap)}\n\n"
                except TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            unsub()

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.post("/audit/generate", tags=["Audit"])
@app.post("/api/audit/generate", tags=["Audit"])
def audit_generate(body: AuditRequest = AuditRequest()):
    """Generate an executive audit PDF (+ optional Notion page).

    Uses in-process snapshots (no self-HTTP) so a single uvicorn worker cannot deadlock.
    """
    try:
        health_snap = health(validate=False)
        try:
            model_snap = model_info()
        except Exception:  # noqa: BLE001
            model_snap = {"error": "model-info unavailable"}
        try:
            drift_snap = (
                drift() if DRIFT is not None and DRIFT.enabled else {"error": "drift disabled"}
            )
        except Exception:  # noqa: BLE001
            drift_snap = {"error": "drift unavailable"}
        data = assemble_audit_data(
            health=health_snap if isinstance(health_snap, dict) else {},
            model=model_snap if isinstance(model_snap, dict) else {},
            drift=drift_snap if isinstance(drift_snap, dict) else {},
            mlops=mlops_status.get_status(),
        )
        result = generate_audit(push_notion=body.push_notion, data=data)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Audit generation failed")
        raise HTTPException(500, f"Audit generation failed: {exc}") from exc

    pdf = result["pdf_bytes"]
    notion = result.get("notion") or {}
    headers = {
        "Content-Disposition": f'attachment; filename="{result["filename"]}"',
        "X-Notion-Ok": "1" if notion.get("ok") else "0",
    }
    if notion.get("url"):
        headers["X-Notion-Url"] = str(notion["url"])
    return Response(content=pdf, media_type="application/pdf", headers=headers)


@app.get("/metrics", tags=["Monitoring"])
def metrics():
    """Prometheus scrape endpoint."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False, workers=4)
