from __future__ import annotations

import json
import logging
from pathlib import Path

from pfe_brain.config import Settings
from pfe_brain.llm.registry import (
    MODEL_PRESETS,
    apply_preset,
    get_preset,
    match_preset_id,
    preset_available,
)

logger = logging.getLogger(__name__)

_SELECTION_FILE = Path(__file__).resolve().parents[3] / ".model_selection.json"


def load_saved_preset_id() -> str | None:
    if not _SELECTION_FILE.exists():
        return None
    try:
        data = json.loads(_SELECTION_FILE.read_text(encoding="utf-8"))
        preset_id = data.get("preset_id")
        if preset_id and get_preset(preset_id):
            return preset_id
    except (json.JSONDecodeError, OSError) as exc:
        logger.warning("Could not read model selection: %s", exc)
    return None


def save_preset_id(preset_id: str) -> None:
    try:
        _SELECTION_FILE.write_text(
            json.dumps({"preset_id": preset_id}, indent=2),
            encoding="utf-8",
        )
    except OSError as exc:
        logger.warning("Could not persist model selection: %s", exc)


def resolve_initial_settings(base: Settings) -> tuple[Settings, str]:
    saved = load_saved_preset_id()
    if saved:
        preset = get_preset(saved)
        if preset and preset_available(base, preset):
            return apply_preset(base, preset), saved
        if saved:
            logger.warning(
                "Saved model preset %r unavailable — falling back to next available preset",
                saved,
            )

    preset_id = match_preset_id(base)
    preset = get_preset(preset_id)
    if preset and preset_available(base, preset):
        save_preset_id(preset_id)
        return apply_preset(base, preset), preset_id

    for fallback in MODEL_PRESETS:
        if preset_available(base, fallback):
            save_preset_id(fallback.id)
            return apply_preset(base, fallback), fallback.id

    return base, preset_id


def list_presets(base: Settings, active_id: str) -> list[dict]:
    items: list[dict] = []
    for preset in MODEL_PRESETS:
        items.append(
            {
                "id": preset.id,
                "title": preset.title,
                "provider": preset.provider,
                "model": preset.model,
                "description": preset.description,
                "temperature": preset.temperature,
                "top_p": preset.top_p,
                "badge": preset.badge,
                "available": preset_available(base, preset),
                "active": preset.id == active_id,
            }
        )
    return items
