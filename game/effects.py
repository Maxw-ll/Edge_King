"""Visual effect helpers (factories for the ParticleSystem, draw helpers).

Centralizes the look of tile destruction, level completion, teleport links,
etc. so subscribers across the codebase share the same visual language.
"""
from __future__ import annotations

import random

import pygame

from engine.camera import IsometricProjection
from engine.particles import Particle


# Palette per tile name. Roughly matches the sprite art tones.
_TILE_PALETTE: dict[str, tuple[int, int, int]] = {
    "white":  (220, 220, 220),
    "black":  (40, 40, 40),
    "blue":   (60, 120, 220),
    "red":    (220, 60, 60),
    "spawn":  (220, 220, 220),  # spawn looks like white visually
}


def palette_for(tile_name: str) -> tuple[int, int, int]:
    return _TILE_PALETTE.get(tile_name, (200, 200, 200))


def tile_destruction_burst(tile_name: str, screen_pos: tuple[int, int],
                            count: int = 6) -> list[Particle]:
    """Build particles for a small tile-destruction burst at screen_pos."""
    color = palette_for(tile_name)
    out: list[Particle] = []
    cx, cy = screen_pos
    for _ in range(count):
        angle = random.uniform(0, 6.2832)
        speed = random.uniform(60, 140)
        vx = speed * 0.7 * random.choice((-1, 1)) * abs(random.uniform(0.3, 1.0))
        vy = -random.uniform(60, 140)  # initial upward kick
        size = random.choice((3, 3, 4, 5))
        life = random.uniform(0.32, 0.5)
        out.append(Particle(
            x=float(cx), y=float(cy),
            vx=vx, vy=vy,
            color=color, size=size, life=life,
            gravity=600.0,
        ))
    return out


def goal_completion_burst(screen_pos: tuple[int, int],
                           count: int = 30) -> list[Particle]:
    """Big celebratory burst from the goal cell."""
    color_pool = [(220, 60, 60), (255, 120, 80), (255, 200, 100)]
    out: list[Particle] = []
    cx, cy = screen_pos
    for _ in range(count):
        speed = random.uniform(120, 280)
        angle = random.uniform(0, 6.2832)
        import math
        vx = math.cos(angle) * speed
        vy = math.sin(angle) * speed - random.uniform(40, 100)
        out.append(Particle(
            x=float(cx), y=float(cy),
            vx=vx, vy=vy,
            color=random.choice(color_pool),
            size=random.choice((3, 4, 5, 6)),
            life=random.uniform(0.6, 1.0),
            gravity=500.0,
        ))
    return out


# ---------- Tile flash ----------

class TileFlash:
    """A short-lived white-overlay flash at a fixed screen rect."""

    DEFAULT_DURATION = 0.08

    __slots__ = ("rect", "remaining", "duration")

    def __init__(self, rect: pygame.Rect, duration: float = DEFAULT_DURATION) -> None:
        self.rect = pygame.Rect(rect)
        self.remaining = duration
        self.duration = duration

    @property
    def alive(self) -> bool:
        return self.remaining > 0

    def update(self, dt: float) -> None:
        self.remaining = max(0.0, self.remaining - dt)

    def draw(self, surface: pygame.Surface) -> None:
        if not self.alive:
            return
        alpha = int(255 * (self.remaining / self.duration))
        layer = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        layer.fill((255, 255, 255, alpha))
        surface.blit(layer, self.rect.topleft)


class TileFlashSystem:
    def __init__(self) -> None:
        self._flashes: list[TileFlash] = []

    def emit(self, rect: pygame.Rect, duration: float = TileFlash.DEFAULT_DURATION) -> None:
        self._flashes.append(TileFlash(rect, duration))

    def update(self, dt: float) -> None:
        for f in self._flashes:
            f.update(dt)
        self._flashes = [f for f in self._flashes if f.alive]

    def draw(self, surface: pygame.Surface) -> None:
        for f in self._flashes:
            f.draw(surface)

    @property
    def count(self) -> int:
        return len(self._flashes)


# ---------- Full-screen overlays (vignettes, fades) ----------

class FullScreenOverlay:
    """A solid-color full-screen tween-driven overlay.

    Updated externally (the scene drives ``alpha`` from a tween). Drawn each
    frame at the current alpha; removed when alpha hits 0.
    """

    __slots__ = ("color", "alpha")

    def __init__(self, color: tuple[int, int, int]) -> None:
        self.color = color
        self.alpha = 0.0

    @property
    def visible(self) -> bool:
        return self.alpha > 0.5

    def draw(self, surface: pygame.Surface) -> None:
        if not self.visible:
            return
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        layer.fill((*self.color, max(0, min(255, int(self.alpha)))))
        surface.blit(layer, (0, 0))


# ---------- Teleporter link (Phase E preview, used here as helper) ----------

def draw_teleporter_link(surface: pygame.Surface,
                          alive_teleporters: list[pygame.sprite.Sprite],
                          color: tuple[int, int, int, int] = (90, 180, 255, 180)) -> None:
    """Draw a thin connecting line between two living teleporter tiles."""
    if len(alive_teleporters) < 2:
        return
    a, b = alive_teleporters[0], alive_teleporters[1]
    if not (a.alive() and b.alive()):
        return
    layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    pygame.draw.line(layer, color, a.rect.center, b.rect.center, 2)
    surface.blit(layer, (0, 0))
