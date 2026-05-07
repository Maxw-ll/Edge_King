"""Tiny particle system.

Particles are simple colored squares with linear motion + gravity, fading out
over their lifetime. Designed to be cheap and feel pleasant for small bursts
(tile destruction, level completion). Not a fancy GPU system.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pygame


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, int, int]
    size: int
    life: float
    age: float = 0.0
    gravity: float = 700.0  # px/s²

    @property
    def alive(self) -> bool:
        return self.age < self.life

    @property
    def alpha(self) -> int:
        if self.life <= 0:
            return 0
        return int(255 * max(0.0, 1.0 - self.age / self.life))

    def update(self, dt: float) -> None:
        self.age += dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt


ParticleFactory = Callable[[], Particle]


class ParticleSystem:
    def __init__(self) -> None:
        self._particles: list[Particle] = []

    @property
    def count(self) -> int:
        return len(self._particles)

    def emit(self, particle: Particle) -> None:
        self._particles.append(particle)

    def emit_burst(self, count: int, factory: ParticleFactory) -> None:
        for _ in range(count):
            self._particles.append(factory())

    def update(self, dt: float) -> None:
        for p in self._particles:
            p.update(dt)
        self._particles = [p for p in self._particles if p.alive]

    def draw(self, surface: pygame.Surface) -> None:
        for p in self._particles:
            alpha = p.alpha
            if alpha <= 0 or p.size <= 0:
                continue
            tile = pygame.Surface((p.size, p.size), pygame.SRCALPHA)
            tile.fill((*p.color, alpha))
            surface.blit(tile, (int(p.x - p.size / 2), int(p.y - p.size / 2)))

    def clear(self) -> None:
        self._particles.clear()
