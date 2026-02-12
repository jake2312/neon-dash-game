"""Player entity and movement logic."""

from __future__ import annotations

import pygame

from .settings import Settings


class Player:
    """Auto-running runner character with jump/slide movement."""

    def __init__(self, settings: Settings, ground_y: int) -> None:
        self.settings = settings
        self.ground_y = ground_y
        self.x = self.settings.screen_width * self.settings.player.x_ratio
        self.stand_size = self.settings.player.stand_size
        self.slide_size = self.settings.player.slide_size
        self.color = (90, 240, 255)
        self.accent_color = (230, 255, 255)
        self.rect = pygame.Rect(int(self.x), 0, *self.stand_size)

        self.pos_y = 0.0
        self.vertical_velocity = 0.0
        self.slide_intent = False
        self.is_sliding = False
        self.on_ground = True
        self.double_jump_enabled = False
        self.jump_count = 0
        self.reset()

    def reset(self) -> None:
        """Reset player to spawn position and neutral state."""

        self.rect.size = self.stand_size
        self.pos_y = float(self.ground_y - self.rect.height)
        self.vertical_velocity = 0.0
        self.slide_intent = False
        self.is_sliding = False
        self.on_ground = True
        self.double_jump_enabled = False
        self.jump_count = 0
        self._sync_rect()

    def set_slide_intent(self, active: bool) -> None:
        """Set whether slide key is currently held."""

        self.slide_intent = active

    def set_double_jump_enabled(self, enabled: bool) -> None:
        """Toggle optional double-jump behavior."""

        self.double_jump_enabled = enabled
        if not enabled and self.jump_count > 1:
            self.jump_count = 1

    def try_jump(self) -> bool:
        """Attempt to jump; supports optional double jump power."""

        if self.on_ground:
            self._set_sliding(False)
            self.on_ground = False
            self.vertical_velocity = -self.settings.player.jump_velocity
            self.jump_count = 1
            return True

        if self.double_jump_enabled and self.jump_count < 2:
            self.vertical_velocity = -self.settings.player.jump_velocity * 0.94
            self.jump_count += 1
            return True
        return False

    def _set_sliding(self, active: bool) -> None:
        if active == self.is_sliding:
            return
        current_bottom = self.pos_y + self.rect.height
        new_size = self.slide_size if active else self.stand_size
        self.rect.size = new_size
        self.pos_y = current_bottom - self.rect.height
        self.is_sliding = active

    def _sync_rect(self) -> None:
        self.rect.x = int(self.x)
        self.rect.y = int(self.pos_y)

    def update(self, dt: float) -> None:
        """Update movement/physics with delta time."""

        should_slide = self.slide_intent and self.on_ground
        self._set_sliding(should_slide)

        if not self.on_ground:
            self.vertical_velocity += self.settings.player.gravity * dt
            self.pos_y += self.vertical_velocity * dt

        floor_top = float(self.ground_y - self.rect.height)
        if self.pos_y >= floor_top:
            self.pos_y = floor_top
            self.vertical_velocity = 0.0
            if not self.on_ground:
                self.jump_count = 0
            self.on_ground = True

        self._sync_rect()

    def get_hitbox(self) -> pygame.Rect:
        """Return a slightly smaller hitbox for fair collisions."""

        hitbox = self.rect.inflate(-18, -14)
        if self.is_sliding:
            hitbox.inflate_ip(-4, -4)
            hitbox.y += 2
        return hitbox

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Render player with neon body and glow."""

        ox, oy = offset
        draw_rect = self.rect.move(ox, oy)
        glow_rect = draw_rect.inflate(12, 12)
        pygame.draw.rect(surface, (25, 130, 180), glow_rect, border_radius=10)
        pygame.draw.rect(surface, self.color, draw_rect, border_radius=9)

        visor = pygame.Rect(draw_rect.x + 8, draw_rect.y + 8, draw_rect.width - 16, 12)
        pygame.draw.rect(surface, self.accent_color, visor, border_radius=5)

    def draw_hitbox(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        """Debug draw for collision box."""

        ox, oy = offset
        pygame.draw.rect(surface, (255, 80, 80), self.get_hitbox().move(ox, oy), 1)
