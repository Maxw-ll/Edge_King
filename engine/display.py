"""DisplayManager: logical surface + letterboxed scaling to the actual window.

The game always renders to a fixed-size off-screen surface (the "logical
surface"). At the end of each frame, that surface is scaled — preserving
aspect ratio, letterboxed if needed — to the user's chosen window size.
This lets every scene/HUD position stay in fixed 800×600 coordinates while
the user picks any resolution or fullscreen mode.

Mouse events arriving in screen-space are translated into logical-space at
the engine entry point so scene click hit-tests just work.

A small screen-shake API decays a random offset applied to the blit position
during ``present()``.
"""
from __future__ import annotations

import random
import time

import pygame

from engine import settings


class DisplayManager:
    LOGICAL_SIZE: tuple[int, int] = (800, 600)

    def __init__(self, size: tuple[int, int] | None = None,
                 fullscreen: bool = False) -> None:
        self.logical_surface: pygame.Surface = pygame.Surface(self.LOGICAL_SIZE)
        self._size: tuple[int, int] = size or self.LOGICAL_SIZE
        self._fullscreen: bool = fullscreen
        self.window: pygame.Surface = self._set_mode()
        self._blit_rect: pygame.Rect = self._compute_blit_rect()
        # Screen-shake state.
        self._shake_amplitude: float = 0.0
        self._shake_remaining: float = 0.0
        self._shake_total: float = 0.0
        self._last_present_time: float = time.monotonic()

    # ---------- Mode management ----------

    def _set_mode(self) -> pygame.Surface:
        flags = pygame.FULLSCREEN if self._fullscreen else 0
        return pygame.display.set_mode(self._size, flags)

    def set_mode(self, size: tuple[int, int], fullscreen: bool) -> None:
        self._size = size
        self._fullscreen = fullscreen
        self.window = self._set_mode()
        self._blit_rect = self._compute_blit_rect()

    def toggle_fullscreen(self) -> None:
        self.set_mode(self._size, not self._fullscreen)

    @property
    def size(self) -> tuple[int, int]:
        return self._size

    @property
    def fullscreen(self) -> bool:
        return self._fullscreen

    @property
    def blit_rect(self) -> pygame.Rect:
        return self._blit_rect

    # ---------- Letterbox math ----------

    def _compute_blit_rect(self) -> pygame.Rect:
        win_w, win_h = self.window.get_size()
        log_w, log_h = self.LOGICAL_SIZE
        scale = min(win_w / log_w, win_h / log_h)
        out_w = int(log_w * scale)
        out_h = int(log_h * scale)
        x = (win_w - out_w) // 2
        y = (win_h - out_h) // 2
        return pygame.Rect(x, y, out_w, out_h)

    def screen_to_logical(self, pos: tuple[int, int]) -> tuple[int, int]:
        """Inverse of the letterbox transform.

        Points outside the letterboxed area clamp to the edge so a click on a
        black bar lands on the closest logical pixel rather than off-canvas.
        """
        sx, sy = pos
        rect = self._blit_rect
        log_w, log_h = self.LOGICAL_SIZE
        # Avoid div-by-zero if the window is degenerate.
        rw = max(rect.width, 1)
        rh = max(rect.height, 1)
        lx = (sx - rect.x) * log_w / rw
        ly = (sy - rect.y) * log_h / rh
        lx = max(0, min(log_w - 1, lx))
        ly = max(0, min(log_h - 1, ly))
        return int(lx), int(ly)

    # ---------- Event translation ----------

    _MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN,
                     pygame.MOUSEBUTTONUP)

    def translate_event(self, event: pygame.event.Event) -> pygame.event.Event:
        if event.type not in self._MOUSE_EVENTS:
            return event
        if not hasattr(event, "pos"):
            return event
        new_pos = self.screen_to_logical(event.pos)
        new_dict = dict(event.dict)
        new_dict["pos"] = new_pos
        return pygame.event.Event(event.type, new_dict)

    # ---------- Screen shake ----------

    def add_shake(self, amplitude_px: float, duration: float) -> None:
        """Layer a random-jitter shake on top of the present blit.

        New calls take the larger of the existing remaining time/amplitude
        — so a small ongoing shake can be upgraded by a louder event.
        """
        if amplitude_px <= 0 or duration <= 0:
            return
        self._shake_amplitude = max(self._shake_amplitude, float(amplitude_px))
        self._shake_remaining = max(self._shake_remaining, float(duration))
        self._shake_total = max(self._shake_total, float(duration))

    def _shake_offset(self) -> tuple[int, int]:
        if self._shake_remaining <= 0 or self._shake_amplitude <= 0:
            return 0, 0
        # Linear decay of amplitude over remaining lifetime.
        decay = self._shake_remaining / self._shake_total if self._shake_total > 0 else 0.0
        amp = self._shake_amplitude * decay
        return (int(random.uniform(-amp, amp)),
                int(random.uniform(-amp, amp)))

    def _advance_shake(self) -> None:
        now = time.monotonic()
        dt = max(0.0, now - self._last_present_time)
        self._last_present_time = now
        if self._shake_remaining > 0:
            self._shake_remaining = max(0.0, self._shake_remaining - dt)
            if self._shake_remaining == 0:
                self._shake_amplitude = 0.0
                self._shake_total = 0.0

    # ---------- Frame end ----------

    def present(self) -> None:
        self._advance_shake()
        self.window.fill((0, 0, 0))
        ox, oy = self._shake_offset()
        topleft = (self._blit_rect.x + ox, self._blit_rect.y + oy)
        if self._blit_rect.size == self.LOGICAL_SIZE:
            self.window.blit(self.logical_surface, topleft)
        else:
            scaled = pygame.transform.scale(self.logical_surface,
                                            self._blit_rect.size)
            self.window.blit(scaled, topleft)
        pygame.display.update()
