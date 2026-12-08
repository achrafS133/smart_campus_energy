"""Export Production model from MLflow into the FastAPI serving folder for Cloud Run."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import mlflow
import mlflow.sklearn
from mlflow.tracking import MlflowClient


def export_model(
    tracking_uri: str,
    model_name: str,
    model_stage: str,
    out_dir: Path,
) -> Path:
    mlflow.set_tracking_uri(tracking_uri)
    client = MlflowClient()
    versions = client.get_latest_versions(model_name, stages=[model_stage])
    if not versions:
        raise SystemExit(
            f"No model '{model_name}' in stage '{model_stage}'. "
            "Run train_xgboost.py first with MLflow up."
        )

    mv = versions[0]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    loaded = mlflow.pyfunc.load_model(f"models:/{model_name}/{model_stage}")
    sklearn_model = loaded._model_impl.sklearn_model  # type: ignore[attr-defined]
    mlflow.sklearn.save_model(sklearn_model, str(out_dir))

    if not (out_dir / "model.pkl").exists():
        raise SystemExit(f"Export incomplete: model.pkl missing under {out_dir}")

    print(f"Exported {model_name} v{mv.version} (run {mv.run_id}) -> {out_dir}")
    return out_dir


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tracking-uri", default="http://localhost:5000")
    parser.add_argument("--model-name", default="ashrae-xgboost-elec")
    parser.add_argument("--model-stage", default="Production")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[2]
        / "project"
        / "pipeline_2_ai"
        / "serving"
        / "model",
    )
    args = parser.parse_args()
    export_model(args.tracking_uri, args.model_name, args.model_stage, args.out_dir)


if __name__ == "__main__":
    main()
