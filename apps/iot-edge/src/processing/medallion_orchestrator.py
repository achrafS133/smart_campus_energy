"""OMEGA OS medallion orchestrator: ENTSO-E → Delta Gold → Feast materialize."""

from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

logger = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parents[2]


def _resolve_medallion_mode(explicit: str | None) -> str:
    """Pick Spark vs lite medallion backend."""
    mode = (explicit or os.getenv("ENTSOE_MEDALLION_MODE", "auto")).strip().lower()
    if mode == "auto":
        return "lite" if sys.platform == "win32" else "spark"
    if mode not in {"spark", "lite"}:
        raise ValueError(f"invalid ENTSOE_MEDALLION_MODE={mode!r} (use auto|spark|lite)")
    return mode


def _run_module(module: str, *args: str, optional: bool = False) -> bool:
    cmd = [sys.executable, "-m", module, *args]
    logger.info("running %s", " ".join(cmd))
    result = subprocess.run(cmd, cwd=str(ROOT), check=False)
    if result.returncode != 0:
        if optional:
            logger.warning("optional step failed: %s exit=%s", module, result.returncode)
            return False
        raise RuntimeError(f"step failed: {module} exit={result.returncode}")
    return True


def _feast_config_path() -> Path:
    repo = ROOT / "config" / "feast" / "feature_repo"
    override = os.getenv("FEAST_FS_YAML_FILE", "").strip()
    if override:
        return Path(override)
    if sys.platform == "win32" and (repo / "feature_store.local.yaml").exists():
        return repo / "feature_store.local.yaml"
    return repo / "feature_store.yaml"


def materialize_feast() -> None:
    """Run ``feast materialize-incremental`` (Docker Feast or local CLI)."""
    repo = ROOT / "config" / "feast" / "feature_repo"
    end = datetime.now(UTC).isoformat()
    fs_yaml = _feast_config_path()
    env = os.environ.copy()
    # Feast CLI reads FEAST_FS_YAML_FILE_PATH (not FEAST_FS_YAML_FILE).
    env["FEAST_FS_YAML_FILE_PATH"] = str(fs_yaml)

    docker_cmd = [
        "docker",
        "exec",
        "feast-online",
        "feast",
        "materialize-incremental",
        end,
    ]
    # Prefer local Feast CLI on Windows; Docker feast-online is optional.
    docker_probe = subprocess.run(
        ["docker", "inspect", "-f", "{{.State.Running}}", "feast-online"],
        cwd=str(ROOT),
        check=False,
        capture_output=True,
        text=True,
        env=env,
    )
    if docker_probe.returncode == 0 and (docker_probe.stdout or "").strip().lower() == "true":
        logger.info("try feast via docker container feast-online")
        docker_result = subprocess.run(docker_cmd, cwd=str(ROOT), check=False, env=env)
        if docker_result.returncode == 0:
            return
    else:
        logger.info("feast-online container not running — using local Feast CLI")

    # Apply registry first on Windows (local yaml + relative data/).
    apply_cmd = ["feast", "-f", str(fs_yaml), "apply"]
    logger.info("feast apply config=%s", fs_yaml)
    apply_result = subprocess.run(apply_cmd, cwd=str(repo), check=False, env=env)
    if apply_result.returncode != 0:
        raise RuntimeError(f"feast apply failed exit={apply_result.returncode}")

    cmd = ["feast", "-f", str(fs_yaml), "materialize-incremental", end]
    logger.info("feast materialize-incremental end=%s repo=%s config=%s", end, repo, fs_yaml)
    result = subprocess.run(cmd, cwd=str(repo), check=False, env=env)
    if result.returncode != 0:
        raise RuntimeError(f"feast materialize failed exit={result.returncode}")


def run_pipeline(*, skip_feast: bool = False, skip_medallion: bool = False, medallion_mode: str | None = None) -> None:
    """ENTSO-E medallion batch + optional Feast incremental materialization."""
    if skip_medallion:
        logger.info("skipping medallion (--skip-medallion)")
    else:
        mode = _resolve_medallion_mode(medallion_mode)
        module = (
            "src.processing.entsoe_medallion_lite"
            if mode == "lite"
            else "src.processing.entsoe_medallion"
        )
        logger.info("medallion_backend=%s module=%s", mode, module)
        _run_module(module, "--step", "all")
    if skip_feast:
        logger.info("skipping feast materialize (--skip-feast)")
        return
    try:
        materialize_feast()
    except RuntimeError as exc:
        logger.warning("feast_cli_unavailable: %s — falling back to entsoe_feast_lite", exc)
        if not _run_module("src.processing.entsoe_feast_lite", optional=True):
            logger.warning(
                "entsoe_feast_lite also failed — ENTSO-E worker may already have Redis latest"
            )


def main() -> None:
    parser = argparse.ArgumentParser(description="OMEGA medallion + Feast orchestrator")
    parser.add_argument("--skip-feast", action="store_true")
    parser.add_argument("--skip-medallion", action="store_true")
    parser.add_argument(
        "--medallion-mode",
        choices=["auto", "spark", "lite"],
        default=None,
        help="Medallion backend (default: lite on Windows, spark elsewhere)",
    )
    parser.add_argument("--entsoe-once", action="store_true", help="Poll ENTSO-E once before medallion")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    if args.entsoe_once:
        _run_module("src.ingestion.entsoe_worker", "--once")

    run_pipeline(
        skip_feast=args.skip_feast,
        skip_medallion=args.skip_medallion,
        medallion_mode=args.medallion_mode,
    )
    logger.info("omega_pipeline_complete")


if __name__ == "__main__":
    main()
