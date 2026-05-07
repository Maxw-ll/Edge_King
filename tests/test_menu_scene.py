"""MenuScene: 3 buttons, keyboard + mouse navigation, Continue gating."""
import json
from dataclasses import dataclass

import pygame

from engine.app import Game
from engine.save import SaveStore
from game.progression import Profile
from game.scenes.gameplay_scene import GameplayScene
from game.scenes.menu_scene import MenuScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def _mb_down(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos})


def _drain_transitions(g) -> None:
    """Advance time until any in-flight FadeTransition is gone."""
    from engine.transitions import FadeTransition
    for _ in range(20):
        if not isinstance(g.scenes.current, FadeTransition):
            return
        g.scenes.current.update(1.0)


def _menu_with_save(tmp_path, monkeypatch, profile: Profile | None = None) -> tuple[Game, MenuScene]:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    if profile is not None:
        store = SaveStore(tmp_path / "edge_king" / "save.json")
        store.save(profile.to_dict())
    g = Game()
    m = MenuScene()
    g.push(m)
    return g, m


def test_four_buttons_present(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch)
    labels = [b.label for b in m._buttons]
    assert labels == ["Jogar", "Continuar", "Configurações", "Sair"]


def test_continue_disabled_with_no_save(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch)
    assert m._buttons[0].enabled is True   # Jogar
    assert m._buttons[1].enabled is False  # Continuar (no save)
    assert m._buttons[2].enabled is True   # Configurações
    assert m._buttons[3].enabled is True   # Sair


def test_continue_disabled_when_last_level_is_one(tmp_path, monkeypatch):
    profile = Profile(last_level_index=1)
    g, m = _menu_with_save(tmp_path, monkeypatch, profile)
    assert m._buttons[1].enabled is False


def test_continue_enabled_when_progress_exists(tmp_path, monkeypatch):
    profile = Profile(last_level_index=5)
    g, m = _menu_with_save(tmp_path, monkeypatch, profile)
    assert m._buttons[1].enabled is True


def test_play_button_starts_at_level_one(tmp_path, monkeypatch):
    profile = Profile(last_level_index=12)
    g, m = _menu_with_save(tmp_path, monkeypatch, profile)
    m.handle_event(_mb_down(m._buttons[0].rect.center))
    _drain_transitions(g)
    assert isinstance(g.scenes.current, GameplayScene)
    assert g.scenes.current._level_index == 1


def test_continue_button_starts_at_last_level(tmp_path, monkeypatch):
    profile = Profile(last_level_index=12)
    g, m = _menu_with_save(tmp_path, monkeypatch, profile)
    m.handle_event(_mb_down(m._buttons[1].rect.center))
    _drain_transitions(g)
    assert isinstance(g.scenes.current, GameplayScene)
    assert g.scenes.current._level_index == 12


def test_quit_button_quits(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch)
    g._running = True  # simulate the loop running
    m.handle_event(_mb_down(m._buttons[3].rect.center))
    assert g._running is False


def test_keyboard_navigation_skips_disabled(tmp_path, monkeypatch):
    # Profile with no Continue → focus must skip from Jogar to Configurações.
    g, m = _menu_with_save(tmp_path, monkeypatch)  # no save
    assert m._focus == 0  # Jogar
    m.handle_event(_kd(pygame.K_DOWN))
    assert m._focus == 2  # skipped Continuar (disabled), landed on Configurações


def test_keyboard_navigation_wraps(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch, Profile(last_level_index=3))
    assert m._focus == 0
    m.handle_event(_kd(pygame.K_UP))
    assert m._focus == 3  # wrapped to last
    m.handle_event(_kd(pygame.K_DOWN))
    assert m._focus == 0  # wrapped back


def test_enter_activates_focused_button(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch, Profile(last_level_index=7))
    m.handle_event(_kd(pygame.K_DOWN))   # focus → Continuar
    m.handle_event(_kd(pygame.K_RETURN)) # activate
    _drain_transitions(g)
    assert isinstance(g.scenes.current, GameplayScene)
    assert g.scenes.current._level_index == 7


def test_escape_quits(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch)
    g._running = True
    m.handle_event(_kd(pygame.K_ESCAPE))
    assert g._running is False


def test_clicking_disabled_button_does_nothing(tmp_path, monkeypatch):
    g, m = _menu_with_save(tmp_path, monkeypatch)  # Continuar disabled
    m.handle_event(_mb_down(m._buttons[1].rect.center))
    assert isinstance(g.scenes.current, MenuScene)
