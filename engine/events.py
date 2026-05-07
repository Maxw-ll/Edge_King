"""Lightweight in-process pub-sub.

Decouples gameplay producers (tile destroyed, player died) from consumers
(HUD, easter egg, audio). Subscribers register a callable per event name.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

Handler = Callable[..., None]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> None:
        self._subscribers[event].append(handler)

    def unsubscribe(self, event: str, handler: Handler) -> None:
        if handler in self._subscribers.get(event, ()):
            self._subscribers[event].remove(handler)

    def publish(self, event: str, **payload: Any) -> None:
        for handler in list(self._subscribers.get(event, ())):
            handler(**payload)

    def clear(self) -> None:
        self._subscribers.clear()


# Event names used across the game (string constants kept here as the contract).
TILE_DESTROYED = "tile_destroyed"
PLAYER_MOVED = "player_moved"
PLAYER_DIED = "player_died"
PLAYER_TELEPORTED = "player_teleported"
LEVEL_LOADED = "level_loaded"
LEVEL_COMPLETED = "level_completed"
GAME_COMPLETED = "game_completed"
MUSIC_CHANGED = "music_changed"
