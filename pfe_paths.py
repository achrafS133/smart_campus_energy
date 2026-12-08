"""Shared path helpers for scripts at the PFE monorepo root."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent

# Re-export vibe_agent resolver when importable from repo root scripts.
try:
    import sys

    iot_cfg = ROOT / "apps" / "iot-edge" / "src" / "config"
    if str(iot_cfg) not in sys.path:
        sys.path.insert(0, str(iot_cfg.parent.parent))
    from src.config.repo_paths import (  # type: ignore
        REPO_ROOT,
        ashrae_leak_path,
        find_repo_root,
    )
except ImportError:
    REPO_ROOT = ROOT
    find_repo_root = lambda start=None: ROOT  # noqa: E731

    def ashrae_leak_path():
        for rel in ("data/leak.feather", "data/kaggle_kernel_output/leak.feather"):
            p = ROOT / rel
            if p.exists():
                return p
        return None
