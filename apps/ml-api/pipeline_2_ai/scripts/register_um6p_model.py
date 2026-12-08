"""
pipeline_2_ai/scripts/register_um6p_model.py

Register the *served* UM6P campus forecast model into the MLflow model registry
so the MLOps story matches production reality (the FastAPI service loads the
LightGBM bundle and resolves `um6p-lightgbm-campus`).

- Logs params, metrics and the model artifact under experiment
  "UM6P-Campus-Energy".
- Registers it as "um6p-lightgbm-campus" and promotes the new version to the
  "Production" stage (archiving the previous one).

The model file / registry name are configurable so the same script can register
a different family if the champion changes:

    UM6P_REGISTER_PKL   (default: artifacts/um6p/um6p_lightgbm_campus.pkl)
    UM6P_REGISTER_NAME  (default: um6p-lightgbm-campus)
    MLFLOW_TRACKING_URI (default: http://localhost:5000)

Champion/Challenger promotion guard — the new version is always logged, but it is
only promoted to Production if it does NOT regress beyond tolerance vs the current
Production champion:

    UM6P_WAPE_TOLERANCE_PP   (default: 0.50)  absolute WAPE % points allowed worse
    UM6P_RMSE_TOLERANCE_PCT  (default: 5.0)   relative RMSE % allowed worse
    UM6P_FORCE_PROMOTE       (default: 0)     set 1 to bypass the guard

Run (MLflow server must be up):
  python pipeline_2_ai/scripts/register_um6p_model.py

Exit codes:
    0  registered and promoted to Production
    4  registered as a new version but promotion BLOCKED (regression)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT = Path(__file__).resolve().parents[2]
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p"
SAMPLE_PARQUET = ARTIFACTS / "um6p_features_sample.parquet"

TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
EXPERIMENT = "UM6P-Campus-Energy"
REGISTERED_NAME = os.getenv("UM6P_REGISTER_NAME", "um6p-lightgbm-campus")

# Champion/Challenger promotion guard tolerances.
WAPE_TOLERANCE_PP = float(os.getenv("UM6P_WAPE_TOLERANCE_PP", "0.50"))
RMSE_TOLERANCE_PCT = float(os.getenv("UM6P_RMSE_TOLERANCE_PCT", "5.0"))
FORCE_PROMOTE = os.getenv("UM6P_FORCE_PROMOTE", "0") == "1"

# The served bundle first; fall back to champion / xgboost if training only
# produced those (keeps the script working across pipeline configurations).
_DEFAULT_PKL = os.getenv("UM6P_REGISTER_PKL", "")
_PKL_CANDIDATES = (
    [Path(_DEFAULT_PKL)]
    if _DEFAULT_PKL
    else [
        ARTIFACTS / "um6p_lightgbm_campus.pkl",
        ARTIFACTS / "um6p_best_campus.pkl",
        ARTIFACTS / "um6p_xgb_campus.pkl",
    ]
)


def _resolve_pkl() -> Path:
    for candidate in _PKL_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "No UM6P forecast bundle found. Train first: "
        "python pipeline_2_ai/training/train_um6p_forecast.py\n"
        f"Looked for: {', '.join(str(p) for p in _PKL_CANDIDATES)}"
    )


def _family(model) -> str:
    name = type(model).__name__.lower()
    if "lgbm" in name or "lightgbm" in name:
        return "LightGBM"
    if "xgb" in name:
        return "XGBoost"
    if "randomforest" in name:
        return "RandomForest"
    if "hist" in name:
        return "HistGBM"
    return type(model).__name__


def _champion_metrics(client, name: str) -> dict | None:
    """Return {WAPE_pct, RMSE} of the current Production version, or None."""
    try:
        prod = [
            mv
            for mv in client.search_model_versions(f"name='{name}'")
            if mv.current_stage == "Production"
        ]
        if not prod:
            return None
        champ = max(prod, key=lambda mv: int(mv.version))
        run = client.get_run(champ.run_id)
        m = run.data.metrics
        return {
            "version": champ.version,
            "WAPE_pct": m.get("WAPE_pct"),
            "RMSE": m.get("RMSE"),
        }
    except Exception as exc:  # pragma: no cover - registry hiccup shouldn't crash
        print(f"[warn] could not read champion metrics: {exc}")
        return None


def _promotion_decision(challenger: dict, champion: dict | None) -> tuple[bool, str]:
    """Decide whether the challenger may be promoted over the champion.

    challenger uses bundle keys (WAPE_%, RMSE); champion uses MLflow keys
    (WAPE_pct, RMSE). Returns (promote, reason).
    """
    if FORCE_PROMOTE:
        return True, "UM6P_FORCE_PROMOTE=1 (guard bypassed)"
    if champion is None:
        return True, "no existing Production champion (first promotion)"

    ch_wape = challenger.get("WAPE_%")
    ch_rmse = challenger.get("RMSE")
    cp_wape = champion.get("WAPE_pct")
    cp_rmse = champion.get("RMSE")

    if ch_wape is None or cp_wape is None:
        return True, "champion/challenger WAPE unavailable — cannot compare, promoting"

    wape_delta = float(ch_wape) - float(cp_wape)  # >0 means worse
    reasons = [f"WAPE {cp_wape:.3f}→{ch_wape:.3f} (Δ{wape_delta:+.3f}pp, tol {WAPE_TOLERANCE_PP}pp)"]
    if wape_delta > WAPE_TOLERANCE_PP:
        return False, "WAPE regression — " + reasons[0]

    if ch_rmse is not None and cp_rmse not in (None, 0):
        rmse_delta_pct = (float(ch_rmse) - float(cp_rmse)) / float(cp_rmse) * 100.0
        reasons.append(
            f"RMSE {cp_rmse:.3f}→{ch_rmse:.3f} (Δ{rmse_delta_pct:+.2f}%, tol {RMSE_TOLERANCE_PCT}%)"
        )
        if rmse_delta_pct > RMSE_TOLERANCE_PCT:
            return False, "RMSE regression — " + " · ".join(reasons)

    return True, "within tolerance — " + " · ".join(reasons)


def main() -> int:
    model_pkl = _resolve_pkl()
    bundle = joblib.load(model_pkl)
    model = bundle["model"] if isinstance(bundle, dict) else bundle
    features = bundle.get("features", []) if isinstance(bundle, dict) else []
    metrics = bundle.get("metrics", {}) if isinstance(bundle, dict) else {}
    date_window = bundle.get("date_window", {}) if isinstance(bundle, dict) else {}
    family = _family(model)
    best_name = (
        bundle.get("best_model_name", family) if isinstance(bundle, dict) else family
    )

    # Small input example so MLflow can infer the signature.
    input_example = None
    if SAMPLE_PARQUET.exists() and features:
        try:
            df = pd.read_parquet(SAMPLE_PARQUET)
            cols = [c for c in features if c in df.columns]
            if cols:
                input_example = df[cols].head(3)
        except Exception as exc:  # pragma: no cover
            print(f"[warn] could not build input example: {exc}")

    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)

    # Read the current Production champion BEFORE logging the challenger.
    client = mlflow.tracking.MlflowClient()
    champion = _champion_metrics(client, REGISTERED_NAME)

    print(f"[info] registering {model_pkl.name} ({family}) -> {REGISTERED_NAME}")

    with mlflow.start_run(run_name=f"{REGISTERED_NAME}-register") as run:
        mlflow.set_tags(
            {
                "dataset": "UM6P Benguerir digital twin",
                "target": (
                    bundle.get("target", "total_load_kw")
                    if isinstance(bundle, dict)
                    else "total_load_kw"
                ),
                "model_family": family,
                "best_test_model": best_name,
                "served_artifact": model_pkl.name,
                "outage_filtered": "true",
            }
        )
        mlflow.log_params(
            {
                "n_features": len(features),
                "operational_start": date_window.get("operational_start"),
                "n_train": date_window.get("n_train"),
                "n_test": date_window.get("n_test"),
            }
        )
        for k, v in metrics.items():
            try:
                mlflow.log_metric(k.replace("%", "pct").replace(" ", "_"), float(v))
            except (TypeError, ValueError):
                pass

        # sklearn flavor pickles the regressor wrapper (LGBMRegressor /
        # XGBRegressor) and serves fine via pyfunc.
        mlflow.sklearn.log_model(
            sk_model=model,
            artifact_path="model",
            input_example=input_example,
            registered_model_name=REGISTERED_NAME,
        )
        run_id = run.info.run_id
        print(f"[ok] logged model in run {run_id}")

    # Identify the freshly-logged (challenger) version.
    versions = client.search_model_versions(f"name='{REGISTERED_NAME}'")
    latest = max(versions, key=lambda mv: int(mv.version))

    # ── Champion / Challenger promotion guard ──────────────────────────────────
    promote, reason = _promotion_decision(metrics, champion)
    if champion:
        print(f"[guard] champion v{champion['version']}: {reason}")
    else:
        print(f"[guard] {reason}")

    if not promote:
        client.set_model_version_tag(
            REGISTERED_NAME, latest.version, "promotion_blocked", "true"
        )
        client.transition_model_version_stage(
            name=REGISTERED_NAME,
            version=latest.version,
            stage="Staging",
            archive_existing_versions=False,
        )
        print(f"[BLOCKED] {REGISTERED_NAME} v{latest.version} kept in Staging (regression).")
        print(f"          Champion stays in Production. Override: UM6P_FORCE_PROMOTE=1")
        print(f"          family={family}  challenger_metrics={metrics}")
        return 4

    client.transition_model_version_stage(
        name=REGISTERED_NAME,
        version=latest.version,
        stage="Production",
        archive_existing_versions=True,
    )
    print(f"[ok] {REGISTERED_NAME} v{latest.version} -> Production")
    print(f"     family={family}  features={len(features)}  metrics={metrics}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
