"""Resolve monorepo data paths without hardcoded machine-specific directories."""

from __future__ import annotations

import os
from pathlib import Path


def find_repo_root(start: Path | None = None) -> Path:
    """Walk up from *start* until the PFE monorepo root is found."""
    if env_root := os.getenv("PFE_ROOT"):
        p = Path(env_root).expanduser().resolve()
        if p.is_dir():
            return p

    start = (start or Path(__file__)).resolve()
    for candidate in [start, *start.parents]:
        if (candidate / "apps" / "ml-api").is_dir() and (candidate / "apps" / "iot-edge").is_dir():
            return candidate
        if (candidate / "apps" / "ml-api").is_dir() and (candidate / "data").is_dir():
            return candidate
    return Path.cwd()


REPO_ROOT = find_repo_root()


def _env_path(name: str) -> Path | None:
    raw = os.getenv(name, "").strip()
    if not raw:
        return None
    p = Path(raw).expanduser()
    return p if p.exists() else None


def first_existing(*relative: str, env_var: str | None = None) -> Path | None:
    """Return the first path that exists (env override, then repo-relative)."""
    if env_var:
        found = _env_path(env_var)
        if found is not None:
            return found
    for rel in relative:
        if not rel:
            continue
        p = Path(rel)
        if not p.is_absolute():
            p = REPO_ROOT / rel
        if p.exists():
            return p
    return None


def ashrae_leak_path() -> Path | None:
    return first_existing(
        "data/leak.feather",
        "data/kaggle_kernel_output/leak.feather",
        "vibe_agent/leak.feather",
        "leak.feather",
        env_var="ASHRAE_LEAK_PATH",
    )


def ashrae_building_metadata_path() -> Path | None:
    return first_existing(
        "apps/ml-api/data/building_metadata.csv",
        "data/ashrae-energy-prediction/building_metadata.csv",
        env_var="ASHRAE_BUILDING_META_PATH",
    )


def ashrae_weather_path() -> Path | None:
    return first_existing(
        "apps/ml-api/data/weather_train.csv",
        "data/ashrae-energy-prediction/weather_train.csv",
        env_var="ASHRAE_WEATHER_PATH",
    )


def benguerir_weather_path() -> Path | None:
    return first_existing(
        "data/weather_benguerir.csv",
        "apps/iot-edge/data/weather_benguerir.csv",
        env_var="BENGUERIR_WEATHER_PATH",
    )


def leak_feather_candidates() -> list[str]:
    """Ordered candidate strings for legacy callers expecting a list."""
    out: list[str] = []
    if p := _env_path("ASHRAE_LEAK_PATH"):
        out.append(str(p))
    for rel in (
        "data/kaggle_kernel_output/leak.feather",
        "data/leak.feather",
        "vibe_agent/leak.feather",
        "leak.feather",
    ):
        out.append(str(REPO_ROOT / rel))
    return out
