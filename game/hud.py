"""HUD: timer, deaths/level, tiles destroyed, music help line.

Counter values briefly scale up when they change to draw the eye. Static
labels are cached.
"""
from __future__ import annotations

import pygame

from engine import settings
from engine.assets import assets
from game import constants

MEDAL_GLYPH: dict[str, str] = {"gold": "★", "silver": "☆", "bronze": "·"}
HUD_BEST_POS = (50, 50)

# Counter "tick" animation: when the value changes, scale up to this multiplier
# then settle back to 1.0 over this duration.
TICK_SCALE_PEAK = 1.30
TICK_DURATION = 0.20


class HUD:
    def __init__(self) -> None:
        self._font = assets().font(settings.DEFAULT_FONT, settings.HUD_FONT_SIZE)
        self._music_label = self._font.render(constants.HUD_MUSIC_TEXT, True, constants.WHITE)
        self._deaths_label = self._font.render(constants.HUD_DEATHS_LABEL_TEXT, True, constants.WHITE)
        self._tiles_label = self._font.render(constants.HUD_TILES_LABEL_TEXT, True, constants.WHITE)
        self._secret_message = self._font.render(constants.SECRET_MESSAGE_TEXT, True, constants.WHITE)
        # Counter animation state.
        self._prev_deaths: int | None = None
        self._prev_tiles_destroyed: int | None = None
        self._deaths_tick_remaining: float = 0.0
        self._tiles_tick_remaining: float = 0.0

    def update(self, dt: float) -> None:
        self._deaths_tick_remaining = max(0.0, self._deaths_tick_remaining - dt)
        self._tiles_tick_remaining = max(0.0, self._tiles_tick_remaining - dt)

    def _tick_scale(self, remaining: float) -> float:
        if remaining <= 0:
            return 1.0
        # Triangular: 1 → peak at half → 1.
        progress = 1.0 - (remaining / TICK_DURATION)
        v = 1.0 - abs(2 * progress - 1.0)
        return 1.0 + (TICK_SCALE_PEAK - 1.0) * v

    def _scaled(self, surf: pygame.Surface, scale: float) -> pygame.Surface:
        if scale == 1.0:
            return surf
        w = max(1, int(surf.get_width() * scale))
        h = max(1, int(surf.get_height() * scale))
        return pygame.transform.scale(surf, (w, h))

    def draw(self, surface: pygame.Surface, *,
             elapsed_seconds: float,
             deaths: int,
             level_index: int,
             tiles_destroyed: int,
             tiles_total: int,
             show_secret_message: bool = False,
             best_time_seconds: float | None = None,
             best_medal: str | None = None) -> None:
        # Detect changes → start tick animations.
        if self._prev_deaths is not None and deaths != self._prev_deaths:
            self._deaths_tick_remaining = TICK_DURATION
        self._prev_deaths = deaths
        if self._prev_tiles_destroyed is not None and tiles_destroyed != self._prev_tiles_destroyed:
            self._tiles_tick_remaining = TICK_DURATION
        self._prev_tiles_destroyed = tiles_destroyed

        hours, rem = divmod(elapsed_seconds, 3600)
        minutes, seconds = divmod(rem, 60)
        timer_text = self._font.render(
            f"{int(hours)}:{int(minutes)}:{seconds:.2f}", True, constants.WHITE)
        deaths_text = self._font.render(
            f"{deaths}/{level_index}", True, constants.WHITE)
        tiles_text = self._font.render(
            f"{tiles_destroyed}/{tiles_total}", True, constants.WHITE)

        deaths_scale = self._tick_scale(self._deaths_tick_remaining)
        tiles_scale = self._tick_scale(self._tiles_tick_remaining)

        surface.blit(timer_text, constants.HUD_TIMER_POS)
        surface.blit(self._deaths_label, constants.HUD_DEATHS_LABEL_POS)
        scaled_deaths = self._scaled(deaths_text, deaths_scale)
        surface.blit(scaled_deaths,
                     scaled_deaths.get_rect(center=(
                         constants.HUD_DEATHS_VALUE_POS[0]
                         + deaths_text.get_width() // 2,
                         constants.HUD_DEATHS_VALUE_POS[1]
                         + deaths_text.get_height() // 2)))
        surface.blit(self._tiles_label, constants.HUD_TILES_LABEL_POS)
        scaled_tiles = self._scaled(tiles_text, tiles_scale)
        surface.blit(scaled_tiles,
                     scaled_tiles.get_rect(center=(
                         constants.HUD_TILES_VALUE_POS[0]
                         + tiles_text.get_width() // 2,
                         constants.HUD_TILES_VALUE_POS[1]
                         + tiles_text.get_height() // 2)))
        surface.blit(self._music_label, constants.HUD_MUSIC_POS)
        if show_secret_message:
            surface.blit(self._secret_message, constants.HUD_SECRET_MESSAGE_POS)
        if best_time_seconds is not None:
            medal = MEDAL_GLYPH.get(best_medal or "", "")
            label = f"Recorde: {best_time_seconds:.2f}s {medal}".rstrip()
            surface.blit(self._font.render(label, True, constants.WHITE), HUD_BEST_POS)
