"""Tile destruction emits particles + flash + shake via the EventBus."""
import pygame

from engine import events as evt
from engine.app import Game
from game.player import STEP_DURATION_S
from game.scenes.gameplay_scene import GameplayScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def _step(gp: GameplayScene, key: int) -> None:
    gp.handle_event(_kd(key))
    gp.update(STEP_DURATION_S + 0.01)


def test_tile_destruction_emits_particles():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    assert gp._particles.count == 0
    _step(gp, pygame.K_RIGHT)  # destroys spawn tile (counts as white burst)
    assert gp._particles.count >= 4  # default burst is 6


def test_tile_destruction_emits_flash():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    assert gp._tile_flashes.count == 0
    # PLAYER_MOVED → TILE_DESTROYED fires synchronously inside handle_event,
    # so the flash is registered before any update() decays it.
    gp.handle_event(_kd(pygame.K_RIGHT))
    assert gp._tile_flashes.count == 1


def test_tile_destruction_adds_screen_shake():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    assert g.display._shake_remaining == 0
    _step(gp, pygame.K_RIGHT)
    assert g.display._shake_remaining > 0
    assert g.display._shake_amplitude > 0


def test_particles_decay_over_time():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _step(gp, pygame.K_RIGHT)
    initial = gp._particles.count
    # Particles have 0.32–0.5s life; advance well past that.
    gp.update(1.0)
    assert gp._particles.count < initial
    gp.update(1.0)
    assert gp._particles.count == 0


def test_burst_color_matches_tile_palette():
    from game.effects import palette_for, tile_destruction_burst
    burst = tile_destruction_burst("blue", (400, 300))
    assert all(p.color == palette_for("blue") for p in burst)
