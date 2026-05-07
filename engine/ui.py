"""Small UI primitives: clickable button.

Engine-level so multiple scenes (menu, pause, future settings) can share
the same widget without duplicating code.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import pygame


WHITE = (255, 255, 255)
DIM = (160, 160, 160)
HOVER_BG = (90, 90, 200, 220)
NORMAL_BG = (30, 30, 30, 180)
DISABLED_BG = (40, 40, 40, 130)


@dataclass
class Button:
    label: str
    rect: pygame.Rect
    on_click: Callable[[], None]
    enabled: bool = True
    hovered: bool = False
    focused: bool = False

    def hit_test(self, pos: tuple[int, int]) -> bool:
        return self.enabled and self.rect.collidepoint(pos)

    def draw(self, surface: pygame.Surface, font: pygame.font.Font) -> None:
        if not self.enabled:
            bg, fg = DISABLED_BG, DIM
        elif self.focused or self.hovered:
            bg, fg = HOVER_BG, WHITE
        else:
            bg, fg = NORMAL_BG, (220, 220, 220)
        layer = pygame.Surface(self.rect.size, pygame.SRCALPHA)
        layer.fill(bg)
        if self.focused and self.enabled:
            pygame.draw.rect(layer, WHITE, layer.get_rect(), width=2)
        surface.blit(layer, self.rect.topleft)
        text = font.render(self.label, True, fg)
        surface.blit(text, text.get_rect(center=self.rect.center))


def navigate_focus(buttons: list[Button], current: int, delta: int) -> int:
    """Cycle focus among buttons, skipping disabled ones."""
    if not buttons:
        return current
    n = len(buttons)
    buttons[current].focused = False
    new = current
    for _ in range(n):
        new = (new + delta) % n
        if buttons[new].enabled:
            break
    buttons[new].focused = True
    return new
