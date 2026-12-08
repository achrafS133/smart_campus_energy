from __future__ import annotations

from typing import Any

import numpy as np

from src.monitoring.structured_logger import get_logger

logger = get_logger(__name__)


class STLIQRDetector:
    def __init__(self, iqr_multiplier: float = 1.5) -> None:
        self.iqr_multiplier = iqr_multiplier
        self.q1: float = 0.0
        self.q3: float = 0.0
        self.lower_bound: float = 0.0
        self.upper_bound: float = 0.0

    def fit(self, values: np.ndarray) -> None:
        self.q1 = float(np.percentile(values, 25))
        self.q3 = float(np.percentile(values, 75))
        iqr = self.q3 - self.q1
        self.lower_bound = self.q1 - self.iqr_multiplier * iqr
        self.upper_bound = self.q3 + self.iqr_multiplier * iqr

    def predict(self, values: np.ndarray) -> np.ndarray:
        return ((values < self.lower_bound) | (values > self.upper_bound)).astype(int)


class IsolationForestDetector:
    def __init__(
        self,
        n_estimators: int = 200,
        max_samples: str | int = "auto",
        contamination: float = 0.02,
        max_features: float = 1.0,
        bootstrap: bool = False,
        random_state: int = 42,
        n_jobs: int = -1,
    ) -> None:
        self.n_estimators = n_estimators
        self.max_samples = max_samples
        self.contamination = contamination
        self.max_features = max_features
        self.bootstrap = bootstrap
        self.random_state = random_state
        self.n_jobs = n_jobs
        self.model: Any = None

    def fit(self, X: np.ndarray) -> None:
        from sklearn.ensemble import IsolationForest

        self.model = IsolationForest(
            n_estimators=self.n_estimators,
            max_samples=self.max_samples,
            contamination=self.contamination,
            max_features=self.max_features,
            bootstrap=self.bootstrap,
            random_state=self.random_state,
            n_jobs=self.n_jobs,
        )
        self.model.fit(X)
        logger.info("isolation_forest_fitted", samples=X.shape[0], features=X.shape[1])

    def predict(self, X: np.ndarray) -> np.ndarray:
        raw = self.model.predict(X)
        return (raw == -1).astype(int)

    def score_samples(self, X: np.ndarray) -> np.ndarray:
        return -self.model.score_samples(X)

    def export_onnx(self, path: str, opset: int = 18) -> None:
        try:
            from skl2onnx import to_onnx
            X_sample = np.zeros((1, self.model.n_features_in_), dtype=np.float32)
            # ai.onnx.ml (the ML ops domain used by sklearn converters) currently
            # tops out at version 3 in skl2onnx, so it must be pinned explicitly.
            onx = to_onnx(self.model, X_sample, target_opset={"": opset, "ai.onnx.ml": 3})
            with open(path, "wb") as f:
                f.write(onx.SerializeToString())
            logger.info("isolation_forecast_exported_onnx", path=path)
        except ImportError:
            import pickle
            with open(path.replace(".onnx", ".pkl"), "wb") as f:
                pickle.dump(self.model, f)
            logger.warning("skl2onnx_not_available_saved_pickle", path=path)


class AnomalyDetector:
    def __init__(
        self,
        n_estimators: int = 200,
        contamination: float = 0.02,
        max_features: float = 1.0,
        bootstrap: bool = False,
        random_state: int = 42,
        n_jobs: int = -1,
    ) -> None:
        self.stl_iqr = STLIQRDetector(iqr_multiplier=1.5)
        self.isolation_forest = IsolationForestDetector(
            n_estimators=n_estimators,
            contamination=contamination,
            max_features=max_features,
            bootstrap=bootstrap,
            random_state=random_state,
            n_jobs=n_jobs,
        )
        self.is_fitted = False

    def fit(self, X: np.ndarray) -> None:
        if X.ndim == 1:
            X = X.reshape(-1, 1)
        self.stl_iqr.fit(X[:, 0])
        self.isolation_forest.fit(X)
        self.is_fitted = True
        logger.info("anomaly_detector_fitted", samples=X.shape[0])

    def predict_cascade(self, X: np.ndarray) -> np.ndarray:
        if X.ndim == 1:
            X = X.reshape(-1, 1)

        tier1 = self.stl_iqr.predict(X[:, 0])
        tier2 = self.isolation_forest.predict(X)

        result = np.maximum(tier1, tier2)
        return result

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.predict_cascade(X)

    def score_samples(self, X: np.ndarray) -> np.ndarray:
        if X.ndim == 1:
            X = X.reshape(-1, 1)
        return self.isolation_forest.score_samples(X)

    def tune_threshold(self, X: np.ndarray, y_true: Any) -> float:
        """Pick score threshold on validation data to maximize F1 (IF scores only)."""
        scores = self.score_samples(X)
        y = np.asarray(y_true, dtype=int)
        if y.sum() == 0:
            return float(np.percentile(scores, 98))

        best_f1, best_t = 0.0, float(np.percentile(scores, 98))
        for pct in range(50, 100):
            t = float(np.percentile(scores, pct))
            y_pred = (scores >= t).astype(int)
            tp = int(np.sum((y == 1) & (y_pred == 1)))
            fp = int(np.sum((y == 0) & (y_pred == 1)))
            fn = int(np.sum((y == 1) & (y_pred == 0)))
            prec = tp / (tp + fp) if (tp + fp) else 0.0
            rec = tp / (tp + fn) if (tp + fn) else 0.0
            f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
            if f1 > best_f1:
                best_f1, best_t = f1, t
        self.score_threshold = best_t
        return best_t

    def predict_with_threshold(self, X: np.ndarray, threshold: float | None = None) -> np.ndarray:
        t = threshold if threshold is not None else getattr(self, "score_threshold", None)
        scores = self.score_samples(X)
        if t is None:
            return self.isolation_forest.predict(X)
        return (scores >= t).astype(int)

    def evaluate(self, X: np.ndarray, y_true: Any = None, f1_min: float = 0.75, threshold: float | None = None) -> dict[str, float]:
        if y_true is not None and threshold is not None:
            y_pred = self.predict_with_threshold(X, threshold)
        else:
            y_pred = self.predict(X)

        if y_true is not None:
            y_true_arr = np.array(y_true)
            tp = int(np.sum((y_true_arr == 1) & (y_pred == 1)))
            fp = int(np.sum((y_true_arr == 0) & (y_pred == 1)))
            fn = int(np.sum((y_true_arr == 1) & (y_pred == 0)))
            precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
            f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
            out = {
                "f1_score": round(f1, 4),
                "precision": round(precision, 4),
                "recall": round(recall, 4),
                "passes_gate": f1 >= f1_min,
            }
            if threshold is not None:
                out["score_threshold"] = round(float(threshold), 6)
            return out

        anomaly_rate = float(np.mean(y_pred))
        return {"anomaly_rate": round(anomaly_rate, 4), "total_anomalies": int(np.sum(y_pred)), "passes_gate": True}

    def export_onnx(self, path: str, opset: int = 18) -> None:
        self.isolation_forest.export_onnx(path, opset=opset)
