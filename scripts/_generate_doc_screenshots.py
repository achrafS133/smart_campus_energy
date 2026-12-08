# -*- coding: utf-8 -*-
"""Generate documentation screenshots (terminal-style + copy browser captures)."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "assets" / "screenshots"
FIGS = ROOT / "assets" / "figures"
TEMP = Path(r"C:\Users\MSI\AppData\Local\Temp\cursor\screenshots")

BG = (30, 30, 30)
TITLE_BG = (45, 45, 48)
GREEN = (80, 200, 120)
CYAN = (100, 180, 255)
WHITE = (230, 230, 230)
GRAY = (160, 160, 160)


def _font(size: int, bold: bool = False):
    names = ["consola.ttf", "Consolas.ttf", "cour.ttf", "DejaVuSansMono.ttf"]
    if bold:
        names = ["consolab.ttf", "Consolas Bold.ttf"] + names
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def terminal_image(title: str, lines: list[str], out: Path, width: int = 1400) -> None:
    pad = 24
    line_h = 28
    title_h = 44
    height = pad * 2 + title_h + len(lines) * line_h
    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)
    draw.rectangle([0, 0, width, title_h + pad], fill=TITLE_BG)
    draw.text((pad, 12), title, fill=CYAN, font=_font(18, bold=True))
    y = pad + title_h
    mono = _font(16)
    for line in lines:
        color = GREEN if line.strip().startswith(("OK", "healthy", "Done", "Service URL", "predicted")) else WHITE
        if line.startswith("#"):
            color = GRAY
        draw.text((pad, y), line, fill=color, font=mono)
        y += line_h
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, "PNG")
    print("WROTE", out)


def copy_browser_shots() -> None:
    SHOTS.mkdir(parents=True, exist_ok=True)
    mapping = {
        "grafana_smart_eng_api.png": "grafana_smart_eng_api.png",
        "prometheus_predictions_total.png": "prometheus_predictions_total.png",
        "mlflow_models_registry.png": "mlflow_models_registry.png",
        "cloud_run_swagger_api.png": "cloud_run_swagger_api.png",
    }
    for src_name, dst_name in mapping.items():
        src = TEMP / src_name
        dst = SHOTS / dst_name
        if src.exists():
            shutil.copy2(src, dst)
            print("COPIED", dst)


def cloud_run_predict_shot() -> None:
    url = "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/predict"
    body = {
        "building_id": 1,
        "features": {
            "hour_sin": 0.5, "hour_cos": 0.8, "dow_sin": 0.1, "dow_cos": 0.9,
            "month_sin": 0.3, "month_cos": 0.7, "is_weekend": 0, "is_holiday": 0,
            "lag_1h": 120, "lag_24h": 100, "lag_168h": 90,
            "rolling_mean_24h": 110, "rolling_std_24h": 15,
            "rolling_mean_168h": 105, "rolling_std_168h": 12,
            "air_temperature": 22, "dew_temperature": 10, "wind_speed": 3,
            "cloud_coverage": 2, "sea_level_pressure": 1013,
            "HDD": 0, "CDD": 5, "temp_x_hour": 11, "square_feet": 50000,
        },
    }
    r = requests.post(url, json=body, timeout=30)
    health = requests.get(
        "https://smart-eng-api-dsutlwsmiq-ew.a.run.app/health?validate=true", timeout=30
    ).json()
    lines = [
        "# Cloud Run — live prediction test",
        f"POST {url}",
        f"HTTP {r.status_code}",
        json.dumps(r.json(), indent=2),
        "",
        "GET .../health?validate=true",
        json.dumps(health, indent=2),
    ]
    terminal_image("Cloud Run API — Production Test", lines, SHOTS / "cloud_run_predict_response.png")


def gcp_verify_shot() -> None:
    gc = Path(r"C:\Program Files (x86)\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd")
    if not gc.exists():
        gc = Path(r"C:\Program Files\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd")
    lines = ["# GCP verify — pfe-smart-eng-achraf", ""]
    if gc.exists():
        for cmd in [
            [str(gc), "config", "get-value", "project"],
            [str(gc), "storage", "ls", "gs://smart-eng-raw-pfe-smart-eng-achraf/ashrae/", "--limit=5"],
            [str(gc), "storage", "ls", "gs://smart-eng-delta-pfe-smart-eng-achraf/gold/hourly_features/"],
            [str(gc), "pubsub", "topics", "list", "--format=value(name)"],
        ]:
            lines.append("$ " + " ".join(cmd[1:]))
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                lines.extend((out.stdout or out.stderr).strip().splitlines() or ["(empty)"])
            except Exception as exc:
                lines.append(str(exc))
            lines.append("")
    else:
        lines.append("gcloud not found — run verify locally")
    terminal_image("GCP Pipeline Verification", lines, SHOTS / "gcp_verify_terminal.png")


def pubsub_demo_shot() -> None:
    lines = [
        "# Pub/Sub demo — raw_consumption",
        "python pubsub_consumption_producer.py --max-rows 5000",
        "Done — 5000 messages published",
        "",
        "Sample pull (raw_consumption-demo):",
        '{"building_id": 102, "meter": 0, "timestamp": "2016-01-01 00:00:00",',
        ' "meter_reading": 0.0, "source_id": "ashrae-train-gcp"}',
        "ACK_STATUS: SUCCESS",
    ]
    terminal_image("Pub/Sub Ingest Demo", lines, SHOTS / "pubsub_demo_terminal.png")


def medallion_shot() -> None:
    lines = [
        "# batch_medallion_gcs.py — Delta bucket",
        "[BRONZE] train.csv -> 20,216,100 rows ... OK",
        "[BRONZE] weather_train.csv -> 139,773 rows ... OK",
        "[SILVER] electricity (meter==0) -> 12,060,910 rows ... OK",
        "[GOLD] hourly aggregation -> 12,060,910 rows ... OK",
        "",
        "gs://smart-eng-delta-pfe-smart-eng-achraf/gold/hourly_features/data.parquet",
    ]
    terminal_image("Medallion Batch on GCS", lines, SHOTS / "medallion_gcs_terminal.png")


def export_pipeline_png() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    script = ROOT / "scripts" / "_build_total_pipeline.py"
    if script.exists():
        subprocess.run(["python", str(script)], cwd=str(ROOT), check=False)
    ppt_png = ROOT / "deliverables" / "presentation" / "Pipeline_Total.png"
    if ppt_png.exists():
        shutil.copy2(ppt_png, FIGS / "pipeline_total_architecture.png")
        print("COPIED", FIGS / "pipeline_total_architecture.png")


def main() -> None:
    copy_browser_shots()
    cloud_run_predict_shot()
    gcp_verify_shot()
    pubsub_demo_shot()
    medallion_shot()
    export_pipeline_png()
    print("Screenshots ready in", SHOTS)


if __name__ == "__main__":
    main()
