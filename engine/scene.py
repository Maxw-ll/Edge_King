"""Scene base class + SceneManager (push/pop/replace).

Replaces the magic-int return protocol that the original menu/game/credits
flow used to communicate transitions.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import pygame

if TYPE_CHECKING:
    from engine.app import Game


class Scene(ABC):
    #: A transparent scene lets the scene below it remain visible (drawn first)
    #: and keeps it in memory across the push/pop. Use for modal overlays like
    #: a pause menu or a confirmation dialog.
    transparent: bool = False

    def __init__(self) -> None:
        self.game: "Game" | None = None

    def on_enter(self) -> None:
        """Called when the scene becomes active."""

    def on_exit(self) -> None:
        """Called when the scene is removed or covered."""

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        ...

    @abstractmethod
    def update(self, dt: float) -> None:
        ...

    @abstractmethod
    def draw(self, surface: pygame.Surface) -> None:
        ...


class SceneManager:
    def __init__(self) -> None:
        self._stack: list[Scene] = []

    @property
    def current(self) -> Scene | None:
        return self._stack[-1] if self._stack else None

    @property
    def is_empty(self) -> bool:
        return not self._stack

    def push(self, scene: Scene) -> None:
        # If we're pushing a transparent overlay, the underlying scene stays
        # "alive" so its state survives until the overlay pops.
        if self._stack and not scene.transparent:
            self._stack[-1].on_exit()
        self._stack.append(scene)
        scene.on_enter()

    def pop(self) -> Scene | None:
        if not self._stack:
            return None
        leaving = self._stack.pop()
        leaving.on_exit()
        # Only re-enter the scene below if the leaving scene was opaque (i.e.
        # the below scene had previously been hidden via on_exit).
        if self._stack and not leaving.transparent:
            self._stack[-1].on_enter()
        return leaving

    def visible_stack(self) -> list[Scene]:
        """Scenes to draw, bottom-to-top.

        Returns the slice from the lowest non-transparent scene up to the top.
        Equivalent to ``[current]`` when the top scene is opaque.
        """
        if not self._stack:
            return []
        # Find the lowest index from which all remaining scenes need drawing.
        lowest = len(self._stack) - 1
        while lowest > 0 and self._stack[lowest].transparent:
            lowest -= 1
        return list(self._stack[lowest:])

    def replace(self, scene: Scene) -> None:
        if self._stack:
            leaving = self._stack.pop()
            leaving.on_exit()
        self._stack.append(scene)
        scene.on_enter()

    def clear(self) -> None:
        while self._stack:
            self._stack.pop().on_exit()
