"""
workflow.py — Master workflow runner for Smart-Eng pipeline.

Usage:
    python workflow.py --step all
    python workflow.py --step ingest
    python workflow.py --step stream-produce
    python workflow.py --step medallion
    python workflow.py --step features
    python workflow.py --step train
    python workflow.py --step serve
    python workflow.py --step um6p        # UM6P campus data (forecast + IF)
    python workflow.py --step um6p-test   # end-to-end UM6P smoke test
    python workflow.py --step register-um6p  # register served LightGBM in MLflow
    python workflow.py --step drift-baseline # (re)build PSI drift baseline
    python workflow.py --step drift-retrain  # drift-triggered retrain loop
    python workflow.py --step dev-check   # lint + unit tests (pre-MR)
    python workflow.py --step stack-up    # docker compose up (UM6P API)
    python workflow.py --step gold-um6p   # Pipeline V2: build local Gold parquet
    python workflow.py --step pipeline-v2 # Pipeline V2: Gold → train → gates
    python workflow.py --step pipeline-v2-check  # V2 contract/gates/unit tests
"""

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from loguru import logger

# ── Configure logger ──────────────────────────────────────────────────────────
logger.remove()
logger.add(sys.stderr, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}")
logger.add("logs/workflow_{time:YYYY-MM-DD}.log", rotation="1 day", retention="7 days")

ROOT = Path(__file__).parent


def run(cmd: list[str], cwd: Path = ROOT) -> int:
    """Run a subprocess and stream output live."""
    logger.info("▶  {}", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=cwd)
    if proc.returncode != 0:
        logger.error("✗ Command failed with code {}", proc.returncode)
    return proc.returncode


def step_ingest():
    """Launch Kafka producers (consumption + weather)."""
    logger.info("═══ STEP: Kafka Ingestion ═══")
    p1 = subprocess.Popen(
        [sys.executable, "pipeline_1_data/producers/consumption_producer.py"],
        cwd=ROOT,
    )
    p2 = subprocess.Popen(
        [sys.executable, "pipeline_1_data/producers/weather_producer.py"],
        cwd=ROOT,
    )
    logger.info("Producers started (PID {} and {}). Ctrl+C to stop.", p1.pid, p2.pid)
    try:
        p1.wait()
        p2.wait()
    except KeyboardInterrupt:
        p1.terminate()
        p2.terminate()


def step_bronze():
    """Submit Spark Bronze ingestion job."""
    logger.info("═══ STEP: Bronze Layer ═══")
    run(
        [
            "spark-submit",
            "--packages",
            "io.delta:delta-spark_2.12:3.1.0,org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1",
            "pipeline_1_data/spark_jobs/bronze_ingest.py",
        ]
    )


def step_silver():
    """Submit Spark Silver transformation job."""
    logger.info("═══ STEP: Silver Layer ═══")
    run(
        [
            "spark-submit",
            "--packages",
            "io.delta:delta-spark_2.12:3.1.0,org.apache.spark:spark-sql-kafka-0-10_2.12:3.5.1",
            "pipeline_1_data/spark_jobs/silver_transform.py",
        ]
    )


def step_gold():
    """Submit Spark Gold aggregation job."""
    logger.info("═══ STEP: Gold Layer ═══")
    run(
        [
            "spark-submit",
            "--packages",
            "io.delta:delta-spark_2.12:3.1.0",
            "pipeline_1_data/spark_jobs/gold_aggregate.py",
        ]
    )


def step_features():
    """Run offline feature engineering on Gold data."""
    logger.info("═══ STEP: Feature Engineering ═══")
    run([sys.executable, "pipeline_2_ai/features/feature_engineering.py"])


def step_train():
    """Train XGBoost and LSTM models with MLflow tracking."""
    logger.info("═══ STEP: Model Training ═══")
    logger.info("Training XGBoost baseline...")
    run([sys.executable, "pipeline_2_ai/training/train_xgboost.py"])
    logger.info("Training LSTM advanced model...")
    run([sys.executable, "pipeline_2_ai/training/train_lstm.py"])


def step_serve():
    """Start FastAPI prediction service."""
    logger.info("═══ STEP: API Serving ═══")
    run(
        [
            "uvicorn",
            "pipeline_2_ai.serving.main:app",
            "--host",
            "0.0.0.0",
            "--port",
            "8000",
            "--reload",
        ]
    )


def step_stream_produce():
    """Launch file-based streaming data producer (replaces Kafka for local dev)."""
    logger.info("═══ STEP: File-based Stream Producer ═══")
    p1 = subprocess.Popen(
        [
            sys.executable,
            "pipeline_1_data/producers/stream_file_producer.py",
            "--source",
            "meter",
            "--no-wait",
        ],
        cwd=ROOT,
    )
    p2 = subprocess.Popen(
        [
            sys.executable,
            "pipeline_1_data/producers/stream_file_producer.py",
            "--source",
            "weather",
            "--no-wait",
        ],
        cwd=ROOT,
    )
    p3 = subprocess.Popen(
        [sys.executable, "pipeline_1_data/producers/stream_file_producer.py", "--source", "leak"],
        cwd=ROOT,
    )
    logger.info("Stream producers started (PIDs {}, {}, {}).", p1.pid, p2.pid, p3.pid)
    try:
        p1.wait()
        p2.wait()
        p3.wait()
    except KeyboardInterrupt:
        p1.terminate()
        p2.terminate()
        p3.terminate()


