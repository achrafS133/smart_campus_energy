from __future__ import annotations

import logging
import os
import time
from contextlib import contextmanager
from enum import Enum
from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class CircuitState(str, Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half_open"


class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 30.0, half_open_max_calls: int = 2) -> None:
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls
        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time: float = 0.0
        self.half_open_calls = 0

    def can_execute(self) -> bool:
        if self.state == CircuitState.CLOSED:
            return True
        if self.state == CircuitState.OPEN:
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = CircuitState.HALF_OPEN
                self.half_open_calls = 0
                return True
            return False
        if self.state == CircuitState.HALF_OPEN:
            return self.half_open_calls < self.half_open_max_calls
        return False

    def record_success(self) -> None:
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.CLOSED
        self.failure_count = 0

    def record_failure(self) -> None:
        self.failure_count += 1
        self.last_failure_time = time.time()
        if self.state == CircuitState.HALF_OPEN:
            self.state = CircuitState.OPEN
        elif self.failure_count >= self.failure_threshold:
            self.state = CircuitState.OPEN


class ONNXModelSession:
    def __init__(self, model_path: str, execution_provider: str = "CPUExecutionProvider", inter_op_threads: int = 4, intra_op_threads: int = 4, timeout_ms: int = 100) -> None:
        self.model_path = model_path
        self.execution_provider = execution_provider
        self.timeout_ms = timeout_ms
        self.session: Any = None
        self.input_name: str = ""
        self.output_name: str = ""
        self._load_model(inter_op_threads, intra_op_threads)

    def _load_model(self, inter_op_threads: int, intra_op_threads: int) -> None:
        try:
            import onnxruntime as ort
            sess_opts = ort.SessionOptions()
            sess_opts.inter_op_num_threads = inter_op_threads
            sess_opts.intra_op_num_threads = intra_op_threads
            sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            self.session = ort.InferenceSession(self.model_path, sess_opts, providers=[self.execution_provider])
            input_info = self.session.get_inputs()[0]
            self.input_name = input_info.name
            self.output_name = self.session.get_outputs()[0].name
            logger.info("onnx_model_loaded", path=self.model_path)
        except Exception as e:
            logger.warning("onnx_load_failed", path=self.model_path, error=str(e))
            self.session = None

    def predict(self, input_array: np.ndarray) -> np.ndarray:
        if self.session is None:
            raise RuntimeError(f"ONNX model not loaded: {self.model_path}")
        input_array = input_array.astype(np.float32)
        result = self.session.run([self.output_name], {self.input_name: input_array})
        return result[0]


class InferenceServer:
    def __init__(self, serving_config: dict[str, Any] | None = None) -> None:
        self.config = serving_config or {}
        self.models: dict[str, ONNXModelSession] = {}
        self.circuit_breakers: dict[str, CircuitBreaker] = {}
        self.feast_url = os.getenv("FEAST_SERVING_URL", "http://localhost:6566")
        self._load_models()

    def _load_models(self) -> None:
        models_config = self.config.get("models", {})
        cb_config = self.config.get("circuit_breaker", {})

        for model_name, model_cfg in models_config.items():
            model_uri = model_cfg.get("model_uri", "")
            onnx_cfg = model_cfg.get("onnx_runtime", {})

            local_path = self._resolve_model_path(model_uri)
            if local_path and os.path.exists(local_path):
                session = ONNXModelSession(
                    model_path=local_path,
                    execution_provider=onnx_cfg.get("execution_provider", "CPUExecutionProvider"),
                    inter_op_threads=onnx_cfg.get("inter_op_threads", 4),
                    intra_op_threads=onnx_cfg.get("intra_op_threads", 4),
                    timeout_ms=onnx_cfg.get("timeout_ms", 100),
                )
                self.models[model_name] = session
                self.circuit_breakers[model_name] = CircuitBreaker(
                    failure_threshold=cb_config.get("failure_threshold", 5),
                    recovery_timeout=cb_config.get("recovery_timeout_seconds", 30.0),
                    half_open_max_calls=cb_config.get("half_open_max_calls", 2),
                )
            else:
                logger.warning("model_file_not_found", model=model_name, uri=model_uri)

    @staticmethod
    def _resolve_model_path(model_uri: str) -> str | None:
        if model_uri.startswith("models:/"):
            parts = model_uri[len("models:/"):].split("/")
            if len(parts) >= 2:
                return f"models/{parts[0].replace('-', '_')}.onnx"
        if model_uri.startswith("file://"):
            return model_uri[7:]
        if os.path.exists(model_uri):
            return model_uri
        return None

    def predict(self, model_name: str, features: np.ndarray) -> dict[str, Any]:
        start = time.time()
        cb = self.circuit_breakers.get(model_name)
        if cb and not cb.can_execute():
            return {"error": "circuit_breaker_open", "model": model_name}

        session = self.models.get(model_name)
        if session is None:
            return {"error": "model_not_found", "model": model_name}

        try:
            result = session.predict(features)
            latency_ms = (time.time() - start) * 1000
            if cb:
                cb.record_success()
            return {"prediction": result, "latency_ms": round(latency_ms, 2), "model": model_name}
        except Exception as e:
            if cb:
                cb.record_failure()
            return {"error": str(e), "model": model_name}

    def predict_anomaly(self, features: np.ndarray) -> dict[str, Any]:
        return self.predict("anomaly_detector", features)

    def predict_forecast(self, features: np.ndarray) -> dict[str, Any]:
        return self.predict("load_forecaster", features)

    def predict_occupancy(self, features: np.ndarray) -> dict[str, Any]:
        return self.predict("occupancy_predictor", features)

    def health(self) -> dict[str, Any]:
        return {
            "models_loaded": list(self.models.keys()),
            "circuit_breakers": {name: cb.state.value for name, cb in self.circuit_breakers.items()},
        }


def create_app() -> Any:
    import yaml
    from fastapi import FastAPI, HTTPException
    from pydantic import BaseModel

    config_path = "config/ml/serving_config.yaml"
    with open(config_path) as f:
        serving_config = yaml.safe_load(f)

    server = InferenceServer(serving_config.get("serving", serving_config))
    app = FastAPI(title="Smart Campus ML Inference Server", version="0.1.0")

    class PredictRequest(BaseModel):
        model_name: str
        features: list[list[float]]

    @app.get("/health")
    def health() -> dict:
        return server.health()

    @app.post("/predict")
    def predict(request: PredictRequest) -> dict:
        features = np.array(request.features, dtype=np.float32)
        result = server.predict(request.model_name, features)
        if "error" in result:
            raise HTTPException(status_code=503, detail=result)
        return result

    @app.post("/predict/anomaly")
    def predict_anomaly(request: PredictRequest) -> dict:
        features = np.array(request.features, dtype=np.float32)
        return server.predict_anomaly(features)

    @app.post("/predict/forecast")
    def predict_forecast(request: PredictRequest) -> dict:
        features = np.array(request.features, dtype=np.float32)
        return server.predict_forecast(features)

    @app.post("/predict/occupancy")
    def predict_occupancy(request: PredictRequest) -> dict:
        features = np.array(request.features, dtype=np.float32)
        return server.predict_occupancy(features)

    return app


def main() -> None:
    import uvicorn
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    app = create_app()
    host = os.getenv("INFERENCE_HOST", "0.0.0.0")
    port = int(os.getenv("INFERENCE_PORT", "8000"))
    uvicorn.run(app, host=host, port=port, workers=4, timeout_keep_alive=30)


if __name__ == "__main__":
    main()
