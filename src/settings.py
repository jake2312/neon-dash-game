"""Game settings and tunable constants."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class DifficultySettings:
    """Difficulty ramp values used during endless play."""

    base_scroll_speed: float = 330.0
    max_scroll_speed: float = 620.0
    speed_ramp_per_second: float = 7.0
    base_spawn_interval: float = 1.25
    min_spawn_interval: float = 0.50
    spawn_ramp_per_second: float = 0.018


@dataclass(slots=True)
class PlayerSettings:
    """Player movement tuning."""

    x_ratio: float = 0.18
    stand_size: tuple[int, int] = (56, 74)
    slide_size: tuple[int, int] = (68, 42)
    gravity: float = 2700.0
    jump_velocity: float = 980.0


@dataclass(slots=True)
class PowerupSettings:
    """Powerup durations and behavior."""

    spawn_interval_min: float = 8.0
    spawn_interval_max: float = 14.0
    slow_time_duration: float = 5.0
    slow_time_factor: float = 0.65
    multiplier_duration: float = 7.0
    magnet_duration: float = 7.0
    magnet_radius: float = 250.0
    magnet_strength: float = 1300.0


@dataclass(slots=True)
class PickupSettings:
    """Pickup spawning and score values."""

    value: int = 10
    spawn_interval_min: float = 0.55
    spawn_interval_max: float = 1.10
    combo_bonus_step: int = 2
    combo_bonus_cap: int = 20


@dataclass(slots=True)
class VisualSettings:
    """Visual and feedback tuning."""

    ground_height: int = 130
    base_screen_shake: float = 11.0
    reduced_shake_factor: float = 0.35
    reduced_motion_factor: float = 0.45


@dataclass(slots=True)
class AudioSettings:
    """Audio volumes."""

    master_volume: float = 0.45
    sfx_volume: float = 0.60


@dataclass(slots=True)
class SaveDefaults:
    """Default persisted data values."""

    high_score: int = 0
    reduced_shake: bool = False
    reduced_motion: bool = False


@dataclass(slots=True)
class Settings:
    """Root settings object shared across systems."""

    title: str = "Neon Dash: Slide & Surge"
    screen_width: int = 1280
    screen_height: int = 720
    fps: int = 60
    distance_score_rate: float = 0.06
    data_dir_name: str = "data"
    save_file_name: str = "save.json"
    difficulty: DifficultySettings = field(default_factory=DifficultySettings)
    player: PlayerSettings = field(default_factory=PlayerSettings)
    powerups: PowerupSettings = field(default_factory=PowerupSettings)
    pickups: PickupSettings = field(default_factory=PickupSettings)
    visuals: VisualSettings = field(default_factory=VisualSettings)
    audio: AudioSettings = field(default_factory=AudioSettings)
    save_defaults: SaveDefaults = field(default_factory=SaveDefaults)

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[1]

    @property
    def data_dir(self) -> Path:
        return self.project_root / self.data_dir_name

    @property
    def save_path(self) -> Path:
        return self.data_dir / self.save_file_name
