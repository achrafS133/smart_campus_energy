from __future__ import annotations

import os
from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class BatchScorer:
    def __init__(self, model_path: str, execution_provider: str = "CPUExecutionProvider", batch_size: int = 1000) -> None:
        self.model_path = model_path
        self.batch_size = batch_size
        self.session: Any = None
        self._load_model(execution_provider)

    def _load_model(self, execution_provider: str) -> None:
        try:
            import onnxruntime as ort
            sess_opts = ort.SessionOptions()
            sess_opts.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            self.session = ort.InferenceSession(
                self.model_path, sess_opts, providers=[execution_provider]
            )
            logger.info("batch_scorer_model_loaded", path=self.model_path)
        except Exception as e:
            logger.error("batch_scorer_model_load_failed", error=str(e))
            self.session = None

    def score_batch(self, features: np.ndarray) -> np.ndarray:
        if self.session is None:
            raise RuntimeError("Model not loaded")
        input_name = self.session.get_inputs()[0].name
        output_name = self.session.get_outputs()[0].name
        features = features.astype(np.float32)

        results = []
        for i in range(0, len(features), self.batch_size):
            batch = features[i:i + self.batch_size]
            result = self.session.run([output_name], {input_name: batch})[0]
            results.append(result)

        return np.concatenate(results, axis=0)

    def score_spark_udf(self, iterator: Any) -> Any:
        for batch in iterator:
            if hasattr(batch, "toArray"):
                features = np.array(batch.toArray())
            else:
                features = np.array(batch)
            if self.session is not None:
                yield self.score_batch(features)
            else:
                yield np.zeros(len(features))


def create_spark_udf(model_path: str) -> Any:
    scorer = BatchScorer(model_path)

    def udf_func(features: Any) -> Any:
        return scorer.score_spark_udf(iter([features]))

    return udf_func
