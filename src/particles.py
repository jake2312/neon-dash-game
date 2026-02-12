"""Lightweight particle effects."""

from __future__ import annotations

import random
from dataclasses import dataclass

import pygame


@dataclass(slots=True)
class Particle:
    """Single particle used by pickup/hit bursts."""

    pos: pygame.Vector2
    vel: pygame.Vector2
    radius: float
    color: tuple[int, int, int]
    life: float
    total_life: float

    def update(self, dt: float) -> None:
        self.life -= dt
        if self.life <= 0:
            return
        self.pos += self.vel * dt
        self.vel *= 0.97
        self.radius *= 0.99

    @property
    def alive(self) -> bool:
        return self.life > 0 and self.radius > 0.4


class ParticleSystem:
    """Container for transient particles."""

    def __init__(self) -> None:
        self._particles: list[Particle] = []

    def clear(self) -> None:
        self._particles.clear()

    def emit_pickup(self, position: pygame.Vector2) -> None:
        for _ in range(12):
            speed = random.uniform(90.0, 260.0)
            angle = random.uniform(0.0, 360.0)
            velocity = pygame.Vector2(1, 0).rotate(angle) * speed
            particle = Particle(
                pos=position.copy(),
                vel=velocity,
                radius=random.uniform(2.0, 4.5),
                color=random.choice(((120, 255, 240), (255, 255, 120), (100, 220, 255))),
                life=random.uniform(0.22, 0.45),
                total_life=0.45,
            )
            self._particles.append(particle)

    def emit_hit(self, position: pygame.Vector2) -> None:
        for _ in range(18):
            speed = random.uniform(180.0, 360.0)
            angle = random.uniform(-120.0, 120.0)
            velocity = pygame.Vector2(1, 0).rotate(angle) * speed
            particle = Particle(
                pos=position.copy(),
                vel=velocity,
                radius=random.uniform(2.5, 5.0),
                color=random.choice(((255, 90, 120), (255, 140, 80), (255, 200, 90))),
                life=random.uniform(0.25, 0.55),
                total_life=0.55,
            )
            self._particles.append(particle)

    def update(self, dt: float) -> None:
        if not self._particles:
            return
        for particle in self._particles:
            particle.update(dt)
        self._particles = [particle for particle in self._particles if particle.alive]

    def draw(self, surface: pygame.Surface, offset: tuple[int, int] = (0, 0)) -> None:
        if not self._particles:
            return
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        ox, oy = offset
        for particle in self._particles:
            life_ratio = max(0.0, particle.life / particle.total_life)
            alpha = int(255 * life_ratio)
            color = (*particle.color, alpha)
            pygame.draw.circle(
                layer,
                color,
                (int(particle.pos.x) + ox, int(particle.pos.y) + oy),
                int(max(1.0, particle.radius)),
            )
        surface.blit(layer, (0, 0))
