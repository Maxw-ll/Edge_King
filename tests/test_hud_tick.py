"""HUD counter tick: scale animates only when value changes."""
import pygame

from game.hud import HUD, TICK_DURATION


def _draw(hud: HUD, deaths: int, tiles: int) -> None:
    surf = pygame.Surface((800, 600))
    hud.draw(surf, elapsed_seconds=0.0, deaths=deaths, level_index=1,
             tiles_destroyed=tiles, tiles_total=10)


def test_tick_does_not_fire_on_first_render():
    hud = HUD()
    _draw(hud, deaths=0, tiles=0)
    assert hud._deaths_tick_remaining == 0
    assert hud._tiles_tick_remaining == 0


def test_deaths_change_starts_tick():
    hud = HUD()
    _draw(hud, deaths=0, tiles=0)
    _draw(hud, deaths=1, tiles=0)
    assert hud._deaths_tick_remaining == TICK_DURATION


def test_tiles_change_starts_tick():
    hud = HUD()
    _draw(hud, deaths=0, tiles=0)
    _draw(hud, deaths=0, tiles=1)
    assert hud._tiles_tick_remaining == TICK_DURATION


def test_tick_decays_via_update():
    hud = HUD()
    _draw(hud, deaths=0, tiles=0)
    _draw(hud, deaths=1, tiles=0)
    hud.update(TICK_DURATION / 2)
    assert 0 < hud._deaths_tick_remaining < TICK_DURATION


def test_tick_clears_after_full_duration():
    hud = HUD()
    _draw(hud, deaths=0, tiles=0)
    _draw(hud, deaths=1, tiles=0)
    hud.update(TICK_DURATION + 0.05)
    assert hud._deaths_tick_remaining == 0
