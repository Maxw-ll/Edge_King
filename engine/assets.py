"""Cached asset loading for images, sounds, and fonts."""
from __future__ import annotations

from pathlib import Path

import pygame

from engine import settings


class AssetManager:
    def __init__(self) -> None:
        self._images: dict[str, pygame.Surface] = {}
        self._scaled: dict[tuple[str, int, int], pygame.Surface] = {}
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._fonts: dict[tuple[str, int, bool, bool], pygame.font.Font] = {}

    def image(self, path: str | Path) -> pygame.Surface:
        key = str(path)
        if key not in self._images:
            self._images[key] = pygame.image.load(key).convert_alpha()
        return self._images[key]

    def scaled_image(self, path: str | Path, size: tuple[int, int]) -> pygame.Surface:
        key = (str(path), size[0], size[1])
        if key not in self._scaled:
            self._scaled[key] = pygame.transform.scale(self.image(path), size)
        return self._scaled[key]

    def sprite(self, name: str) -> pygame.Surface:
        return self.image(settings.SPRITES_DIR / name)

    def sound(self, path: str | Path) -> pygame.mixer.Sound:
        key = str(path)
        if key not in self._sounds:
            self._sounds[key] = pygame.mixer.Sound(key)
        return self._sounds[key]

    def effect(self, name: str) -> pygame.mixer.Sound:
        return self.sound(settings.EFFECTS_DIR / name)

    def font(self, name: str, size: int, bold: bool = False, italic: bool = False) -> pygame.font.Font:
        key = (name, size, bold, italic)
        if key not in self._fonts:
            self._fonts[key] = pygame.font.SysFont(name, size, bold, italic)
        return self._fonts[key]


_default: AssetManager | None = None


def assets() -> AssetManager:
    global _default
    if _default is None:
        _default = AssetManager()
    return _default
