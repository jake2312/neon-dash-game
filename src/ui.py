"""UI rendering for menus, HUD, and debug overlay."""

from __future__ import annotations

import pygame

from .utils import format_score


class UIManager:
    """Draw all game UI states."""

    def __init__(self, screen_size: tuple[int, int]) -> None:
        self.screen_width, self.screen_height = screen_size
        self.title_font = pygame.font.Font(None, 86)
        self.heading_font = pygame.font.Font(None, 56)
        self.menu_font = pygame.font.Font(None, 40)
        self.body_font = pygame.font.Font(None, 30)
        self.small_font = pygame.font.Font(None, 24)

    def _draw_center(
        self,
        surface: pygame.Surface,
        text: str,
        font: pygame.font.Font,
        color: tuple[int, int, int],
        y: int,
    ) -> None:
        label = font.render(text, True, color)
        rect = label.get_rect(center=(self.screen_width // 2, y))
        surface.blit(label, rect)

    def draw_main_menu(
        self,
        surface: pygame.Surface,
        selected_index: int,
        high_score: float,
        accessibility_enabled: bool,
    ) -> None:
        """Main menu with start/how-to/accessibility/quit options."""

        self._draw_center(surface, "NEON DASH", self.title_font, (145, 255, 255), 130)
        self._draw_center(surface, "Slide & Surge", self.heading_font, (255, 170, 95), 190)
        self._draw_center(
            surface,
            f"High Score: {format_score(high_score)}",
            self.body_font,
            (205, 230, 255),
            250,
        )

        options = [
            "Start",
            "How To Play",
            f"Accessibility: {'Reduced Motion + Shake' if accessibility_enabled else 'Standard'}",
            "Quit",
        ]
        start_y = 340
        for idx, text in enumerate(options):
            color = (255, 255, 255) if idx == selected_index else (160, 200, 240)
            prefix = ">" if idx == selected_index else " "
            label = self.menu_font.render(f"{prefix} {text}", True, color)
            rect = label.get_rect(center=(self.screen_width // 2, start_y + idx * 52))
            surface.blit(label, rect)

        self._draw_center(
            surface,
            "Arrow Keys / W,S to navigate, Enter to select, F3 for debug",
            self.small_font,
            (130, 170, 215),
            self.screen_height - 44,
        )

    def draw_how_to_play(self, surface: pygame.Surface) -> None:
        """How-to-play guide screen."""

        self._draw_center(surface, "How To Play", self.heading_font, (255, 235, 190), 120)
        lines = [
            "Run forever, dodge obstacles, and collect energy orbs.",
            "Jump: SPACE / W / UP",
            "Slide (hold): S / DOWN",
            "Pause: ESC",
            "Powerups: Shield, Slow Time, x2 Score, Magnet",
            "Shield blocks one hit. Slow Time lowers speed briefly.",
            "x2 doubles score gains. Magnet pulls nearby orbs to you.",
            "Press ESC or ENTER to return.",
        ]
        start_y = 210
        for idx, text in enumerate(lines):
            self._draw_center(surface, text, self.body_font, (200, 225, 255), start_y + idx * 44)

    def draw_hud(
        self,
        surface: pygame.Surface,
        score: float,
        high_score: float,
        streak: int,
        active_powerups: list[str],
    ) -> None:
        """In-game HUD."""

        score_label = self.menu_font.render(f"Score: {format_score(score)}", True, (245, 255, 255))
        high_label = self.small_font.render(f"Best: {format_score(high_score)}", True, (170, 205, 240))
        streak_label = self.small_font.render(f"Streak: x{max(1, streak)}", True, (255, 225, 120))
        surface.blit(score_label, (24, 16))
        surface.blit(high_label, (26, 56))
        surface.blit(streak_label, (26, 80))

        if active_powerups:
            text = " | ".join(active_powerups)
            label = self.small_font.render(text, True, (255, 200, 240))
            rect = label.get_rect(topright=(self.screen_width - 24, 20))
            surface.blit(label, rect)

    def draw_pause(self, surface: pygame.Surface) -> None:
        """Pause overlay."""

        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((6, 10, 28, 165))
        surface.blit(overlay, (0, 0))
        self._draw_center(surface, "PAUSED", self.heading_font, (250, 250, 250), self.screen_height // 2 - 20)
        self._draw_center(
            surface,
            "Press ESC to resume",
            self.body_font,
            (200, 225, 255),
            self.screen_height // 2 + 36,
        )

    def draw_game_over(self, surface: pygame.Surface, score: float, high_score: float, selected_index: int) -> None:
        """Game over panel and options."""

        overlay = pygame.Surface((self.screen_width, self.screen_height), pygame.SRCALPHA)
        overlay.fill((10, 8, 22, 170))
        surface.blit(overlay, (0, 0))

        self._draw_center(surface, "GAME OVER", self.heading_font, (255, 120, 120), 180)
        self._draw_center(
            surface,
            f"Score: {format_score(score)}",
            self.menu_font,
            (235, 245, 255),
            250,
        )
        self._draw_center(
            surface,
            f"High Score: {format_score(high_score)}",
            self.body_font,
            (180, 215, 255),
            290,
        )

        options = ["Restart", "Main Menu", "Quit"]
        for idx, option in enumerate(options):
            color = (255, 255, 255) if idx == selected_index else (165, 195, 230)
            label = self.menu_font.render(f"{'> ' if idx == selected_index else '  '}{option}", True, color)
            rect = label.get_rect(center=(self.screen_width // 2, 370 + idx * 54))
            surface.blit(label, rect)

    def draw_debug_overlay(
        self,
        surface: pygame.Surface,
        fps: float,
        speed: float,
        spawn_interval: float,
        active_powerups: list[str],
    ) -> None:
        """Developer/debug info panel."""

        lines = [
            f"FPS: {fps:.1f}",
            f"Speed: {speed:.1f}",
            f"Spawn Interval: {spawn_interval:.2f}s",
            "Powerups: " + (", ".join(active_powerups) if active_powerups else "None"),
        ]
        width = 370
        height = 24 + len(lines) * 22
        panel = pygame.Surface((width, height), pygame.SRCALPHA)
        panel.fill((10, 14, 34, 190))
        surface.blit(panel, (16, 116))

        for idx, line in enumerate(lines):
            label = self.small_font.render(line, True, (190, 230, 255))
            surface.blit(label, (26, 128 + idx * 22))
