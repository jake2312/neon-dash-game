"""Powerups and collectible pickups."""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import pygame

from .settings import Settings


SHIELD = "shield"
SLOW_TIME = "slow_time"
MULTIPLIER = "multiplier"
MAGNET = "magnet"


@dataclass(slots=True)
class PowerupToken:
    """World token that grants a powerup on collection."""

    kind: str
    rect: pygame.Rect
    color: tuple[int, int, int]
    bob_phase: float = 0.0
    x: float = 0.0
    base_y: float = 0.0

    def __post_init__(self) -> None:
        self.x = float(self.rect.x)
        self.base_y = float(self.rect.y)

    def update(self, dt: float, world_speed: float) -> None:
        self.x -= world_speed * dt
        self.rect.x = int(self.x)
        self.bob_phase += dt * 3.0
        self.rect.y = int(self.base_y + 6.0 * math.sin(self.bob_phase))

    @property
    def offscreen(self) -> bool:
        return self.rect.right < -40

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        ox, oy = offset
        draw_rect = self.rect.move(ox, oy)
        glow = draw_rect.inflate(10, 10)
        pygame.draw.ellipse(surface, (*self.color, 90), glow)
        pygame.draw.rect(surface, self.color, draw_rect, border_radius=8)

        if self.kind == SHIELD:
            pygame.draw.circle(surface, (220, 255, 255), draw_rect.center, 8, 2)
        elif self.kind == SLOW_TIME:
            hand = (draw_rect.centerx + 6, draw_rect.centery - 6)
            pygame.draw.circle(surface, (220, 255, 255), draw_rect.center, 9, 2)
            pygame.draw.line(surface, (220, 255, 255), draw_rect.center, hand, 2)
        elif self.kind == MULTIPLIER:
            pygame.draw.line(
                surface,
                (220, 255, 255),
                (draw_rect.left + 8, draw_rect.top + 8),
                (draw_rect.right - 8, draw_rect.bottom - 8),
                2,
            )
            pygame.draw.line(
                surface,
                (220, 255, 255),
                (draw_rect.right - 8, draw_rect.top + 8),
                (draw_rect.left + 8, draw_rect.bottom - 8),
                2,
            )
        else:
            pygame.draw.circle(surface, (220, 255, 255), draw_rect.center, 4)
            pygame.draw.circle(surface, (220, 255, 255), draw_rect.center, 10, 2)


class PowerupManager:
    """Spawn, collect, and track active powerup effects."""

    COLORS = {
        SHIELD: (85, 210, 255),
        SLOW_TIME: (120, 150, 255),
        MULTIPLIER: (255, 210, 80),
        MAGNET: (255, 110, 190),
    }

    def __init__(self, settings: Settings, ground_y: int) -> None:
        self.settings = settings
        self.ground_y = ground_y
        self.tokens: list[PowerupToken] = []
        self.active_timers = {
            SLOW_TIME: 0.0,
            MULTIPLIER: 0.0,
            MAGNET: 0.0,
        }
        self.shield_active = False
        self.spawn_timer = 0.0
        self.reset()

    def reset(self) -> None:
        self.tokens.clear()
        self.active_timers = {SLOW_TIME: 0.0, MULTIPLIER: 0.0, MAGNET: 0.0}
        self.shield_active = False
        self.spawn_timer = random.uniform(
            self.settings.powerups.spawn_interval_min,
            self.settings.powerups.spawn_interval_max,
        )

    def _spawn_token(self) -> None:
        kind = random.choice((SHIELD, SLOW_TIME, MULTIPLIER, MAGNET))
        size = 28
        x = self.settings.screen_width + random.randint(80, 140)
        y = self.ground_y - random.randint(110, 230)
        rect = pygame.Rect(x, y, size, size)
        self.tokens.append(PowerupToken(kind=kind, rect=rect, color=self.COLORS[kind]))

        self.spawn_timer = random.uniform(
            self.settings.powerups.spawn_interval_min,
            self.settings.powerups.spawn_interval_max,
        )

    def _apply(self, kind: str) -> None:
        if kind == SHIELD:
            self.shield_active = True
        elif kind == SLOW_TIME:
            self.active_timers[SLOW_TIME] = self.settings.powerups.slow_time_duration
        elif kind == MULTIPLIER:
            self.active_timers[MULTIPLIER] = self.settings.powerups.multiplier_duration
        elif kind == MAGNET:
            self.active_timers[MAGNET] = self.settings.powerups.magnet_duration

    def update(self, dt: float, world_speed: float, player_hitbox: pygame.Rect) -> list[pygame.Vector2]:
        """Update world tokens and active durations; return collected token positions."""

        collected_positions: list[pygame.Vector2] = []
        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_token()

        for key, timer in tuple(self.active_timers.items()):
            self.active_timers[key] = max(0.0, timer - dt)

        remaining: list[PowerupToken] = []
        for token in self.tokens:
            token.update(dt, world_speed)
            if token.rect.colliderect(player_hitbox):
                collected_positions.append(pygame.Vector2(token.rect.center))
                self._apply(token.kind)
                continue
            if token.offscreen:
                continue
            remaining.append(token)
        self.tokens = remaining
        return collected_positions

    def consume_shield(self) -> bool:
        """Consume shield on hit; return whether one was available."""

        if not self.shield_active:
            return False
        self.shield_active = False
        return True

    def speed_factor(self) -> float:
        """Current world speed multiplier from active effects."""

        if self.active_timers[SLOW_TIME] > 0:
            return self.settings.powerups.slow_time_factor
        return 1.0

    def score_multiplier(self) -> float:
        """Current score multiplier."""

        return 2.0 if self.active_timers[MULTIPLIER] > 0 else 1.0

    def magnet_active(self) -> bool:
        return self.active_timers[MAGNET] > 0

    def active_powerups(self) -> list[str]:
        """List active powerup labels for HUD/debug."""

        labels: list[str] = []
        if self.shield_active:
            labels.append("Shield")
        if self.active_timers[SLOW_TIME] > 0:
            labels.append(f"Slow {self.active_timers[SLOW_TIME]:.1f}s")
        if self.active_timers[MULTIPLIER] > 0:
            labels.append(f"x2 {self.active_timers[MULTIPLIER]:.1f}s")
        if self.active_timers[MAGNET] > 0:
            labels.append(f"Magnet {self.active_timers[MAGNET]:.1f}s")
        return labels

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        for token in self.tokens:
            token.draw(surface, offset)


