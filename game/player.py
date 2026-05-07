"""Player entity: a sprite with a grid position projected onto the screen.

The logical position (col, row) updates immediately on input. The visual
position lerps between previous and target screen coords so the move feels
smooth. Tests that read col/row keep working unchanged.
"""
from __future__ import annotations

from typing import Callable

import pygame

from engine.assets import assets
from engine.camera import IsometricProjection
from engine.tween import Animator, ease_out_cubic
from game import constants

STEP_DURATION_S = 0.12


class Player(pygame.sprite.Sprite):
    SPRITE_NAME = "red_cube.png"

    def __init__(self, projection: IsometricProjection,
                 *groups: pygame.sprite.Group) -> None:
        super().__init__(*groups)
        self.projection = projection
        self.image = assets().sprite(self.SPRITE_NAME)
        self.rect: pygame.Rect = self.image.get_rect()
        self.col: int = 0
        self.row: int = 0
        # Visual position (sub-pixel) — what the engine actually draws at.
        self._visual_x: float = 0.0
        self._visual_y: float = 0.0
        self._animating: bool = False
        self._anim_from: tuple[float, float] = (0.0, 0.0)
        self._anim_to: tuple[float, float] = (0.0, 0.0)

    # ---------- Logical placement ----------

    def _screen_pos(self, col: int, row: int) -> tuple[float, float]:
        x, y = self.projection.grid_to_screen(col, row)
        return float(x), float(y + constants.PLAYER_Y_OFFSET)

    def place(self, col: int, row: int) -> None:
        """Snap logical and visual position. Cancels any in-flight animation."""
        self.col = col
        self.row = row
        x, y = self._screen_pos(col, row)
        self._visual_x = x
        self._visual_y = y
        self.rect.x = int(x)
        self.rect.y = int(y)
        self._animating = False

    @property
    def is_animating(self) -> bool:
        return self._animating

    # ---------- Animated step ----------

    def step_animated(self, direction: str, animator: Animator,
                      on_complete: Callable[[], None] | None = None,
                      duration: float = STEP_DURATION_S) -> None:
        from engine.camera import DIRECTIONS
        dcol, drow = DIRECTIONS[direction]
        # Update logical state immediately so collisions/destruction read
        # the post-step cell during the animation.
        new_col = self.col + dcol
        new_row = self.row + drow
        start = (self._visual_x, self._visual_y)
        end = self._screen_pos(new_col, new_row)
        self.col = new_col
        self.row = new_row
        self._anim_from = start
        self._anim_to = end
        self._animating = True

        def update(t: float) -> None:
            self._visual_x = start[0] + (end[0] - start[0]) * t
            self._visual_y = start[1] + (end[1] - start[1]) * t
            self.rect.x = int(self._visual_x)
            self.rect.y = int(self._visual_y)

        def done() -> None:
            self._visual_x = end[0]
            self._visual_y = end[1]
            self.rect.x = int(end[0])
            self.rect.y = int(end[1])
            self._animating = False
            if on_complete is not None:
                on_complete()

        animator.tween(duration, update, on_complete=done, easing=ease_out_cubic)

    # ---------- Compatibility shims ----------

    def step(self, direction: str) -> None:
        """Synchronous step (used in tests / non-animated contexts)."""
        from engine.camera import DIRECTIONS
        dcol, drow = DIRECTIONS[direction]
        self.place(self.col + dcol, self.row + drow)

    def teleport_to(self, col: int, row: int) -> None:
        self.place(col, row)
