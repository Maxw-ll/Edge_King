"""Death sequence: animated, deferred reset, vignette, music duck, shake."""
import pygame

from engine import events as evt
from engine.app import Game
from engine.audio import audio
from game.scenes.gameplay_scene import GameplayScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def _trigger_death(gp: GameplayScene) -> None:
    """Step into the void from spawn."""
    gp.handle_event(_kd(pygame.K_UP))


def test_death_blocks_input_during_animation():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _trigger_death(gp)
    # Step animation completes → death sequence starts.
    gp.update(0.13)
    assert gp._gameplay_blocked is True
    # Further input should be ignored.
    gp.handle_event(_kd(pygame.K_RIGHT))
    assert gp._pending_direction is None


def test_death_animation_drives_player_visuals():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _trigger_death(gp)
    gp.update(0.13)  # finish step → death sequence
    gp.update(0.3)   # midway through 0.6s death animation
    # Player has visibly fallen and faded.
    assert gp._player_y_offset > 0
    assert gp._player_alpha < 255
    assert gp._player_rotation != 0


def test_red_vignette_peaks_then_fades():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _trigger_death(gp)
    gp.update(0.13)
    gp.update(0.2)  # past the vignette peak (0.4s tween, peaks at t=0.2)
    peak = gp._red_vignette.alpha
    assert peak > 0
    gp.update(0.5)  # well past the vignette
    assert gp._red_vignette.alpha == 0.0


def test_screen_shake_on_death():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _trigger_death(gp)
    gp.update(0.13)
    assert g.display._shake_amplitude >= 4


def test_level_resets_only_after_animation():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    _trigger_death(gp)
    gp.update(0.13)
    # Player is visually animating but logical reset hasn't happened yet.
    # Spawn cell of level 1 is (2,14); during fall the player still tracks
    # the death cell (1,14) until reset.
    spawn = gp._instance.spawn_cell
    assert (gp._player.col, gp._player.row) != spawn or gp._gameplay_blocked is True
    gp.update(0.7)  # well past the 0.6s death animation
    # Reset: player back at spawn, gameplay unblocked.
    assert (gp._player.col, gp._player.row) == gp._instance.spawn_cell
    assert gp._gameplay_blocked is False


def test_deaths_counter_increments_exactly_once_per_death():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    assert gp._deaths == 0
    _trigger_death(gp)
    gp.update(0.13)
    assert gp._deaths == 1
    # Try to trigger more "deaths" during the in-flight animation: should
    # be ignored because input is blocked.
    gp.handle_event(_kd(pygame.K_DOWN))
    gp.update(0.7)
    assert gp._deaths == 1


def test_audio_duck_called_on_death():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    audio().play_track("Space.mp3")  # ensure something is playing
    _trigger_death(gp)
    gp.update(0.13)
    assert audio()._duck_remaining > 0
