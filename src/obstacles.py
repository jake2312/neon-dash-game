"""Obstacle entities and spawning rules."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from .settings import Settings
from .utils import clamp


LOW_HURDLE = "low_hurdle"
HIGH_BARRIER = "high_barrier"
MOVING_PULSE = "moving_pulse"


@dataclass(slots=True)
class Obstacle:
    """Single world obstacle."""

    kind: str
    rect: pygame.Rect
    color: tuple[int, int, int]
    required_action: str
    speed_factor: float = 1.0
    base_y: float = 0.0
    amplitude: float = 0.0
    frequency: float = 0.0
    anim_time: float = 0.0
    x: float = 0.0

    def __post_init__(self) -> None:
        self.x = float(self.rect.x)

    def update(self, dt: float, world_speed: float) -> None:
        """Advance obstacle movement."""

        self.x -= world_speed * self.speed_factor * dt
        self.rect.x = int(self.x)
        if self.kind == MOVING_PULSE:
            self.anim_time += dt
            y = self.base_y + math.sin(self.anim_time * self.frequency) * self.amplitude
            self.rect.y = int(y)

    @property
    def offscreen(self) -> bool:
        return self.rect.right < -80

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Render obstacle with shape-based neon visuals."""

        ox, oy = offset
        draw_rect = self.rect.move(ox, oy)
        if self.kind == LOW_HURDLE:
            pygame.draw.rect(surface, (60, 80, 210), draw_rect.inflate(8, 8), border_radius=6)
            pygame.draw.rect(surface, self.color, draw_rect, border_radius=6)
            top_strip = pygame.Rect(draw_rect.x, draw_rect.y, draw_rect.width, 8)
            pygame.draw.rect(surface, (220, 235, 255), top_strip, border_radius=4)
            return

        if self.kind == HIGH_BARRIER:
            pygame.draw.rect(surface, (60, 40, 120), draw_rect.inflate(10, 6), border_radius=8)
            pygame.draw.rect(surface, self.color, draw_rect, border_radius=8)
            stripe_count = max(2, draw_rect.width // 14)
            for index in range(stripe_count):
                stripe = pygame.Rect(
                    draw_rect.x + index * 14,
                    draw_rect.y + 10,
                    6,
                    draw_rect.height - 20,
                )
                pygame.draw.rect(surface, (255, 220, 120), stripe, border_radius=3)
            return

        glow_rect = draw_rect.inflate(18, 18)
        pygame.draw.ellipse(surface, (90, 40, 170), glow_rect)
        pygame.draw.ellipse(surface, self.color, draw_rect)
        core = draw_rect.inflate(-16, -16)
        pygame.draw.ellipse(surface, (220, 255, 255), core)


class ObstacleManager:
    """Spawn/update obstacles while enforcing fair, avoidable sequences."""

    def __init__(self, settings: Settings, ground_y: int) -> None:
        self.settings = settings
        self.ground_y = ground_y
        self.obstacles: list[Obstacle] = []
        self.spawn_timer = 0.0
        self.elapsed = 0.0
        self.current_spawn_interval = settings.difficulty.base_spawn_interval
        self.last_required_action = "none"
        self.reset()

    def reset(self) -> None:
        """Reset runtime state."""

        self.obstacles.clear()
        self.elapsed = 0.0
        self.spawn_timer = 0.85
        self.current_spawn_interval = self.settings.difficulty.base_spawn_interval
        self.last_required_action = "none"

    def _difficulty_ratio(self) -> float:
        return clamp(self.elapsed / 110.0, 0.0, 1.0)

    def _compute_spawn_interval(self) -> float:
        cfg = self.settings.difficulty
        return max(cfg.min_spawn_interval, cfg.base_spawn_interval - self.elapsed * cfg.spawn_ramp_per_second)

    def _minimum_gap_px(self, new_action: str, world_speed: float) -> float:
        previous = self.last_required_action
        if previous == "none":
            return world_speed * 0.55 + 80
        if previous in ("jump", "slide") and new_action in ("jump", "slide") and previous != new_action:
            return world_speed * 1.05 + 110
        if "either" in (previous, new_action):
            return world_speed * 0.70 + 85
        return world_speed * 0.58 + 65

    def _choose_kind(self) -> str:
        difficulty = self._difficulty_ratio()
        low_weight = 0.42
        high_weight = 0.36
        moving_weight = 0.22 + 0.08 * difficulty
        total = low_weight + high_weight + moving_weight
        roll = random.uniform(0.0, total)
        if roll < low_weight:
            return LOW_HURDLE
        if roll < low_weight + high_weight:
            return HIGH_BARRIER
        return MOVING_PULSE

    def _build_obstacle(self, kind: str, spawn_x: int) -> Obstacle:
        if kind == LOW_HURDLE:
            width = random.randint(44, 58)
            height = random.randint(30, 40)
            rect = pygame.Rect(spawn_x, self.ground_y - height, width, height)
            return Obstacle(kind, rect, (120, 165, 255), "jump")

        if kind == HIGH_BARRIER:
            width = random.randint(58, 76)
            clearance = random.randint(52, 60)
            height = random.randint(88, 112)
            y = self.ground_y - clearance - height
            rect = pygame.Rect(spawn_x, y, width, height)
            return Obstacle(kind, rect, (255, 120, 70), "slide")

        size = random.randint(42, 54)
        base_y = float(self.ground_y - random.randint(140, 220))
        rect = pygame.Rect(spawn_x, int(base_y), size, size)
        return Obstacle(
            kind=kind,
            rect=rect,
            color=(195, 95, 255),
            required_action="either",
            speed_factor=random.uniform(0.88, 1.22),
            base_y=base_y,
            amplitude=random.uniform(32.0, 70.0),
            frequency=random.uniform(1.8, 2.9),
        )

    def _try_spawn(self, world_speed: float) -> None:
        spawn_x = self.settings.screen_width + random.randint(50, 150)
        obstacle = self._build_obstacle(self._choose_kind(), spawn_x)

        if self.obstacles:
            rightmost = max(item.rect.right for item in self.obstacles)
            gap = spawn_x - rightmost
            min_gap = self._minimum_gap_px(obstacle.required_action, world_speed)
            if gap < min_gap:
                self.spawn_timer = 0.12
                return

        self.obstacles.append(obstacle)
        self.last_required_action = obstacle.required_action
        self.spawn_timer = self.current_spawn_interval + random.uniform(-0.12, 0.18)
        self.spawn_timer = max(0.24, self.spawn_timer)

    def update(self, dt: float, world_speed: float) -> None:
        """Update spawn timer and every active obstacle."""

        self.elapsed += dt
        self.current_spawn_interval = self._compute_spawn_interval()
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._try_spawn(world_speed)

        for obstacle in self.obstacles:
            obstacle.update(dt, world_speed)
        self.obstacles = [obstacle for obstacle in self.obstacles if not obstacle.offscreen]

    def first_collision(self, hitbox: pygame.Rect) -> Obstacle | None:
        """Return the first colliding obstacle, if any."""

        for obstacle in self.obstacles:
            if obstacle.rect.colliderect(hitbox):
                return obstacle
        return None

    def remove(self, obstacle: Obstacle) -> None:
        """Remove obstacle (used after shield absorbs hit)."""

        if obstacle in self.obstacles:
            self.obstacles.remove(obstacle)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Draw all active obstacles."""

        for obstacle in self.obstacles:
            obstacle.draw(surface, offset)
