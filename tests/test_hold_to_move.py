"""Hold-to-move: while an arrow is held, moves repeat at HOLD_REPEAT_INTERVAL."""
from unittest.mock import patch

import pygame

from engine import events as evt
from engine.app import Game
from game.player import STEP_DURATION_S
from game.scenes.gameplay_scene import GameplayScene, HOLD_REPEAT_INTERVAL


def test_held_direction_auto_repeats():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    moves: list[str] = []
    g.bus.subscribe(evt.PLAYER_MOVED, lambda **k: moves.append(k.get("direction", "")))
    def fake_is_pressed(action):
        return action == "MOVE_RIGHT"
    with patch.object(gp._input, "is_pressed", side_effect=fake_is_pressed):
        # 3 seconds of held key. Each cycle is one step (~0.12s) + cooldown
        # (~0.22s) ≈ 0.34s. So we expect ~8–10 moves total even with deaths
        # resetting the player along the way.
        for _ in range(60):
            gp.update(0.05)
    assert len(moves) >= 3, f"got only {len(moves)} moves in 3s with held key"


def test_release_stops_repeat():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    moves: list[str] = []
    g.bus.subscribe(evt.PLAYER_MOVED, lambda **k: moves.append(k.get("direction", "")))
    held = {"value": True}
    def fake_is_pressed(action):
        return held["value"] and action == "MOVE_RIGHT"
    with patch.object(gp._input, "is_pressed", side_effect=fake_is_pressed):
        for _ in range(10):
            gp.update(0.05)
        moves_at_release = len(moves)
        held["value"] = False
        for _ in range(20):
            gp.update(0.05)
    # After release, allow at most one in-flight move to complete past release.
    assert len(moves) - moves_at_release <= 1