def step_medallion():
    """Submit the unified Medallion Architecture pipeline (Bronze→Silver→Gold)."""
    logger.info("═══ STEP: Medallion Pipeline (Bronze→Silver→Gold) ═══")
    run(
        [
            "spark-submit",
            "--packages",
            "io.delta:delta-spark_2.12:3.1.0",
            "smart_campus_medallion_pipeline.py",
        ]
    )


def step_um6p():
    """UM6P campus digital-twin pipeline: multi-model forecast + Isolation Forest.

    Also rebuilds the drift baseline so the PSI monitor always matches the
    features/date-window of the freshly trained model.
    """
    logger.info("═══ STEP: UM6P Campus Pipeline ═══")
    logger.info("Training forecast models (same dates as notebook)...")
    rc = run([sys.executable, "pipeline_2_ai/training/train_um6p_forecast.py"])
    if rc != 0:
        return rc
    logger.info("Training Isolation Forest anomalies...")
    rc = run([sys.executable, "pipeline_2_ai/training/train_um6p_anomaly.py"])
    if rc != 0:
        return rc
    logger.info("Rebuilding drift baseline (PSI) from the new training window...")
    return run([sys.executable, "pipeline_2_ai/scripts/build_drift_baseline.py"])


def step_drift_baseline():
    """(Re)build the PSI drift baseline from the current training window."""
    logger.info("═══ STEP: Build drift baseline (PSI) ═══")
    return run([sys.executable, "pipeline_2_ai/scripts/build_drift_baseline.py"])


def step_drift_retrain():
    """Closed loop: check /drift; if significant, retrain → baseline → register."""
    logger.info("═══ STEP: Drift-triggered retrain loop ═══")
    return run([sys.executable, "pipeline_2_ai/scripts/drift_retrain_loop.py"])


def step_um6p_test():
    """End-to-end UM6P smoke test (re-trains + artefact predict + gates)."""
    logger.info("═══ STEP: UM6P Pipeline Test ═══")
    return run([sys.executable, "pipeline_2_ai/scripts/test_um6p_pipeline.py"])


def step_register_um6p():
    """Register the served UM6P LightGBM forecast model in MLflow (Production)."""
    logger.info("═══ STEP: Register UM6P model (MLflow) ═══")
    return run([sys.executable, "pipeline_2_ai/scripts/register_um6p_model.py"])


def step_register_um6p_xgb():
    """Register UM6P XGBoost challenger in MLflow (Staging)."""
    logger.info("═══ STEP: Register UM6P XGBoost (MLflow Staging) ═══")
    os.environ["UM6P_REGISTER_PKL"] = str(
        ROOT / "pipeline_2_ai" / "artifacts" / "um6p" / "um6p_xgb_campus.pkl"
    )
    os.environ["UM6P_REGISTER_NAME"] = "um6p-xgboost-campus"
    os.environ["UM6P_KEEP_STAGING"] = "1"
    return run([sys.executable, "pipeline_2_ai/scripts/register_um6p_model.py"])


def step_register_um6p_anomaly():
    """Register UM6P Isolation Forest in MLflow (Production)."""
    logger.info("═══ STEP: Register UM6P Isolation Forest (MLflow) ═══")
    return run([sys.executable, "pipeline_2_ai/scripts/register_um6p_anomaly.py"])


def step_lint():
    """Run ruff + black --check (same as CI validate job)."""
    logger.info("═══ STEP: Lint (ruff + black) ═══")
    rc1 = run([sys.executable, "-m", "ruff", "check", "."])
    rc2 = run([sys.executable, "-m", "black", "--check", "."])
    return rc1 or rc2


def step_test():
    """Run FastAPI unit tests (ASHRAE + UM6P schemas)."""
    logger.info("═══ STEP: Unit tests (API) ═══")
    env = os.environ.copy()
    env.setdefault("MODEL_URI", "/tmp/nonexistent-model")
    logger.info("▶  pytest pipeline_2_ai/serving/tests")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "pipeline_2_ai/serving/tests", "-v"],
        cwd=ROOT,
        env=env,
    )
    if proc.returncode != 0:
        logger.error("✗ Tests failed with code {}", proc.returncode)
    return proc.returncode


def step_dev_check():
    """Pre-MR quality gate: lint then unit tests."""
    logger.info("═══ STEP: Dev check (lint + test) ═══")
    rc = step_lint()
    if rc != 0:
        logger.warning("Lint failed — fix with: ruff check --fix . && black .")
        return rc
    return step_test()


