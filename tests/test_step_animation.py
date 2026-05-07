"""Player step animation: visual lerps, logical updates immediately."""
import pygame

from engine.camera import DEFAULT_PROJECTION
from engine.tween import Animator
from game.player import STEP_DURATION_S, Player


def _player() -> Player:
    p = Player(DEFAULT_PROJECTION)
    p.place(2, 14)  # level-1 spawn
    return p


def test_logical_position_updates_immediately():
    p = _player()
    a = Animator()
    p.step_animated("RIGHT", a)  # K_RIGHT decreases row → row 13
    assert (p.col, p.row) == (2, 13)


def test_visual_position_lerps():
    p = _player()
    a = Animator()
    start_x, start_y = p.rect.x, p.rect.y
    p.step_animated("RIGHT", a)
    a.tick(STEP_DURATION_S / 2)
    # Mid-animation: visual position should be between start and end.
    end_x, end_y = p.projection.grid_to_screen(2, 13)
    assert min(start_x, end_x) <= p.rect.x <= max(start_x, end_x)
    assert p.is_animating is True


def test_animation_completes_at_target():
    p = _player()
    a = Animator()
    p.step_animated("RIGHT", a)
    a.tick(STEP_DURATION_S + 0.01)
    end_x, end_y = p.projection.grid_to_screen(2, 13)
    from game.constants import PLAYER_Y_OFFSET
    assert p.rect.x == end_x
    assert p.rect.y == end_y + PLAYER_Y_OFFSET
    assert p.is_animating is False


def test_on_complete_fires_once():
    p = _player()
    a = Animator()
    calls = []
    p.step_animated("RIGHT", a, on_complete=lambda: calls.append(1))
    a.tick(STEP_DURATION_S + 0.01)
    a.tick(0.1)
    assert calls == [1]


def test_place_cancels_in_flight_animation():
    p = _player()
    a = Animator()
    p.step_animated("RIGHT", a)
    assert p.is_animating
    p.place(0, 0)
    assert not p.is_animating
    assert (p.col, p.row) == (0, 0)
