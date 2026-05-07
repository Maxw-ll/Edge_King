"""Easter egg trigger preservation.

Original condition: deaths == 7 AND level_index == 11 AND
current music track == 'Sentimental.wav'.
"""
import pygame

from engine.app import Game
from engine.audio import audio
from engine.events import EventBus
from game.easter_egg import EasterEgg, SECRET_TRIGGER_DEATHS, SECRET_TRIGGER_LEVEL


def _new_egg() -> tuple[EasterEgg, EventBus, list[dict]]:
    bus = EventBus()
    egg = EasterEgg(bus)
    fired: list[dict] = []
    bus.subscribe("easter_egg_fired", lambda **k: fired.append(k))
    return egg, bus, fired


def test_fires_with_exact_conditions():
    egg, bus, fired = _new_egg()
    audio().play_track("Sentimental.wav")
    bus.publish("player_died", deaths=SECRET_TRIGGER_DEATHS, level_index=SECRET_TRIGGER_LEVEL,
                cell=(0, 0))
    assert egg.state.triggered is True
    assert fired and fired[0]["level_file"] == "secret_mx.json"
    assert fired[0]["music"] == "Ressurections.wav"


def test_does_not_fire_on_wrong_track():
    egg, bus, _ = _new_egg()
    audio().play_track("Space.mp3")
    bus.publish("player_died", deaths=SECRET_TRIGGER_DEATHS,
                level_index=SECRET_TRIGGER_LEVEL, cell=(0, 0))
    assert egg.state.triggered is False


def test_does_not_fire_on_wrong_deaths():
    egg, bus, _ = _new_egg()
    audio().play_track("Sentimental.wav")
    bus.publish("player_died", deaths=6, level_index=SECRET_TRIGGER_LEVEL, cell=(0, 0))
    bus.publish("player_died", deaths=8, level_index=SECRET_TRIGGER_LEVEL, cell=(0, 0))
    assert egg.state.triggered is False


def test_does_not_fire_on_wrong_level():
    egg, bus, _ = _new_egg()
    audio().play_track("Sentimental.wav")
    bus.publish("player_died", deaths=SECRET_TRIGGER_DEATHS, level_index=10, cell=(0, 0))
    bus.publish("player_died", deaths=SECRET_TRIGGER_DEATHS, level_index=12, cell=(0, 0))
    assert egg.state.triggered is False
