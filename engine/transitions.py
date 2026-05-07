"""Scene transition primitives — currently just full-screen fade.

The FadeTransition is a transparent overlay scene that draws a solid color
rectangle whose alpha animates from start to end over a duration, then pops
itself. Used to fade between scenes (menu↔gameplay↔credits) or to flash a
vignette over the whole frame (e.g. red on death).
"""
from __future__ import annotations

from typing import Callable

import pygame

from engine import settings
from engine.scene import Scene
from engine.tween import Animator, ease_in_out_quad


class FadeTransition(Scene):
    transparent = True

    def __init__(self, duration: float = 0.25,
                 color: tuple[int, int, int] = (0, 0, 0),
                 start_alpha: int = 0, end_alpha: int = 255,
                 on_complete: Callable[[], None] | None = None) -> None:
        super().__init__()
        self.duration = duration
        self.color = color
        self.start_alpha = start_alpha
        self.end_alpha = end_alpha
        self._on_complete_cb = on_complete
        self._alpha = float(start_alpha)
        self._animator = Animator()

    def on_enter(self) -> None:
        self._alpha = float(self.start_alpha)

        def update(t: float) -> None:
            self._alpha = self.start_alpha + (self.end_alpha - self.start_alpha) * t

        def done() -> None:
            cb = self._on_complete_cb
            if self.game is not None:
                self.game.scenes.pop()
            if cb is not None:
                cb()

        self._animator.tween(self.duration, update, on_complete=done,
                             easing=ease_in_out_quad)

    def handle_event(self, event: pygame.event.Event) -> None:
        # Swallow events during transitions so accidental clicks don't fire.
        pass

    def update(self, dt: float) -> None:
        self._animator.tick(dt)

    def draw(self, surface: pygame.Surface) -> None:
        a = max(0, min(255, int(self._alpha)))
        if a == 0:
            return
        layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        layer.fill((*self.color, a))
        surface.blit(layer, (0, 0))