def step_stack_up():
    """Start local Docker stack (Kafka, MLflow, API UM6P, Grafana, Prometheus)."""
    logger.info("═══ STEP: Local stack (docker compose) ═══")
    rc = run(["docker", "compose", "up", "-d"])
    if rc != 0:
        return rc
    logger.info("Services:")
    logger.info("  API Swagger : http://localhost:8000/docs")
    logger.info("  MLflow      : http://localhost:5000")
    logger.info("  Kafka UI    : http://localhost:8080")
    logger.info("  Grafana     : http://localhost:3000  (admin / smarteng123)")
    logger.info("  Prometheus  : http://localhost:9090")
    return 0


def step_gold_um6p():
    """Pipeline V2: build local Gold feature parquet from UM6P CSV."""
    logger.info("═══ STEP: UM6P Gold (Pipeline V2) ═══")
    return run([sys.executable, "pipeline_2_ai/scripts/build_um6p_gold.py"])


def step_pipeline_v2():
    """Pipeline V2 loop: Gold → train-from-Gold → anomaly → baseline → gates."""
    logger.info("═══ STEP: Pipeline V2 ═══")
    return run([sys.executable, "pipeline_2_ai/pipeline_v2/run_pipeline_v2.py"])


def step_pipeline_v2_check():
    """Focused quality gate for Pipeline V2 modules (contract + API + gold smoke)."""
    logger.info("═══ STEP: Pipeline V2 check ═══")
    env = os.environ.copy()
    env.setdefault("MODEL_URI", "/tmp/nonexistent-model")
    env.setdefault("MODEL_KIND", "um6p")
    env.setdefault("TELEMETRY_LOOP_ENABLED", "0")
    env.setdefault("UM6P_MODEL_PATH", "/tmp/nonexistent-um6p-model.pkl")
    env.setdefault("UM6P_DRIFT_BASELINE_PATH", "/tmp/nonexistent-drift.json")

    paths = [
        "pipeline_2_ai/features/feature_contract.py",
        "pipeline_2_ai/pipeline_v2",
        "pipeline_2_ai/scripts/build_um6p_gold.py",
        "pipeline_2_ai/serving/online_features.py",
        "pipeline_2_ai/serving/main.py",
        "workflow.py",
    ]
    rc1 = run([sys.executable, "-m", "ruff", "check", *paths])
    rc2 = run([sys.executable, "-m", "black", "--check", *paths])
    logger.info("▶  pytest pipeline_v2 + online features")
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "pipeline_2_ai/pipeline_v2/tests",
            "pipeline_2_ai/serving/tests/test_pipeline_v2.py",
            "-v",
        ],
        cwd=ROOT,
        env=env,
    )
    if proc.returncode != 0:
        logger.error("✗ Pipeline V2 tests failed with code {}", proc.returncode)
    return rc1 or rc2 or proc.returncode


STEPS = {
    "ingest": step_ingest,
    "bronze": step_bronze,
    "silver": step_silver,
    "gold": step_gold,
    "features": step_features,
    "train": step_train,
    "serve": step_serve,
    "stream-produce": step_stream_produce,
    "medallion": step_medallion,
    "um6p": step_um6p,
    "um6p-test": step_um6p_test,
    "register-um6p": step_register_um6p,
    "register-um6p-xgb": step_register_um6p_xgb,
    "register-um6p-anomaly": step_register_um6p_anomaly,
    "drift-baseline": step_drift_baseline,
    "drift-retrain": step_drift_retrain,
    "lint": step_lint,
    "test": step_test,
    "dev-check": step_dev_check,
    "stack-up": step_stack_up,
    "gold-um6p": step_gold_um6p,
    "pipeline-v2": step_pipeline_v2,
    "pipeline-v2-check": step_pipeline_v2_check,
}


def main():
    parser = argparse.ArgumentParser(description="Smart-Eng Pipeline Orchestrator")
    parser.add_argument(
        "--step",
        choices=list(STEPS.keys()) + ["all"],
        required=True,
        help="Pipeline step to run",
    )
    args = parser.parse_args()

    if args.step == "all":
        skip = {
            "serve",
            "medallion",
            "stack-up",
            "dev-check",
            "register-um6p",
            "register-um6p-xgb",
            "register-um6p-anomaly",
            "drift-baseline",
            "drift-retrain",
            "gold-um6p",
            "pipeline-v2",
            "pipeline-v2-check",
        }
        for name, fn in STEPS.items():
            if name in skip:
                continue
            logger.info("\n{'─'*50}\nRunning step: {}\n{'─'*50}", name)
            fn()
            time.sleep(2)
        logger.success(
            "✓ Batch pipeline completed. Next: --step stack-up (demo) or --step dev-check (pre-MR)."
        )
    else:
        STEPS[args.step]()


if __name__ == "__main__":
    Path("logs").mkdir(exist_ok=True)
    main()
