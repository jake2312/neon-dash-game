"""Core game loop and state management."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame

from .obstacles import ObstacleManager
from .particles import ParticleSystem
from .player import Player
from .powerups import PickupManager, PowerupManager
from .settings import Settings
from .ui import UIManager
from .utils import load_save_data, load_sound, write_save_data


STATE_MENU = "menu"
STATE_HOW_TO = "how_to"
STATE_PLAYING = "playing"
STATE_PAUSED = "paused"
STATE_GAME_OVER = "game_over"

JUMP_KEYS = (pygame.K_SPACE, pygame.K_w, pygame.K_UP)
SLIDE_KEYS = (pygame.K_s, pygame.K_DOWN)


@dataclass(slots=True)
class StripItem:
    """Single procedural shape for parallax strips."""

    x: float
    width: int
    height: int


class ParallaxBackground:
    """Shape-only animated background with parallax strips."""

    def __init__(self, settings: Settings, ground_y: int) -> None:
        self.settings = settings
        self.width = settings.screen_width
        self.height = settings.screen_height
        self.ground_y = ground_y
        self.gradient = pygame.Surface((self.width, self.height))
        self.motion_scale = 1.0

        self._build_gradient()
        self.stars = self._build_stars(38)
        self.back_strip = self._build_strip(min_w=70, max_w=170, min_h=80, max_h=190, coverage=2.2)
        self.front_strip = self._build_strip(min_w=38, max_w=90, min_h=50, max_h=130, coverage=2.2)
        self.track_offset = 0.0

    def _build_gradient(self) -> None:
        top = pygame.Color(7, 12, 30)
        mid = pygame.Color(15, 20, 44)
        bottom = pygame.Color(22, 14, 52)
        for y in range(self.height):
            ratio = y / (self.height - 1)
            if ratio < 0.58:
                local = ratio / 0.58
                color = top.lerp(mid, local)
            else:
                local = (ratio - 0.58) / 0.42
                color = mid.lerp(bottom, local)
            pygame.draw.line(self.gradient, color, (0, y), (self.width, y))

    def _build_stars(self, count: int) -> list[dict[str, float]]:
        stars: list[dict[str, float]] = []
        for _ in range(count):
            stars.append(
                {
                    "x": random.uniform(0, self.width),
                    "y": random.uniform(35, self.ground_y - 180),
                    "radius": random.uniform(1.0, 2.8),
                    "speed": random.uniform(0.08, 0.2),
                }
            )
        return stars

    def _build_strip(self, min_w: int, max_w: int, min_h: int, max_h: int, coverage: float) -> list[StripItem]:
        items: list[StripItem] = []
        x = 0.0
        while x < self.width * coverage:
            width = random.randint(min_w, max_w)
            height = random.randint(min_h, max_h)
            items.append(StripItem(x=x, width=width, height=height))
            x += width + random.randint(18, 48)
        return items

    def reset(self) -> None:
        self.track_offset = 0.0

    def _update_strip(
        self,
        strip: list[StripItem],
        dt: float,
        world_speed: float,
        factor: float,
        min_h: int,
        max_h: int,
        min_w: int,
        max_w: int,
    ) -> None:
        move = world_speed * factor * dt * self.motion_scale
        for item in strip:
            item.x -= move

        if not strip:
            return

        rightmost = max(item.x + item.width for item in strip)
        for item in strip:
            if item.x + item.width < -2:
                item.width = random.randint(min_w, max_w)
                item.height = random.randint(min_h, max_h)
                item.x = rightmost + random.randint(20, 50)
                rightmost = item.x + item.width

    def update(self, dt: float, world_speed: float, reduced_motion: bool) -> None:
        """Update animated background with optional reduced motion."""

        self.motion_scale = (
            self.settings.visuals.reduced_motion_factor if reduced_motion else 1.0
        )

        for star in self.stars:
            star["x"] -= world_speed * star["speed"] * dt * self.motion_scale
            if star["x"] < -4:
                star["x"] = self.width + random.uniform(4, 18)
                star["y"] = random.uniform(35, self.ground_y - 180)

        self._update_strip(
            self.back_strip,
            dt=dt,
            world_speed=world_speed,
            factor=0.18,
            min_h=80,
            max_h=190,
            min_w=70,
            max_w=170,
        )
        self._update_strip(
            self.front_strip,
            dt=dt,
            world_speed=world_speed,
            factor=0.34,
            min_h=50,
            max_h=130,
            min_w=38,
            max_w=90,
        )
        self.track_offset = (self.track_offset + world_speed * 0.7 * dt * self.motion_scale) % 88

    def draw(self, surface: pygame.Surface) -> None:
        """Render background and ground runway."""

        surface.blit(self.gradient, (0, 0))

        for star in self.stars:
            pygame.draw.circle(
                surface,
                (185, 215, 255),
                (int(star["x"]), int(star["y"])),
                int(star["radius"]),
            )

        moon_pos = (self.width - 160, 120)
        pygame.draw.circle(surface, (80, 90, 150), moon_pos, 62)
        pygame.draw.circle(surface, (150, 170, 230), moon_pos, 56)

        for item in self.back_strip:
            rect = pygame.Rect(int(item.x), self.ground_y - item.height, item.width, item.height)
            pygame.draw.rect(surface, (36, 44, 90), rect, border_radius=4)

        for item in self.front_strip:
            rect = pygame.Rect(int(item.x), self.ground_y - item.height, item.width, item.height)
            pygame.draw.rect(surface, (52, 72, 128), rect, border_radius=4)

        ground_rect = pygame.Rect(0, self.ground_y, self.width, self.height - self.ground_y)
        pygame.draw.rect(surface, (16, 16, 30), ground_rect)
        pygame.draw.line(surface, (110, 245, 255), (0, self.ground_y), (self.width, self.ground_y), 3)

        stripe_width = 70
        stripe_gap = 42
        x = -self.track_offset
        while x < self.width + stripe_width:
            stripe = pygame.Rect(int(x), self.ground_y + 36, stripe_width, 8)
            pygame.draw.rect(surface, (100, 145, 235), stripe, border_radius=4)
            x += stripe_width + stripe_gap


class Game:
    """Top-level game object."""

    def __init__(self) -> None:
        pygame.init()
        try:
            pygame.mixer.init()
        except pygame.error:
            pass

        self.settings = Settings()
        self.screen = pygame.display.set_mode((self.settings.screen_width, self.settings.screen_height))
        pygame.display.set_caption(self.settings.title)
        self.clock = pygame.time.Clock()
        self.running = True

        self.scene = pygame.Surface((self.settings.screen_width, self.settings.screen_height))
        self.ground_y = self.settings.screen_height - self.settings.visuals.ground_height

        self.save_data = load_save_data(self.settings)
        self.high_score = float(self.save_data["high_score"])
        self.reduced_shake = bool(self.save_data["accessibility"]["reduced_shake"])
        self.reduced_motion = bool(self.save_data["accessibility"]["reduced_motion"])

        self.background = ParallaxBackground(self.settings, self.ground_y)
        self.player = Player(self.settings, self.ground_y)
        self.obstacles = ObstacleManager(self.settings, self.ground_y)
        self.powerups = PowerupManager(self.settings, self.ground_y)
        self.pickups = PickupManager(self.settings, self.ground_y)
        self.particles = ParticleSystem()
        self.ui = UIManager((self.settings.screen_width, self.settings.screen_height))

        assets = self.settings.project_root / "assets"
        self.sfx_pickup = load_sound(assets / "pickup.wav", self.settings.audio.sfx_volume)
        self.sfx_hit = load_sound(assets / "hit.wav", self.settings.audio.sfx_volume)
        self.sfx_powerup = load_sound(assets / "powerup.wav", self.settings.audio.sfx_volume)

        self.state = STATE_MENU
        self.menu_index = 0
        self.game_over_index = 0
        self.show_debug = False

        self.distance_score = 0.0
        self.pickup_score = 0.0
        self.total_score = 0.0
        self.base_scroll_speed = self.settings.difficulty.base_scroll_speed
        self.current_speed = self.base_scroll_speed

        self.shake_time_left = 0.0
        self.shake_total_time = 0.0
        self.shake_magnitude = 0.0

    def _save_progress(self) -> None:
        payload = {
            "high_score": int(self.high_score),
            "accessibility": {
                "reduced_shake": self.reduced_shake,
                "reduced_motion": self.reduced_motion,
            },
        }
        write_save_data(self.settings, payload)

    def _toggle_accessibility(self) -> None:
        self.reduced_motion = not self.reduced_motion
        self.reduced_shake = self.reduced_motion
        self._save_progress()

    def _start_run(self) -> None:
        self.player.reset()
        self.obstacles.reset()
        self.powerups.reset()
        self.pickups.reset()
        self.particles.clear()
        self.background.reset()

        self.distance_score = 0.0
        self.pickup_score = 0.0
        self.total_score = 0.0
        self.current_speed = self.settings.difficulty.base_scroll_speed
        self.shake_time_left = 0.0
        self.shake_total_time = 0.0
        self.shake_magnitude = 0.0
        self.state = STATE_PLAYING

    def _trigger_shake(self, magnitude: float, duration: float) -> None:
        if self.reduced_shake:
            magnitude *= self.settings.visuals.reduced_shake_factor
        self.shake_magnitude = max(self.shake_magnitude, magnitude)
        self.shake_total_time = max(self.shake_total_time, duration)
        self.shake_time_left = max(self.shake_time_left, duration)

    def _shake_offset(self) -> tuple[int, int]:
        if self.shake_time_left <= 0 or self.shake_total_time <= 0:
            return (0, 0)
        ratio = self.shake_time_left / self.shake_total_time
        amount = max(0, int(self.shake_magnitude * ratio))
        if amount <= 0:
            return (0, 0)
        return (
            random.randint(-amount, amount),
            random.randint(-amount, amount),
        )

    def _game_over(self) -> None:
        self.state = STATE_GAME_OVER
        self.game_over_index = 0
        self.player.set_slide_intent(False)
        if self.total_score > self.high_score:
            self.high_score = self.total_score
            self._save_progress()

    def _handle_menu_input(self, key: int) -> None:
        if key in (pygame.K_UP, pygame.K_w):
            self.menu_index = (self.menu_index - 1) % 4
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.menu_index = (self.menu_index + 1) % 4
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.menu_index == 0:
                self._start_run()
            elif self.menu_index == 1:
                self.state = STATE_HOW_TO
            elif self.menu_index == 2:
                self._toggle_accessibility()
            else:
                self.running = False

    def _handle_how_to_input(self, key: int) -> None:
        if key in (pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE):
            self.state = STATE_MENU

    def _handle_playing_keydown(self, key: int) -> None:
        if key in JUMP_KEYS:
            self.player.try_jump()
        elif key in SLIDE_KEYS:
            self.player.set_slide_intent(True)
        elif key == pygame.K_ESCAPE:
            self.state = STATE_PAUSED

    def _handle_paused_input(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            self.state = STATE_PLAYING
        elif key == pygame.K_m:
            self.state = STATE_MENU

    def _handle_game_over_input(self, key: int) -> None:
        if key in (pygame.K_UP, pygame.K_w):
            self.game_over_index = (self.game_over_index - 1) % 3
        elif key in (pygame.K_DOWN, pygame.K_s):
            self.game_over_index = (self.game_over_index + 1) % 3
        elif key in (pygame.K_RETURN, pygame.K_SPACE):
            if self.game_over_index == 0:
                self._start_run()
            elif self.game_over_index == 1:
                self.state = STATE_MENU
            else:
                self.running = False
        elif key == pygame.K_ESCAPE:
            self.state = STATE_MENU

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F3:
                    self.show_debug = not self.show_debug
                    continue

                if self.state == STATE_MENU:
                    self._handle_menu_input(event.key)
                elif self.state == STATE_HOW_TO:
                    self._handle_how_to_input(event.key)
                elif self.state == STATE_PLAYING:
                    self._handle_playing_keydown(event.key)
                elif self.state == STATE_PAUSED:
                    self._handle_paused_input(event.key)
                elif self.state == STATE_GAME_OVER:
                    self._handle_game_over_input(event.key)

            if event.type == pygame.KEYUP and self.state == STATE_PLAYING:
                if event.key in SLIDE_KEYS:
                    self.player.set_slide_intent(False)

    def _update_playing(self, dt: float) -> None:
        self.shake_time_left = max(0.0, self.shake_time_left - dt)

        difficulty_elapsed = self.obstacles.elapsed
        cfg = self.settings.difficulty
        self.base_scroll_speed = min(
            cfg.max_scroll_speed,
            cfg.base_scroll_speed + difficulty_elapsed * cfg.speed_ramp_per_second,
        )
        self.current_speed = self.base_scroll_speed * self.powerups.speed_factor()

        self.background.update(dt, self.current_speed, self.reduced_motion)
        self.player.update(dt)

        player_hitbox = self.player.get_hitbox()
        player_center = pygame.Vector2(player_hitbox.center)

        self.obstacles.update(dt, self.current_speed)
        pickup_update = self.pickups.update(
            dt=dt,
            world_speed=self.current_speed,
            player_hitbox=player_hitbox,
            player_center=player_center,
            magnet_enabled=self.powerups.magnet_active(),
        )
        collected_powerups = self.powerups.update(dt, self.current_speed, player_hitbox)

        score_multiplier = self.powerups.score_multiplier()
        self.distance_score += self.current_speed * dt * self.settings.distance_score_rate * score_multiplier
        self.pickup_score += pickup_update.points * score_multiplier
        self.total_score = self.distance_score + self.pickup_score

        for pos in pickup_update.collected_positions:
            self.particles.emit_pickup(pos)
        if pickup_update.collected_count:
            self.sfx_pickup.play()

        for pos in collected_powerups:
            self.particles.emit_pickup(pos)
            self.sfx_powerup.play()

        collision = self.obstacles.first_collision(player_hitbox)
        if collision is not None:
            if self.powerups.consume_shield():
                self.obstacles.remove(collision)
                self._trigger_shake(7.0, 0.18)
                self.particles.emit_hit(pygame.Vector2(collision.rect.center))
            else:
                self.sfx_hit.play()
                self._trigger_shake(14.0, 0.28)
                self.particles.emit_hit(pygame.Vector2(player_hitbox.center))
                self._game_over()

        self.particles.update(dt)

    def _draw_world(self, target: pygame.Surface) -> None:
        self.background.draw(target)
        self.pickups.draw(target)
        self.powerups.draw(target)
        self.obstacles.draw(target)
        self.player.draw(target)
        self.particles.draw(target)
        if self.show_debug:
            self.player.draw_hitbox(target)

    def _render_playing_like_state(self, overlay: str | None = None) -> None:
        self.scene.fill((0, 0, 0))
        self._draw_world(self.scene)
        self.screen.fill((0, 0, 0))
        self.screen.blit(self.scene, self._shake_offset())

        self.ui.draw_hud(
            self.screen,
            score=self.total_score,
            high_score=max(self.high_score, self.total_score),
            streak=self.pickups.combo_streak,
            active_powerups=self.powerups.active_powerups(),
        )
        if overlay == STATE_PAUSED:
            self.ui.draw_pause(self.screen)
        elif overlay == STATE_GAME_OVER:
            self.ui.draw_game_over(self.screen, self.total_score, max(self.high_score, self.total_score), self.game_over_index)

    def _draw_non_playing_background(self) -> None:
        self.scene.fill((0, 0, 0))
        self.background.draw(self.scene)
        self.screen.blit(self.scene, (0, 0))

    def _draw(self) -> None:
        if self.state == STATE_PLAYING:
            self._render_playing_like_state()
        elif self.state == STATE_PAUSED:
            self._render_playing_like_state(overlay=STATE_PAUSED)
        elif self.state == STATE_GAME_OVER:
            self._render_playing_like_state(overlay=STATE_GAME_OVER)
        elif self.state == STATE_MENU:
            self._draw_non_playing_background()
            self.ui.draw_main_menu(
                self.screen,
                selected_index=self.menu_index,
                high_score=self.high_score,
                accessibility_enabled=self.reduced_motion,
            )
        elif self.state == STATE_HOW_TO:
            self._draw_non_playing_background()
            self.ui.draw_how_to_play(self.screen)

        if self.show_debug:
            self.ui.draw_debug_overlay(
                self.screen,
                fps=self.clock.get_fps(),
                speed=self.current_speed,
                spawn_interval=self.obstacles.current_spawn_interval,
                active_powerups=self.powerups.active_powerups(),
            )

    def run(self) -> None:
        """Run the main loop."""

        while self.running:
            dt = self.clock.tick(self.settings.fps) / 1000.0
            self._handle_events()

            if self.state == STATE_PLAYING:
                self._update_playing(dt)
            else:
                ambient_speed = self.settings.difficulty.base_scroll_speed * 0.22
                self.background.update(dt, ambient_speed, self.reduced_motion)
                self.shake_time_left = max(0.0, self.shake_time_left - dt)

            self._draw()
            pygame.display.flip()

        self._save_progress()
        pygame.quit()
