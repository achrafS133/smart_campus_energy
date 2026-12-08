"""Export CAMPUS Ω data snapshots for Power BI Desktop import.

Reads live endpoints (ML API, MLflow) and local artifacts. No secrets exported.
"""
from __future__ import annotations

import csv
import json
import sys
import urllib.error
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "powerbi_exports"
ML_API = "http://localhost:8000"
MLFLOW = "http://localhost:5000"
GOLD_PARQUET = (
    ROOT
    / "apps"
    / "ml-api"
    / "pipeline_2_ai"
    / "artifacts"
    / "um6p"
    / "gold"
    / "um6p_gold_features.parquet"
)
MODEL_COMPARISON = (
    ROOT
    / "apps"
    / "ml-api"
    / "pipeline_2_ai"
    / "artifacts"
    / "um6p"
    / "um6p_model_comparison.csv"
)
GOLD_SAMPLE_ROWS = 500


def _get_json(url: str, *, method: str = "GET", body: dict | None = None, timeout: int = 15) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"} if data else {},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def _write_json(path: Path, payload: object) -> None:
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _sanitize_model_info(info: dict) -> dict:
    clean = dict(info)
    if "source" in clean and isinstance(clean["source"], str):
        clean["source"] = Path(clean["source"]).name
    return clean


def export_drift() -> tuple[bool, str]:
    try:
        drift = _get_json(f"{ML_API}/drift")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return False, f"drift endpoint unavailable: {exc}"

    _write_json(OUT / "drift_status.json", drift)

    rows: list[dict] = [
        {
            "exported_at": datetime.now(UTC).isoformat(),
            "overall_status": drift.get("overall_status"),
            "max_psi": drift.get("max_psi"),
            "window": drift.get("window"),
            "min_samples": drift.get("min_samples"),
            "enabled": drift.get("enabled"),
        }
    ]
    for feature, detail in (drift.get("features") or {}).items():
        rows.append(
            {
                "exported_at": rows[0]["exported_at"],
                "feature": feature,
                "psi": detail.get("psi"),
                "status": detail.get("status"),
                "n_samples": detail.get("n_samples"),
            }
        )

    with (OUT / "drift_features.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["exported_at", "feature", "psi", "status", "n_samples", "overall_status", "max_psi", "window", "min_samples", "enabled"],
        )
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    return True, "drift_status.json + drift_features.csv"


