"""
Pipeline V2 orchestrator — Gold → train-from-Gold → gates → (optional) register.

Run (from apps/ml-api):
  python pipeline_2_ai/pipeline_v2/run_pipeline_v2.py
  python pipeline_2_ai/pipeline_v2/run_pipeline_v2.py --skip-train
  python pipeline_2_ai/pipeline_v2/run_pipeline_v2.py --check-only
  python pipeline_2_ai/pipeline_v2/run_pipeline_v2.py --register
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from loguru import logger

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "pipeline_2_ai"))

from pipeline_v2.gates import run_all_gates  # noqa: E402


def _run(cmd: list[str]) -> int:
    logger.info("▶  {}", " ".join(cmd))
    proc = subprocess.run(cmd, cwd=PROJECT)
    if proc.returncode != 0:
        logger.error("✗ failed ({})", proc.returncode)
    return proc.returncode


def run_pipeline_v2(
    *,
    skip_train: bool = False,
    skip_anomaly: bool = False,
    skip_baseline: bool = False,
    register: bool = False,
    check_only: bool = False,
    skip_poles: bool = True,
    max_wape: float = 3.0,
) -> int:
    """Execute the Pipeline V2 loop. Returns process exit code."""
    Path(PROJECT / "logs").mkdir(exist_ok=True)

    if check_only:
        report = run_all_gates(
            max_wape=max_wape,
            require_wape=True,
            require_baseline=False,
        )
        print(json.dumps(report.to_dict(), indent=2))
        return 0 if report.ok else 1

    # 1) Gold
    logger.info("═══ V2.1 Build Gold ═══")
    rc = _run([sys.executable, "pipeline_2_ai/scripts/build_um6p_gold.py"])
    if rc != 0:
        return rc

    # Pre-train gate: contract only
    pre = run_all_gates(require_wape=False, require_baseline=False)
    if not pre.ok:
        logger.error("Gold contract gate failed: {}", pre.to_dict())
        return 1
    logger.success("Gold contract gate OK")

    if not skip_train:
        logger.info("═══ V2.2 Train forecast from Gold ═══")
        train_cmd = [
            sys.executable,
            "pipeline_2_ai/training/train_um6p_forecast.py",
            "--from-gold",
        ]
        if skip_poles:
            train_cmd.append("--skip-poles")
        rc = _run(train_cmd)
        if rc != 0:
            return rc

        if not skip_anomaly:
            logger.info("═══ V2.3 Train Isolation Forest ═══")
            rc = _run([sys.executable, "pipeline_2_ai/training/train_um6p_anomaly.py"])
            if rc != 0:
                return rc

        if not skip_baseline:
            logger.info("═══ V2.4 Rebuild drift baseline ═══")
            rc = _run([sys.executable, "pipeline_2_ai/scripts/build_drift_baseline.py"])
            if rc != 0:
                return rc

    logger.info("═══ V2.5 Quality gates ═══")
    report = run_all_gates(
        max_wape=max_wape,
        require_wape=not skip_train,
        require_baseline=not skip_baseline and not skip_train,
    )
    print(json.dumps(report.to_dict(), indent=2))
    if not report.ok:
        logger.error("Pipeline V2 gates FAILED")
        return 1
    logger.success("All Pipeline V2 gates passed")

    if register:
        logger.info("═══ V2.6 Register LightGBM (MLflow) ═══")
        rc = _run([sys.executable, "pipeline_2_ai/scripts/register_um6p_model.py"])
        if rc != 0:
            return rc

    logger.success("Pipeline V2 complete")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="UM6P Pipeline V2 orchestrator")
    parser.add_argument("--skip-train", action="store_true", help="Only build Gold + contract gate")
    parser.add_argument("--skip-anomaly", action="store_true")
    parser.add_argument("--skip-baseline", action="store_true")
    parser.add_argument("--register", action="store_true", help="Register model after gates")
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="Run gates on existing artifacts (no rebuild/train)",
    )
    parser.add_argument(
        "--with-poles",
        action="store_true",
        help="Train pole-level models (slower)",
    )
    parser.add_argument("--max-wape", type=float, default=3.0)
    args = parser.parse_args()

    logger.remove()
    logger.add(
        sys.stderr, format="<green>{time:HH:mm:ss}</green> | <level>{level}</level> | {message}"
    )

    return run_pipeline_v2(
        skip_train=args.skip_train,
        skip_anomaly=args.skip_anomaly,
        skip_baseline=args.skip_baseline,
        register=args.register,
        check_only=args.check_only,
        skip_poles=not args.with_poles,
        max_wape=args.max_wape,
    )


if __name__ == "__main__":
    raise SystemExit(main())
