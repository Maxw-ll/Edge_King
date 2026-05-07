"""Level dataclass + LevelLoader + spawning.

A level is metadata + an 18×15 grid of single-character tile codes. Each
cell can produce a stack of one or more sprites (see TILE_STACKS).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pygame

from engine import settings
from engine.camera import IsometricProjection, DEFAULT_PROJECTION
from game import constants
from game.player import Player
from game.tiles import Tile, TileSpec, TILE_STACKS, stack_for


@dataclass
class Level:
    name: str
    grid: list[str]
    music: str
    par_seconds: int = 0
    tutorial: str = ""
    easter_egg_id: str | None = None

    def cells(self):
        for row, line in enumerate(self.grid):
            for col, code in enumerate(line):
                yield col, row, code


@dataclass
class LevelInstance:
    """Runtime objects produced by spawning a Level."""
    level: Level
    cells: dict[tuple[int, int], list[Tile]] = field(default_factory=dict)
    teleporters: list[Tile] = field(default_factory=list)
    spawn_cell: tuple[int, int] = (0, 0)
    total_progress_tiles: int = 0
    object_group: pygame.sprite.Group = field(default_factory=pygame.sprite.Group)


def validate(level: Level) -> None:
    if len(level.grid) != constants.GRID_ROWS:
        raise ValueError(f"{level.name}: expected {constants.GRID_ROWS} rows, got {len(level.grid)}")
    spawns = goals = teleporters = 0
    for row, line in enumerate(level.grid):
        if len(line) != constants.GRID_COLS:
            raise ValueError(f"{level.name}: row {row} has {len(line)} cols, expected {constants.GRID_COLS}")
        for col, code in enumerate(line):
            if code not in TILE_STACKS:
                raise ValueError(f"{level.name}: unknown tile code {code!r} at ({col},{row})")
            for spec in TILE_STACKS[code]:
                if spec.is_spawn:
                    spawns += 1
                if spec.is_goal:
                    goals += 1
                if spec.is_teleporter:
                    teleporters += 1
    if spawns != 1:
        raise ValueError(f"{level.name}: expected exactly 1 spawn, found {spawns}")
    if level.easter_egg_id is None and goals < 1:
        raise ValueError(f"{level.name}: expected ≥1 goal, found {goals}")
    if teleporters % 2 != 0:
        raise ValueError(f"{level.name}: teleporter count must be even, found {teleporters}")


class LevelLoader:
    def __init__(self, levels_dir: Path = settings.LEVELS_DIR) -> None:
        self.levels_dir = Path(levels_dir)

    def load(self, filename: str) -> Level:
        path = self.levels_dir / filename
        with path.open("r", encoding="utf-8") as fh:
            data: dict[str, Any] = json.load(fh)
        level = Level(
            name=data.get("name", filename),
            grid=list(data["grid"]),
            music=data.get("music", "Space.mp3"),
            par_seconds=int(data.get("par_seconds", 0)),
            tutorial=data.get("tutorial", ""),
            easter_egg_id=data.get("easter_egg_id"),
        )
        validate(level)
        return level

    def load_manifest(self) -> list[str]:
        path = self.levels_dir / "_manifest.json"
        with path.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return list(data["levels"])


def spawn(level: Level, player: Player,
          projection: IsometricProjection = DEFAULT_PROJECTION) -> LevelInstance:
    """Materialize a Level into Tile sprites (stacks per cell) and place player."""
    instance = LevelInstance(level=level)
    for col, row, code in level.cells():
        specs = stack_for(code)
        if not specs:
            continue
        cell_stack: list[Tile] = []
        for spec in specs:
            tile = Tile(spec, col, row, projection, instance.object_group)
            cell_stack.append(tile)
            if spec.is_teleporter:
                instance.teleporters.append(tile)
            if spec.counts_for_progress:
                instance.total_progress_tiles += 1
            if spec.is_spawn:
                instance.spawn_cell = (col, row)
        instance.cells[(col, row)] = cell_stack
    player.place(*instance.spawn_cell)
    return instance
