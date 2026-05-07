"""Isometric grid <-> screen projection.

The constants 405/22/11/90 (and the player y-offset of -9 vs the tile y of
the same grid cell) lived hardcoded in two places in the original. They
live here only.
"""
from __future__ import annotations

from dataclasses import dataclass

# Direction tuples: (dcol, drow) in grid space.
#
# Mapped to the legacy arrow-key deltas in the original game:
#   UP:    cube.x -= 22, cube.y -= 11  → (dcol=-1, drow= 0)
#   DOWN:  cube.x += 22, cube.y += 11  → (dcol=+1, drow= 0)
#   LEFT:  cube.x -= 22, cube.y += 11  → (dcol= 0, drow=+1)
#   RIGHT: cube.x += 22, cube.y -= 11  → (dcol= 0, drow=-1)
DIRECTIONS: dict[str, tuple[int, int]] = {
    "UP":    (-1, 0),
    "DOWN":  (1,  0),
    "LEFT":  (0,  1),
    "RIGHT": (0, -1),
}


@dataclass(frozen=True)
class IsometricProjection:
    """Maps grid (col, row) to a screen rect top-left.

    The original code used `405 + 22*x - 22*y, 90 + 11*x + 11*y` where x was
    column and y was row. Same convention preserved here: positive col goes
    right-and-down on screen, positive row goes left-and-down.
    """

    origin_x: int = 405
    origin_y: int = 90
    half_w: int = 22
    half_h: int = 11

    def grid_to_screen(self, col: int, row: int) -> tuple[int, int]:
        sx = self.origin_x + self.half_w * col - self.half_w * row
        sy = self.origin_y + self.half_h * col + self.half_h * row
        return sx, sy

    def step_screen_offset(self, direction: str) -> tuple[int, int]:
        dcol, drow = DIRECTIONS[direction]
        dx = self.half_w * dcol - self.half_w * drow
        dy = self.half_h * dcol + self.half_h * drow
        return dx, dy


DEFAULT_PROJECTION = IsometricProjection()
