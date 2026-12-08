"""
Cloud workflow orchestrator for Smart-Eng pipeline.

Usage:
  # GCP
  set CLOUD_PROVIDER=gcp
  python cloud/workflow_cloud.py --provider gcp --step all

  # Azure
  set CLOUD_PROVIDER=azure
  python cloud/workflow_cloud.py --provider azure --step all

Steps: terraform | upload | ingest | medallion | train | deploy-api
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

from loguru import logger

CLOUD_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = CLOUD_ROOT.parent / "project"


def run(cmd: list[str], cwd: Path | None = None) -> int:
    logger.info("▶ {}", " ".join(cmd))
    return subprocess.run(cmd, cwd=cwd or PROJECT_ROOT).returncode


def step_terraform(provider: str) -> None:
    tf_dir = CLOUD_ROOT / provider / "terraform"
    if run(["terraform", "init"], cwd=tf_dir) != 0:
        sys.exit(1)
    if run(["terraform", "apply", "-auto-approve"], cwd=tf_dir) != 0:
        sys.exit(1)
    logger.success("Terraform applied — copy env_snippet from: terraform output env_snippet")


def step_upload(provider: str) -> None:
    if provider == "gcp":
        script = CLOUD_ROOT / "scripts" / "upload_to_gcs.py"
        if run([sys.executable, str(script)]) != 0:
            sys.exit(1)
        logger.success("Raw data uploaded via upload_to_gcs.py")
        return
    data = PROJECT_ROOT / "data"
    if provider == "azure":
        account = os.getenv("AZURE_STORAGE_ACCOUNT")
        container = os.getenv("AZURE_CONTAINER", "delta")
        if not account:
            logger.error("Set AZURE_STORAGE_ACCOUNT")
            sys.exit(1)
        run([
            "az", "storage", "blob", "upload-batch",
            "--destination", f"{container}/raw/ashrae",
            "--source", str(data),
            "--account-name", account,
            "--auth-mode", "login",
        ])
    logger.success("Raw data uploaded")


def step_ingest(provider: str) -> None:
    script = {
        "gcp": CLOUD_ROOT / "producers" / "pubsub_consumption_producer.py",
        "azure": CLOUD_ROOT / "producers" / "eventhub_consumption_producer.py",
    }[provider]
    max_rows = os.getenv("PUBSUB_MAX_ROWS", "5000")
    cmd = [sys.executable, str(script)]
    if provider == "gcp" and max_rows:
        cmd.extend(["--max-rows", max_rows])
    if run(cmd) != 0:
        sys.exit(1)


def step_medallion(provider: str) -> None:
    if provider == "gcp":
        script = CLOUD_ROOT / "scripts" / "batch_medallion_gcs.py"
        if run([sys.executable, str(script)]) != 0:
            sys.exit(1)
        return
    spark_job = CLOUD_ROOT / "spark" / "batch_medallion_cloud.py"
    run([
        "spark-submit",
        "--packages", "io.delta:delta-spark_2.12:3.1.0",
        str(spark_job),
    ])


def step_train() -> None:
    prep = CLOUD_ROOT / "scripts" / "prepare_ml_data.py"
    if run([sys.executable, str(prep)]) != 0:
        sys.exit(1)
    if run([sys.executable, "pipeline_2_ai/features/feature_engineering.py"]) != 0:
        sys.exit(1)
    if run([sys.executable, "pipeline_2_ai/training/train_xgboost.py"]) != 0:
        sys.exit(1)
    if run([sys.executable, "pipeline_2_ai/training/train_lstm.py"]) != 0:
        sys.exit(1)


def step_deploy_api(provider: str) -> None:
    serving = PROJECT_ROOT / "pipeline_2_ai" / "serving"
    if provider == "gcp":
        region = os.getenv("GCP_REGION", "europe-west1")
        run([
            "gcloud", "run", "deploy", "smart-eng-api",
            "--source", str(serving),
            f"--region={region}",
            "--allow-unauthenticated",
            "--port", "8000",
        ])
    elif provider == "azure":
        script = CLOUD_ROOT / "azure" / "deploy_api.ps1"
        run(["powershell", "-File", str(script)])


STEPS = {
    "terraform": step_terraform,
    "upload": step_upload,
    "ingest": step_ingest,
    "medallion": step_medallion,
    "train": lambda p: step_train(),
    "deploy-api": step_deploy_api,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Smart-Eng cloud workflow")
    parser.add_argument("--provider", choices=["gcp", "azure"], required=True)
    parser.add_argument(
        "--step",
        choices=list(STEPS.keys()) + ["all"],
        required=True,
    )
    args = parser.parse_args()

    os.environ["CLOUD_PROVIDER"] = args.provider

    if args.step == "all":
        for name in ["upload", "medallion", "train"]:
            logger.info("═══ STEP: {} ═══", name)
            if name == "train":
                step_train()
            else:
                STEPS[name](args.provider)
        logger.success("Cloud pipeline complete. Run --step deploy-api to publish API.")
    else:
        if args.step == "train":
            step_train()
        else:
            STEPS[args.step](args.provider)


if __name__ == "__main__":
    main()
