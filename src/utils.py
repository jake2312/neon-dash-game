"""Utility helpers for save data, math, and optional audio loading."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pygame

from .settings import Settings


class SilentSound:
    """No-op sound object used when audio assets are missing or mixer is unavailable."""

    def play(self, *args: Any, **kwargs: Any) -> None:  # noqa: D401
        return None

    def set_volume(self, *_: Any, **__: Any) -> None:
        return None


def clamp(value: float, min_value: float, max_value: float) -> float:
    """Clamp a number to the given inclusive bounds."""

    return max(min_value, min(max_value, value))


def default_save_payload(settings: Settings) -> dict[str, Any]:
    """Build default save payload from settings."""

    return {
        "high_score": settings.save_defaults.high_score,
        "accessibility": {
            "reduced_shake": settings.save_defaults.reduced_shake,
            "reduced_motion": settings.save_defaults.reduced_motion,
        },
    }


def _sanitize_save(raw: Any, settings: Settings) -> dict[str, Any]:
    payload = default_save_payload(settings)
    if not isinstance(raw, dict):
        return payload

    high_score = raw.get("high_score", payload["high_score"])
    try:
        payload["high_score"] = max(0, int(high_score))
    except (TypeError, ValueError):
        payload["high_score"] = settings.save_defaults.high_score

    accessibility = raw.get("accessibility", {})
    if isinstance(accessibility, dict):
        payload["accessibility"]["reduced_shake"] = bool(
            accessibility.get("reduced_shake", payload["accessibility"]["reduced_shake"])
        )
        payload["accessibility"]["reduced_motion"] = bool(
            accessibility.get("reduced_motion", payload["accessibility"]["reduced_motion"])
        )
    return payload


def load_save_data(settings: Settings) -> dict[str, Any]:
    """Load persistent data safely; recover from missing/corrupt files."""

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    default_payload = default_save_payload(settings)
    if not settings.save_path.exists():
        write_save_data(settings, default_payload)
        return default_payload

    try:
        with settings.save_path.open("r", encoding="utf-8") as handle:
            raw_data = json.load(handle)
    except (json.JSONDecodeError, OSError, TypeError):
        write_save_data(settings, default_payload)
        return default_payload

    sanitized = _sanitize_save(raw_data, settings)
    if sanitized != raw_data:
        write_save_data(settings, sanitized)
    return sanitized


def write_save_data(settings: Settings, payload: dict[str, Any]) -> None:
    """Persist save payload to disk."""

    settings.data_dir.mkdir(parents=True, exist_ok=True)
    with settings.save_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)


def load_sound(path: Path, default_volume: float = 1.0) -> pygame.mixer.Sound | SilentSound:
    """Load a sound if available; otherwise return a no-op sound."""

    if not pygame.mixer.get_init():
        return SilentSound()
    try:
        sound = pygame.mixer.Sound(path.as_posix())
        sound.set_volume(clamp(default_volume, 0.0, 1.0))
        return sound
    except (pygame.error, FileNotFoundError, OSError):
        return SilentSound()


def format_score(score: float) -> str:
    """Format score as an integer string."""

    return f"{int(score):,}"
