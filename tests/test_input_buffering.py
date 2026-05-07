"""Input buffering: a press during an in-flight step queues, then drains."""
import pygame

from engine.app import Game
from game.player import STEP_DURATION_S
from game.scenes.gameplay_scene import GameplayScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def test_buffered_press_fires_after_animation():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    # First press starts a step from spawn (2,14) → (2,13).
    gp.handle_event(_kd(pygame.K_RIGHT))
    assert gp._player.is_animating is True
    # Second press during animation — should buffer.
    gp.handle_event(_kd(pygame.K_RIGHT))
    assert gp._pending_direction == "RIGHT"
    # Advance past first step → buffered drains and starts second step.
    gp.update(STEP_DURATION_S + 0.01)
    # Now mid-second-step: logical at (2,12), visual still animating.
    assert (gp._player.col, gp._player.row) == (2, 12)
    # Finish second step.
    gp.update(STEP_DURATION_S + 0.01)
    assert gp._player.is_animating is False
    assert (gp._player.col, gp._player.row) == (2, 12)


def test_only_latest_buffered_direction_wins():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.handle_event(_kd(pygame.K_RIGHT))   # start step
    gp.handle_event(_kd(pygame.K_DOWN))    # buffer
    gp.handle_event(_kd(pygame.K_RIGHT))   # overwrite buffer
    assert gp._pending_direction == "RIGHT"


def test_buffer_does_not_drain_into_new_level():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    # Step UP from spawn → void → death → (deferred) level reset.
    gp.handle_event(_kd(pygame.K_UP))
    # Buffer a direction during the step animation.
    gp.handle_event(_kd(pygame.K_DOWN))
    gp.update(STEP_DURATION_S + 0.01)  # finish step → death sequence starts
    # The death sequence cleared the buffer.
    assert gp._pending_direction is None
    gp.update(0.7)  # past the death animation → level reset
    # After reset, player is back at spawn, no buffered move applied.
    assert (gp._player.col, gp._player.row) == gp._instance.spawn_cell
    assert gp._pending_direction is None
