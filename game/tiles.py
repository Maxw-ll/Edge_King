"""Tile base class + TILE_REGISTRY (composite, stack-aware).

A grid cell can contain a *stack* of tiles, drawn bottom-to-top. The original
game's tile code ``'2'`` placed a black tile on top of a white tile; the
player had to step off twice — first destroying the black, then the white.
Other codes produce single-element stacks.

Adding a new tile type = one entry in TILE_REGISTRY (and its sprite asset).
"""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from engine.assets import assets
from engine.camera import IsometricProjection


@dataclass(frozen=True)
class TileSpec:
    code: str
    sprite: str
    name: str
    destructible: bool = False
    is_goal: bool = False
    is_teleporter: bool = False
    kills_player: bool = False
    counts_for_progress: bool = False
    is_spawn: bool = False


# Single specs reused inside stacks.
WHITE = TileSpec(code="1", sprite="white_floor.png", name="white",
                 destructible=True, counts_for_progress=True)
BLACK = TileSpec(code="2", sprite="black_floor.png", name="black",
                 destructible=True)
BLUE = TileSpec(code="3", sprite="blue_floor.png", name="blue",
                destructible=True, is_teleporter=True, counts_for_progress=True)
RED = TileSpec(code="4", sprite="red_floor.png", name="red", is_goal=True)
SPAWN = TileSpec(code="5", sprite="white_floor.png", name="spawn",
                 destructible=True, counts_for_progress=True, is_spawn=True)


# Bottom-to-top stack per cell code. '0' is void.
TILE_STACKS: dict[str, tuple[TileSpec, ...]] = {
    "0": (),
    "1": (WHITE,),
    "2": (WHITE, BLACK),  # white on bottom, black on top — destroyed first
    "3": (BLUE,),
    "4": (RED,),
    "5": (SPAWN,),
}


def stack_for(code: str) -> tuple[TileSpec, ...]:
    if code not in TILE_STACKS:
        raise KeyError(f"Unknown tile code: {code!r}")
    return TILE_STACKS[code]


class Tile(pygame.sprite.Sprite):
    """A single placed tile sprite, with grid position and spec metadata."""

    def __init__(self, spec: TileSpec, col: int, row: int,
                 projection: IsometricProjection,
                 *groups: pygame.sprite.Group) -> None:
        super().__init__(*groups)
        self.spec = spec
        self.col = col
        self.row = row
        self.image = assets().sprite(spec.sprite)
        self.rect = self.image.get_rect()
        x, y = projection.grid_to_screen(col, row)
        self.rect.x = x
        self.rect.y = y


def cell_has_goal(stack: list[Tile]) -> bool:
    return any(t.spec.is_goal for t in stack)


def cell_has_teleporter(stack: list[Tile]) -> bool:
    return any(t.spec.is_teleporter for t in stack)


def cell_kills_player(stack: list[Tile]) -> bool:
    return any(t.spec.kills_player for t in stack)
