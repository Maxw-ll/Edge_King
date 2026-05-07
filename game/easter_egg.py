"""Hidden trigger from the original game.

Condition (preserved 1:1 from the original ``main.game_edge`` body):
    deaths == 7 AND level_index == 11 AND current_track == 'Sentimental.wav'

When fired, the secret level loads, the music swaps to ``Ressurections.wav``,
and the HUD displays "Legal ver você por aqui!" until the secret level is
left.
"""
from __future__ import annotations

from dataclasses import dataclass

from engine import events as evt
from engine.audio import audio
from engine.events import EventBus

SECRET_LEVEL_FILE = "secret_mx.json"
SECRET_TRIGGER_LEVEL = 11
SECRET_TRIGGER_DEATHS = 7
SECRET_TRIGGER_TRACK = "Sentimental.wav"
SECRET_TRACK = "Ressurections.wav"


@dataclass
class EasterEggState:
    triggered: bool = False
    showing_message: bool = False


class EasterEgg:
    """Subscribes to PLAYER_DIED and decides if the secret should fire."""

    def __init__(self, bus: EventBus) -> None:
        self.bus = bus
        self.state = EasterEggState()
        bus.subscribe(evt.PLAYER_DIED, self._on_died)
        bus.subscribe(evt.LEVEL_LOADED, self._on_level_loaded)

    def _on_level_loaded(self, *, level, **_: object) -> None:
        # Show the secret message whenever the loaded level is the secret one.
        self.state.showing_message = (getattr(level, "easter_egg_id", None) == "mx")

    def _on_died(self, *, deaths: int, level_index: int, **_: object) -> None:
        if self.state.triggered:
            return
        track = audio().current_track
        if (deaths == SECRET_TRIGGER_DEATHS
                and level_index == SECRET_TRIGGER_LEVEL
                and track == SECRET_TRIGGER_TRACK):
            self.state.triggered = True
            self.bus.publish("easter_egg_fired",
                             level_file=SECRET_LEVEL_FILE,
                             music=SECRET_TRACK)