def export_model_metrics() -> tuple[bool, str]:
    try:
        health = _get_json(f"{ML_API}/health")
        model_info = _get_json(f"{ML_API}/model-info")
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return False, f"model metrics unavailable: {exc}"

    model_info = _sanitize_model_info(model_info)
    metrics = model_info.get("metrics") or {}
    exported_at = datetime.now(UTC).isoformat()

    summary = {
        "exported_at": exported_at,
        "model_name": model_info.get("name"),
        "model_stage": model_info.get("stage"),
        "model_version": model_info.get("version"),
        "model_kind": model_info.get("model_kind"),
        "n_features": model_info.get("n_features"),
        "wape_pct": metrics.get("WAPE_%", model_info.get("wape")),
        "rmse": metrics.get("RMSE"),
        "mae": metrics.get("MAE"),
        "r2": metrics.get("R2"),
        "api_status": health.get("status"),
        "model_loaded": health.get("model_loaded"),
        "anomaly_loaded": health.get("anomaly_loaded"),
        "telemetry_loop": health.get("telemetry_loop"),
    }
    _write_json(OUT / "model_metrics_summary.json", summary)

    with (OUT / "model_metrics_summary.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(summary.keys()))
        writer.writeheader()
        writer.writerow(summary)

    return True, "model_metrics_summary.json + model_metrics_summary.csv"


def export_mlflow() -> tuple[bool, str]:
    try:
        experiments_payload = _get_json(
            f"{MLFLOW}/api/2.0/mlflow/experiments/search",
            method="POST",
            body={"max_results": 50},
        )
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
        return False, f"MLflow unavailable: {exc}"

    experiments = experiments_payload.get("experiments") or []
    exp_rows = [
        {
            "experiment_id": e.get("experiment_id"),
            "name": e.get("name"),
            "lifecycle_stage": e.get("lifecycle_stage"),
            "artifact_location": Path(str(e.get("artifact_location", ""))).name or e.get("artifact_location"),
        }
        for e in experiments
    ]

    with (OUT / "mlflow_experiments.csv").open("w", newline="", encoding="utf-8") as fh:
        if exp_rows:
            writer = csv.DictWriter(fh, fieldnames=list(exp_rows[0].keys()))
            writer.writeheader()
            writer.writerows(exp_rows)
        else:
            fh.write("experiment_id,name,lifecycle_stage,artifact_location\n")

    run_rows: list[dict] = []
    metric_rows: list[dict] = []
    exported_at = datetime.now(UTC).isoformat()

    for exp in experiments:
        exp_id = exp.get("experiment_id")
        if not exp_id:
            continue
        try:
            runs_payload = _get_json(
                f"{MLFLOW}/api/2.0/mlflow/runs/search",
                method="POST",
                body={
                    "experiment_ids": [str(exp_id)],
                    "max_results": 100,
                    "order_by": ["start_time DESC"],
                },
            )
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            continue

        for run in runs_payload.get("runs") or []:
            info = run.get("info") or {}
            data = run.get("data") or {}
            run_id = info.get("run_id", "")
            run_rows.append(
                {
                    "exported_at": exported_at,
                    "experiment_id": exp_id,
                    "experiment_name": exp.get("name"),
                    "run_id": run_id,
                    "run_name": info.get("run_name"),
                    "status": info.get("status"),
                    "start_time_ms": info.get("start_time"),
                    "end_time_ms": info.get("end_time"),
                    "artifact_uri": Path(str(info.get("artifact_uri", ""))).name or info.get("artifact_uri"),
                }
            )
            for metric in data.get("metrics") or []:
                metric_rows.append(
                    {
                        "exported_at": exported_at,
                        "experiment_id": exp_id,
                        "experiment_name": exp.get("name"),
                        "run_id": run_id,
                        "run_name": info.get("run_name"),
                        "metric_key": metric.get("key"),
                        "metric_value": metric.get("value"),
                        "metric_step": metric.get("step"),
                        "metric_timestamp_ms": metric.get("timestamp"),
                    }
                )

    with (OUT / "mlflow_runs.csv").open("w", newline="", encoding="utf-8") as fh:
        fieldnames = [
            "exported_at",
            "experiment_id",
            "experiment_name",
            "run_id",
            "run_name",
            "status",
            "start_time_ms",
            "end_time_ms",
            "artifact_uri",
        ]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(run_rows)

    with (OUT / "mlflow_run_metrics.csv").open("w", newline="", encoding="utf-8") as fh:
        fieldnames = [
            "exported_at",
            "experiment_id",
            "experiment_name",
            "run_id",
            "run_name",
            "metric_key",
            "metric_value",
            "metric_step",
            "metric_timestamp_ms",
        ]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(metric_rows)

    return True, f"mlflow_experiments.csv, mlflow_runs.csv ({len(run_rows)} runs), mlflow_run_metrics.csv ({len(metric_rows)} metrics)"


def export_gold_sample() -> tuple[bool, str]:
    if not GOLD_PARQUET.exists():
        return False, f"gold parquet missing: {GOLD_PARQUET.name}"

    try:
        import pandas as pd
    except ImportError:
        return False, "pandas not installed"

    df = pd.read_parquet(GOLD_PARQUET)
    sample = df.tail(GOLD_SAMPLE_ROWS).copy()
    if "event_ts" in sample.columns:
        sample["event_ts"] = sample["event_ts"].astype(str)

    out_csv = OUT / "um6p_gold_sample.csv"
    sample.to_csv(out_csv, index=False)
    manifest = {
        "exported_at": datetime.now(UTC).isoformat(),
        "source_file": GOLD_PARQUET.name,
        "total_rows_in_gold": int(len(df)),
        "exported_rows": int(len(sample)),
        "columns": list(sample.columns),
    }
    _write_json(OUT / "um6p_gold_sample_manifest.json", manifest)
    return True, f"um6p_gold_sample.csv ({len(sample)} rows)"


def export_model_comparison() -> tuple[bool, str]:
    if not MODEL_COMPARISON.exists():
        return False, "um6p_model_comparison.csv missing"

    dest = OUT / "um6p_model_comparison.csv"
    dest.write_text(MODEL_COMPARISON.read_text(encoding="utf-8"), encoding="utf-8")
    return True, "um6p_model_comparison.csv"


def export_api_prometheus_metrics() -> tuple[bool, str]:
    try:
        req = urllib.request.Request(f"{ML_API}/metrics")
        with urllib.request.urlopen(req, timeout=10) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError) as exc:
        return False, f"prometheus metrics unavailable: {exc}"

    parsed: list[dict] = []
    exported_at = datetime.now(UTC).isoformat()
    for line in raw.splitlines():
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 2:
            continue
        name_labels, value_str = parts[0], parts[1]
        if "{" in name_labels:
            metric_name, label_blob = name_labels.split("{", 1)
            labels = label_blob.rstrip("}")
        else:
            metric_name, labels = name_labels, ""
        try:
            value = float(value_str)
        except ValueError:
            continue
        if any(
            token in metric_name
            for token in ("feature_drift_psi", "http_request", "predictions_total", "anomaly")
        ):
            parsed.append(
                {
                    "exported_at": exported_at,
                    "metric_name": metric_name,
                    "labels": labels,
                    "value": value,
                }
            )

    out = OUT / "api_prometheus_metrics.csv"
    with out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["exported_at", "metric_name", "labels", "value"])
        writer.writeheader()
        writer.writerows(parsed)

    return True, f"api_prometheus_metrics.csv ({len(parsed)} rows)"


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Export CAMPUS Ω snapshots for Power BI.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUT,
        help=f"Export directory (default: {DEFAULT_OUT.relative_to(ROOT)})",
    )
    args = parser.parse_args()
    global OUT
    OUT = args.output_dir.resolve()
    OUT.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, bool, str]] = []

    for label, fn in [
        ("drift", export_drift),
        ("model_metrics", export_model_metrics),
        ("mlflow", export_mlflow),
        ("gold_sample", export_gold_sample),
        ("model_comparison", export_model_comparison),
        ("prometheus", export_api_prometheus_metrics),
    ]:
        ok, detail = fn()
        results.append((label, ok, detail))
        status = "OK" if ok else "FAIL"
        print(f"[{status}] {label}: {detail}")

    manifest = {
        "exported_at": datetime.now(UTC).isoformat(),
        "exports": [{"name": name, "success": ok, "detail": detail} for name, ok, detail in results],
    }
    _write_json(OUT / "export_manifest.json", manifest)
    return 0 if all(ok for _, ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
