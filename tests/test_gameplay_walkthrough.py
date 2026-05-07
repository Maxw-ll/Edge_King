"""End-to-end smoke: walk level 1 and verify advance to level 2.

Steps are animated; tests advance the animator between key presses by
ticking enough dt to finish a step.
"""
import pygame

from engine.app import Game
from game.player import STEP_DURATION_S
from game.scenes.gameplay_scene import GameplayScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def _step(gp: GameplayScene, key: int) -> None:
    """Press an arrow and advance time enough to complete the step animation."""
    gp.handle_event(_kd(key))
    # Tick a hair beyond the step duration to flush the on_complete callback.
    gp.update(STEP_DURATION_S + 0.01)


def test_level_one_completes_via_correct_path():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    moves = [pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_RIGHT,
             pygame.K_DOWN,
             pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_RIGHT,
             pygame.K_UP,
             pygame.K_RIGHT, pygame.K_RIGHT, pygame.K_RIGHT]
    for k in moves:
        _step(gp, k)
    assert gp._level_index == 2
    assert gp._deaths == 0


def test_step_into_void_dies_and_restarts():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _step(gp, pygame.K_UP)
    # Death detection is immediate; reset deferred until after the death animation.
    assert gp._deaths == 1
    gp.update(0.7)  # past the 0.6s death sequence
    assert (gp._player.col, gp._player.row) == gp._instance.spawn_cell
