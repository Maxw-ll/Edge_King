"""Window, FPS, asset roots, and default key bindings.

The single source of truth for engine-level configuration. Game code reads
from here instead of redefining the same constants per module.
"""
from __future__ import annotations

import os
from pathlib import Path

import pygame

PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent

#: The fixed-size canvas every scene draws onto. The actual OS window may be
#: any of RESOLUTION_PRESETS (or fullscreen) and is scaled+letterboxed at
#: present-time by engine.display.DisplayManager.
LOGICAL_SIZE: tuple[int, int] = (800, 600)

WINDOW_WIDTH: int = LOGICAL_SIZE[0]
WINDOW_HEIGHT: int = LOGICAL_SIZE[1]
WINDOW_SIZE: tuple[int, int] = LOGICAL_SIZE
WINDOW_TITLE: str = "Edge King"
FPS: int = 60

RESOLUTION_PRESETS: list[tuple[int, int]] = [
    (800, 600),    # 4:3 native (the logical resolution)
    (1024, 768),   # 4:3 larger
    (1280, 720),   # 720p 16:9
    (1600, 900),   # 16:9
    (1920, 1080),  # 1080p 16:9
]

ASSETS_DIR: Path = PROJECT_ROOT / "assets"
SPRITES_DIR: Path = ASSETS_DIR / "sprites"
EFFECTS_DIR: Path = ASSETS_DIR / "sounds" / "effects"
MUSIC_DIR: Path = ASSETS_DIR / "sounds" / "music"
LEVELS_DIR: Path = PROJECT_ROOT / "levels"

DEFAULT_FONT: str = "Impact"
HUD_FONT_SIZE: int = 31

KEY_BINDINGS: dict[str, tuple[int, ...]] = {
    "MOVE_UP": (pygame.K_UP,),
    "MOVE_DOWN": (pygame.K_DOWN,),
    "MOVE_LEFT": (pygame.K_LEFT,),
    "MOVE_RIGHT": (pygame.K_RIGHT,),
    "CONFIRM": (pygame.K_SPACE, pygame.K_RETURN),
    "MUSIC_NEXT": (pygame.K_l,),
    "MUSIC_PREV": (pygame.K_k,),
    "MUSIC_TOGGLE": (pygame.K_p,),
}


def asset(*parts: str) -> str:
    return os.path.join(str(ASSETS_DIR), *parts)
