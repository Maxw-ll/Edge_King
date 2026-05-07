"""Logical action mapping over raw pygame keys.

Game code asks `is_action(event, "MOVE_UP")` instead of comparing raw key
codes. Rebinding becomes a settings change, not a code change.
"""
from __future__ import annotations

import pygame

from engine import settings


class InputManager:
    def __init__(self, bindings: dict[str, tuple[int, ...]] | None = None) -> None:
        self._bindings: dict[str, tuple[int, ...]] = dict(bindings or settings.KEY_BINDINGS)
        self._reverse: dict[int, list[str]] = {}
        self._rebuild_reverse()

    def _rebuild_reverse(self) -> None:
        self._reverse.clear()
        for action, keys in self._bindings.items():
            for key in keys:
                self._reverse.setdefault(key, []).append(action)

    def bind(self, action: str, *keys: int) -> None:
        self._bindings[action] = keys
        self._rebuild_reverse()

    def actions_for_event(self, event: pygame.event.Event) -> list[str]:
        if event.type != pygame.KEYDOWN:
            return []
        return list(self._reverse.get(event.key, ()))

    def is_action(self, event: pygame.event.Event, action: str) -> bool:
        return action in self.actions_for_event(event)

    def is_pressed(self, action: str) -> bool:
        keys = pygame.key.get_pressed()
        return any(keys[k] for k in self._bindings.get(action, ()))


_default: InputManager | None = None


def input_manager() -> InputManager:
    global _default
    if _default is None:
        _default = InputManager()
    return _default
