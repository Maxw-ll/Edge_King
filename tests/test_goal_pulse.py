"""Goal pulse activates when the player can finish; burst fires on completion."""
import pygame

from engine import events as evt
from engine.app import Game
from game.scenes.gameplay_scene import GameplayScene


def test_pulse_inactive_initially():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.update(0.05)
    assert gp._goal_pulse_active is False


def test_pulse_active_when_threshold_met():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    # Force the threshold by setting tiles_destroyed manually.
    assert gp._destruction is not None
    gp._destruction.tiles_destroyed = gp._instance.total_progress_tiles
    gp.update(0.05)
    assert gp._goal_pulse_active is True


def test_pulse_phase_advances_over_time():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp._destruction.tiles_destroyed = gp._instance.total_progress_tiles
    gp.update(0.1)
    p1 = gp._goal_pulse_phase
    gp.update(0.2)
    assert gp._goal_pulse_phase != p1


def test_completion_burst_emits_particles():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    before = gp._particles.count
    g.bus.publish(evt.LEVEL_COMPLETED)
    assert gp._particles.count - before >= 20


def test_completion_triggers_slow_mo():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    g.bus.publish(evt.LEVEL_COMPLETED)
    assert g.fps == 30
    assert g._fps_override_remaining > 0


def test_completion_triggers_screen_shake():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    g.bus.publish(evt.LEVEL_COMPLETED)
    assert g.display._shake_amplitude >= 5
