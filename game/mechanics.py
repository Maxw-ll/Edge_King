"""Per-mechanic handlers wired to the EventBus.

Each handler does one thing. New mechanics = new handler subscribing to the
same events; existing handlers do not need to change.
"""
from __future__ import annotations

from typing import Callable

from engine import events as evt
from engine.audio import audio
from engine.events import EventBus
from engine.tween import Animator
from game.level import LevelInstance
from game.player import Player
from game.tiles import Tile


# ---------- Movement ----------

class MovementHandler:
    """Translates input actions into player grid steps."""

    def __init__(self, player: Player, bus: EventBus) -> None:
        self.player = player
        self.bus = bus

    STEP_VOLUME_JITTER = 0.15

    def try_step(self, direction: str) -> None:
        """Synchronous step (no visual animation)."""
        prev = (self.player.col, self.player.row)
        self.player.step(direction)
        audio().play_effect("Step.wav", volume_jitter=self.STEP_VOLUME_JITTER)
        self.bus.publish(evt.PLAYER_MOVED,
                         direction=direction,
                         prev=prev,
                         current=(self.player.col, self.player.row))

    def try_step_animated(self, direction: str, animator: Animator,
                           on_complete: Callable[[], None] | None = None) -> None:
        """Animated step. Logical position updates immediately; visual lerps."""
        prev = (self.player.col, self.player.row)
        self.player.step_animated(direction, animator, on_complete=on_complete)
        audio().play_effect("Step.wav", volume_jitter=self.STEP_VOLUME_JITTER)
        self.bus.publish(evt.PLAYER_MOVED,
                         direction=direction,
                         prev=prev,
                         current=(self.player.col, self.player.row))


# ---------- Destruction ----------

class DestructionHandler:
    """Pops the topmost destructible tile from the *previous* cell when the player moves."""

    def __init__(self, instance_provider: Callable[[], LevelInstance], bus: EventBus) -> None:
        self._get_instance = instance_provider
        self.bus = bus
        self.tiles_destroyed = 0
        bus.subscribe(evt.PLAYER_MOVED, self._on_moved)
        bus.subscribe(evt.LEVEL_LOADED, self._on_level_loaded)

    def _on_level_loaded(self, **_: object) -> None:
        self.tiles_destroyed = 0

    def _on_moved(self, *, prev: tuple[int, int], **_: object) -> None:
        instance = self._get_instance()
        stack = instance.cells.get(prev)
        if not stack:
            return
        # Topmost destructible.
        for i in range(len(stack) - 1, -1, -1):
            tile = stack[i]
            if tile.spec.destructible:
                if tile.spec.counts_for_progress:
                    self.tiles_destroyed += 1
                tile.kill()
                stack.pop(i)
                if not stack:
                    instance.cells.pop(prev, None)
                self.bus.publish(evt.TILE_DESTROYED,
                                 col=prev[0], row=prev[1], spec=tile.spec)
                return


# ---------- Teleport ----------

class TeleportHandler:
    """Lands on a teleporter tile → swap to the surviving partner."""

    def __init__(self, instance_provider: Callable[[], LevelInstance],
                 destruction: "DestructionHandler", bus: EventBus) -> None:
        self._get_instance = instance_provider
        self.destruction = destruction
        self.bus = bus

    def maybe_teleport(self, player: Player) -> bool:
        instance = self._get_instance()
        cell = (player.col, player.row)
        stack = instance.cells.get(cell)
        if not stack:
            return False
        # Find a teleporter at the player's cell.
        teleporter: Tile | None = None
        for tile in stack:
            if tile.spec.is_teleporter and tile.alive():
                teleporter = tile
                break
        if teleporter is None:
            return False
        partner = next((t for t in instance.teleporters
                        if t is not teleporter and t.alive()), None)
        if partner is None:
            return False
        # Consume the teleporter we're standing on (destroy + count), jump.
        if teleporter.spec.counts_for_progress:
            self.destruction.tiles_destroyed += 1
        stack.remove(teleporter)
        teleporter.kill()
        if not stack:
            instance.cells.pop(cell, None)
        player.teleport_to(partner.col, partner.row)
        audio().play_effect("Teleport.wav")
        self.bus.publish(evt.PLAYER_TELEPORTED,
                         from_cell=cell,
                         to_cell=(partner.col, partner.row))
        return True


# ---------- Goal ----------

class GoalHandler:
    """Lands on a goal with all progress tiles destroyed → level completed."""

    def __init__(self, instance_provider: Callable[[], LevelInstance],
                 destruction: "DestructionHandler", bus: EventBus) -> None:
        self._get_instance = instance_provider
        self.destruction = destruction
        self.bus = bus

    def check(self, player: Player) -> bool:
        instance = self._get_instance()
        stack = instance.cells.get((player.col, player.row))
        if not stack or not any(t.spec.is_goal for t in stack):
            return False
        if self.destruction.tiles_destroyed < instance.total_progress_tiles:
            return False
        audio().play_effect("Win.wav")
        self.bus.publish(evt.LEVEL_COMPLETED)
        return True


# ---------- Death ----------

class DeathHandler:
    """Empty cell or kills_player tile under the player → death.

    Plays the death SFX and returns True; the scene is responsible for
    publishing PLAYER_DIED with full metadata (deaths, level_index).
    """

    def __init__(self, instance_provider: Callable[[], LevelInstance], bus: EventBus) -> None:
        self._get_instance = instance_provider
        self.bus = bus

    def check(self, player: Player) -> bool:
        instance = self._get_instance()
        stack = instance.cells.get((player.col, player.row))
        if not stack or any(t.spec.kills_player for t in stack):
            audio().play_effect("FX292.mp3")
            return True
        return False
