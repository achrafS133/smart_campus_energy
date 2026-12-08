"""
pipeline_2_ai/training/train_um6p_forecast.py

Train campus-load forecast models on the UM6P digital-twin timeline
(same operational window as the notebook: >= 2024-05-15, load > 1 kW).

Models: Baseline, Ridge, ElasticNet, RandomForest, ExtraTrees,
        HistGBM, LightGBM (if available), XGBoost
+ optional pole-level XGBoost (GU / Science / Engineering)

Run (from apps/ml-api):
  python pipeline_2_ai/training/train_um6p_forecast.py
  python pipeline_2_ai/training/train_um6p_forecast.py --skip-poles
  python pipeline_2_ai/training/train_um6p_forecast.py --from-gold   # Pipeline V2
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb
from loguru import logger
from sklearn.ensemble import (
    ExtraTreesRegressor,
    HistGradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from features.feature_contract import (  # noqa: E402
    CONTRACT_VERSION,
    UM6P_FORECAST_FEATURES,
)
from features.um6p_preprocessing import (  # noqa: E402
    TARGET,
    Um6pFeatureConfig,
    build_um6p_feature_matrix,
    merge_benguerir_weather,
)

try:
    import lightgbm as lgb

    HAS_LGBM = True
except Exception:  # pragma: no cover
    HAS_LGBM = False

DATA_FILE = PROJECT / "data" / "um6p_hourly_timeline.csv"
WEATHER_FILE = PROJECT / "data" / "weather_benguerir.csv"
ARTIFACTS = PROJECT / "pipeline_2_ai" / "artifacts" / "um6p"
GOLD_DIR = ARTIFACTS / "gold"
POLE_TARGETS = ("gu_load_kw", "science_load_kw", "engineering_load_kw")


def _load_from_gold(gold_dir: Path) -> tuple[pd.DataFrame, list[str], dict[str, Any]]:
    """Load Pipeline V2 Gold parquet (pre-filtered, contracted features)."""
    parquet_path = gold_dir / "um6p_gold_features.parquet"
    manifest_path = gold_dir / "um6p_gold_manifest.json"
    if not parquet_path.exists():
        raise FileNotFoundError(
            f"Gold parquet missing: {parquet_path}. "
            "Run: python pipeline_2_ai/scripts/build_um6p_gold.py"
        )
    feat_df = pd.read_parquet(parquet_path)
    manifest: dict[str, Any] = {}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    features = [c for c in UM6P_FORECAST_FEATURES if c in feat_df.columns]
    if not features:
        features = [
            c for c in (manifest.get("features") or []) if c in feat_df.columns and c != TARGET
        ]
    missing = [c for c in UM6P_FORECAST_FEATURES if c not in feat_df.columns]
    if missing:
        raise KeyError(f"Gold missing contracted features: {missing}")
    if TARGET not in feat_df.columns:
        raise KeyError(f"Gold missing target {TARGET}")

    report = dict(manifest.get("preprocess_report") or {})
    report.setdefault("n_rows_after_filter", int(len(feat_df)))
    report.setdefault("dropped_outage_rows", int(report.get("dropped_outage_rows") or 0))
    report["features"] = features
    report["n_features"] = len(features)
    report["gold_contract_version"] = manifest.get("version", CONTRACT_VERSION)
    report["source"] = "gold"
    logger.info(
        "Training from Gold | rows={} | contract={} | {}",
        len(feat_df),
        report["gold_contract_version"],
        gold_dir,
    )
    return feat_df, features, report


def eval_reg(y_true, y_pred) -> dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.maximum(np.asarray(y_pred, dtype=float), 0.0)
    mae = float(mean_absolute_error(y_true, y_pred))
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    r2 = float(r2_score(y_true, y_pred))
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100) if denom else float("nan")
    return {
        "WAPE_%": round(wape, 3),
        "RMSE": round(rmse, 3),
        "MAE": round(mae, 3),
        "R2": round(r2, 4),
    }


def fit_verdict(met_tr: dict, met_te: dict) -> str:
    gap_wape = met_te["WAPE_%"] - met_tr["WAPE_%"]
    gap_r2 = met_tr["R2"] - met_te["R2"]
    if met_tr["WAPE_%"] > 8 and met_te["WAPE_%"] > 8:
        return "UNDERFIT"
    if gap_wape > 2.0 or gap_r2 > 0.08:
        return "OVERFIT risque"
    if gap_wape < 1.5 and met_te["WAPE_%"] < 5:
        return "BON FIT"
    return "ACCEPTABLE"


def _model_zoo() -> dict[str, Any]:
    zoo: dict[str, Any] = {
        "Baseline (lag_1h)": None,
        "Ridge": Pipeline([("scaler", StandardScaler()), ("model", Ridge(alpha=1.0))]),
        "ElasticNet": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("model", ElasticNet(alpha=0.05, l1_ratio=0.3, max_iter=5000, random_state=42)),
            ]
        ),
        "RandomForest": RandomForestRegressor(
            n_estimators=250, max_depth=14, min_samples_leaf=2, n_jobs=-1, random_state=42
        ),
        "ExtraTrees": ExtraTreesRegressor(
            n_estimators=250, max_depth=14, min_samples_leaf=2, n_jobs=-1, random_state=42
        ),
        "HistGBM": HistGradientBoostingRegressor(
            max_depth=6, learning_rate=0.06, max_iter=350, random_state=42
        ),
        "XGBoost": xgb.XGBRegressor(
            n_estimators=400,
            max_depth=6,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            min_child_weight=3,
            reg_lambda=1.0,
            random_state=42,
            n_jobs=-1,
        ),
    }
    if HAS_LGBM:
        zoo["LightGBM"] = lgb.LGBMRegressor(
            n_estimators=400,
            learning_rate=0.05,
            max_depth=6,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            n_jobs=-1,
            verbosity=-1,
        )
    return zoo


def train_um6p_forecast(
    df: pd.DataFrame | None = None,
    *,
    cfg: Um6pFeatureConfig | None = None,
    artifacts_dir: Path = ARTIFACTS,
    train_poles: bool = True,
    from_gold: bool = False,
    gold_dir: Path | None = None,
) -> dict[str, Any]:
    """
    End-to-end campus forecast training on filtered UM6P timeline.

    When ``from_gold=True`` (Pipeline V2), reads the local Gold parquet instead
    of re-engineering features from the raw CSV.

    Returns a summary dict with ranking, fit table, paths, and date window.
    """
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    cfg = cfg or Um6pFeatureConfig(
        apply_operational_start_cut=True,
        operational_start="2024-05-15",
        drop_below_min_load=True,
        min_load_kw=1.0,
        drop_outage_rows=True,
        drop_all_zero_rows=True,
        use_pole_shares=False,
        keep_zero_indicator=False,
    )

    if from_gold:
        feat_df, features, report = _load_from_gold(gold_dir or GOLD_DIR)
        # Pole columns are not in the Gold contract — skip unless present.
        if train_poles and not all(c in feat_df.columns for c in POLE_TARGETS):
            logger.warning("Gold has no pole columns — skipping pole models")
            train_poles = False
    else:
        if df is None:
            if not DATA_FILE.exists():
                raise FileNotFoundError(DATA_FILE)
            df = pd.read_csv(DATA_FILE)
        df = merge_benguerir_weather(df, WEATHER_FILE if WEATHER_FILE.exists() else None)
        feat_df, features, report = build_um6p_feature_matrix(df, cfg, for_anomaly=False)

    split = int(0.8 * len(feat_df))
    train, test = feat_df.iloc[:split], feat_df.iloc[split:]
    X_tr, y_tr = train[features], train[TARGET]
    X_te, y_te = test[features], test[TARGET]

    logger.info(
        "UM6P forecast matrix: {} rows | dropped_outage_rows={} | features={}",
        report["n_rows_after_filter"],
        report["dropped_outage_rows"],
        len(features),
    )
    logger.info("Window: {} -> {}", feat_df["event_ts"].min(), feat_df["event_ts"].max())
    logger.info("Split train={} test={}", len(train), len(test))

    fitted: dict[str, dict[str, Any]] = {}
    for name, model in _model_zoo().items():
        if name.startswith("Baseline"):
            pred_te = X_te["load_lag_1h"].to_numpy()
            pred_tr = X_tr["load_lag_1h"].to_numpy()
            fitted[name] = {"model": None, "pred_te": pred_te, "pred_tr": pred_tr}
        else:
            if isinstance(model, xgb.XGBRegressor):
                model.fit(X_tr, y_tr, eval_set=[(X_te, y_te)], verbose=False)
            else:
                model.fit(X_tr, y_tr)
            fitted[name] = {
                "model": model,
                "pred_te": model.predict(X_te),
                "pred_tr": model.predict(X_tr),
            }
        fitted[name]["met_te"] = eval_reg(y_te, fitted[name]["pred_te"])
        fitted[name]["met_tr"] = eval_reg(y_tr, fitted[name]["pred_tr"])
        logger.info(
            "{:<18} WAPE_te={:>6} R2={:>6} gap={:>6}",
            name,
            fitted[name]["met_te"]["WAPE_%"],
            fitted[name]["met_te"]["R2"],
            round(fitted[name]["met_te"]["WAPE_%"] - fitted[name]["met_tr"]["WAPE_%"], 3),
        )

    results_fc = (
        pd.DataFrame([{"model": n, **p["met_te"]} for n, p in fitted.items()])
        .set_index("model")
        .sort_values("WAPE_%")
    )
    fit_rows = []
    for name, pack in fitted.items():
        fit_rows.append(
            {
                "model": name,
                "WAPE_train": pack["met_tr"]["WAPE_%"],
                "WAPE_test": pack["met_te"]["WAPE_%"],
                "gap_WAPE": round(pack["met_te"]["WAPE_%"] - pack["met_tr"]["WAPE_%"], 3),
                "R2_test": pack["met_te"]["R2"],
                "verdict": fit_verdict(pack["met_tr"], pack["met_te"]),
            }
        )
    fit_table = pd.DataFrame(fit_rows).set_index("model").sort_values("WAPE_test")

    best_name = str(results_fc["WAPE_%"].idxmin())
    # Prefer XGBoost artifact name for serving compatibility; also save best
    xgb_model = fitted.get("XGBoost", {}).get("model")
    best_model = fitted[best_name]["model"]

    date_window = {
        "operational_start": cfg.operational_start,
        "train_min": str(train["event_ts"].min()),
        "train_max": str(train["event_ts"].max()),
        "test_min": str(test["event_ts"].min()),
        "test_max": str(test["event_ts"].max()),
        "n_train": int(len(train)),
        "n_test": int(len(test)),
    }

    bundle_xgb = {
        "model": xgb_model,
        "features": features,
        "metrics": fitted["XGBoost"]["met_te"] if "XGBoost" in fitted else {},
        "target": TARGET,
        "compare": results_fc.to_dict(orient="index"),
        "fit_table": fit_table.to_dict(orient="index"),
        "preprocess_report": report,
        "date_window": date_window,
        "best_model_name": best_name,
    }
    path_xgb = artifacts_dir / "um6p_xgb_campus.pkl"
    joblib.dump(bundle_xgb, path_xgb)

    if best_name != "XGBoost" and best_model is not None:
        joblib.dump(
            {
                "model": best_model,
                "features": features,
                "metrics": fitted[best_name]["met_te"],
                "target": TARGET,
                "model_name": best_name,
                "date_window": date_window,
            },
            artifacts_dir / "um6p_best_campus.pkl",
        )

    for name in ("LightGBM", "RandomForest", "HistGBM", "ExtraTrees"):
        if name in fitted and fitted[name]["model"] is not None:
            joblib.dump(
                {
                    "model": fitted[name]["model"],
                    "features": features,
                    "metrics": fitted[name]["met_te"],
                    "target": TARGET,
                },
                artifacts_dir / f"um6p_{name.lower()}_campus.pkl",
            )

    results_fc.to_csv(artifacts_dir / "um6p_model_comparison.csv")
    fit_table.to_csv(artifacts_dir / "um6p_train_test_fit.csv")
    feat_df.head(5000).to_parquet(artifacts_dir / "um6p_features_sample.parquet", index=False)

    pole_table = None
    if train_poles:
        pole_models = {}
        pole_rows = []
        for tgt in POLE_TARGETS:
            if tgt not in feat_df.columns:
                continue
            m = xgb.XGBRegressor(
                n_estimators=250,
                max_depth=5,
                learning_rate=0.06,
                subsample=0.85,
                colsample_bytree=0.85,
                random_state=42,
                n_jobs=-1,
            )
            m.fit(X_tr, train[tgt], verbose=False)
            pred = m.predict(X_te)
            met = eval_reg(test[tgt], pred)
            pole_models[tgt] = m
            pole_rows.append(
                {"target": tgt, **met, "mean_kw_test": round(float(test[tgt].mean()), 1)}
            )
            logger.info("Pole {:<22} WAPE={}", tgt, met["WAPE_%"])
        if pole_rows:
            pole_table = pd.DataFrame(pole_rows).set_index("target")
            pole_table.to_csv(artifacts_dir / "um6p_pole_forecast.csv")
            joblib.dump(
                {
                    "models": pole_models,
                    "features": features,
                    "metrics": pole_table.to_dict(orient="index"),
                },
                artifacts_dir / "um6p_xgb_poles.pkl",
            )

    meta = {
        "best_model": best_name,
        "best_wape": float(results_fc.loc[best_name, "WAPE_%"]),
        "features": features,
        "dropped_outage_rows": report["dropped_outage_rows"],
        "date_window": date_window,
        "feature_contract_version": report.get("gold_contract_version", CONTRACT_VERSION),
        "trained_from": "gold" if from_gold or report.get("source") == "gold" else "csv",
        "artifacts": {
            "xgb": str(path_xgb),
            "comparison": str(artifacts_dir / "um6p_model_comparison.csv"),
            "fit": str(artifacts_dir / "um6p_train_test_fit.csv"),
        },
    }
    (artifacts_dir / "um6p_forecast_meta.json").write_text(
        json.dumps(meta, indent=2, default=str), encoding="utf-8"
    )
    logger.success("Best TEST model: {} (WAPE {}%)", best_name, meta["best_wape"])
    return {
        "results": results_fc,
        "fit_table": fit_table,
        "pole_table": pole_table,
        "meta": meta,
        "features": features,
        "report": report,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Train UM6P campus forecast models")
    parser.add_argument("--skip-poles", action="store_true", help="Skip pole-level models")
    parser.add_argument(
        "--from-gold",
        action="store_true",
        help="Train from Pipeline V2 Gold parquet (build_um6p_gold.py)",
    )
    parser.add_argument(
        "--gold-dir",
        type=Path,
        default=GOLD_DIR,
        help="Directory containing um6p_gold_features.parquet",
    )
    args = parser.parse_args()
    Path(PROJECT / "logs").mkdir(exist_ok=True)
    summary = train_um6p_forecast(
        train_poles=not args.skip_poles,
        from_gold=args.from_gold,
        gold_dir=args.gold_dir,
    )
    print("\n=== Ranking (TEST) ===")
    print(summary["results"].to_string())
    print("\n=== Fit control ===")
    print(summary["fit_table"].to_string())
    if summary["pole_table"] is not None:
        print("\n=== Poles ===")
        print(summary["pole_table"].to_string())
    print("\nMeta:", json.dumps(summary["meta"], indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