@dataclass(slots=True)
class PickupOrb:
    """Collectible scoring orb."""

    pos: pygame.Vector2
    radius: int = 9

    @property
    def offscreen(self) -> bool:
        return self.pos.x < -24

    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            int(self.pos.x - self.radius),
            int(self.pos.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def update(
        self,
        dt: float,
        world_speed: float,
        player_center: pygame.Vector2,
        magnet_enabled: bool,
        magnet_radius: float,
        magnet_strength: float,
    ) -> None:
        self.pos.x -= world_speed * dt

        if magnet_enabled:
            pull = player_center - self.pos
            distance = pull.length()
            if 2.0 < distance <= magnet_radius:
                self.pos += pull.normalize() * magnet_strength * dt

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        ox, oy = offset
        center = (int(self.pos.x) + ox, int(self.pos.y) + oy)
        pygame.draw.circle(surface, (60, 170, 230), center, self.radius + 4)
        pygame.draw.circle(surface, (125, 245, 255), center, self.radius)
        pygame.draw.circle(surface, (235, 255, 255), center, self.radius - 4)


@dataclass(slots=True)
class PickupUpdate:
    """Result bundle from pickup update tick."""

    points: int
    collected_positions: list[pygame.Vector2]
    collected_count: int


class PickupManager:
    """Spawn and score collectible orbs with combo streaks."""

    def __init__(self, settings: Settings, ground_y: int) -> None:
        self.settings = settings
        self.ground_y = ground_y
        self.pickups: list[PickupOrb] = []
        self.combo_streak = 0
        self.spawn_timer = 0.0
        self.reset()

    def reset(self) -> None:
        self.pickups.clear()
        self.combo_streak = 0
        self.spawn_timer = random.uniform(
            self.settings.pickups.spawn_interval_min,
            self.settings.pickups.spawn_interval_max,
        )

    def _spawn_pattern(self) -> None:
        start_x = self.settings.screen_width + random.randint(30, 100)
        pattern = random.choice(("single", "line", "stair"))

        if pattern == "single":
            y = self.ground_y - random.randint(80, 220)
            self.pickups.append(PickupOrb(pos=pygame.Vector2(start_x, y)))
            return

        if pattern == "line":
            y = self.ground_y - random.randint(75, 210)
            count = random.randint(3, 5)
            spacing = random.randint(42, 58)
            for idx in range(count):
                x = start_x + spacing * idx
                self.pickups.append(PickupOrb(pos=pygame.Vector2(x, y)))
            return

        count = random.randint(4, 6)
        spacing = random.randint(45, 60)
        rise = random.randint(12, 22)
        base_y = self.ground_y - random.randint(85, 120)
        direction = random.choice((-1, 1))
        for idx in range(count):
            y = base_y - direction * rise * idx
            y = max(120, min(self.ground_y - 60, y))
            x = start_x + spacing * idx
            self.pickups.append(PickupOrb(pos=pygame.Vector2(x, y)))

    def update(
        self,
        dt: float,
        world_speed: float,
        player_hitbox: pygame.Rect,
        player_center: pygame.Vector2,
        magnet_enabled: bool,
    ) -> PickupUpdate:
        """Update pickups and return scoring data for collected orbs."""

        self.spawn_timer -= dt
        if self.spawn_timer <= 0:
            self._spawn_pattern()
            self.spawn_timer = random.uniform(
                self.settings.pickups.spawn_interval_min,
                self.settings.pickups.spawn_interval_max,
            )

        points = 0
        collected_count = 0
        collected_positions: list[pygame.Vector2] = []
        missed_any = False
        remaining: list[PickupOrb] = []

        for pickup in self.pickups:
            pickup.update(
                dt=dt,
                world_speed=world_speed,
                player_center=player_center,
                magnet_enabled=magnet_enabled,
                magnet_radius=self.settings.powerups.magnet_radius,
                magnet_strength=self.settings.powerups.magnet_strength,
            )

            if pickup.rect().colliderect(player_hitbox):
                collected_count += 1
                self.combo_streak += 1
                bonus = min(
                    self.settings.pickups.combo_bonus_cap,
                    self.combo_streak * self.settings.pickups.combo_bonus_step,
                )
                points += self.settings.pickups.value + bonus
                collected_positions.append(pickup.pos.copy())
                continue

            if pickup.offscreen:
                missed_any = True
                continue

            remaining.append(pickup)

        if missed_any:
            self.combo_streak = 0

        self.pickups = remaining
        return PickupUpdate(points=points, collected_positions=collected_positions, collected_count=collected_count)

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        for pickup in self.pickups:
            pickup.draw(surface, offset)
