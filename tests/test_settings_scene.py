"""SettingsScene: cycling resolutions, fullscreen toggle, persistence, back."""
import pygame

from engine import config, settings
from engine.app import Game
from game.scenes.menu_scene import MenuScene
from game.scenes.settings_scene import SettingsScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def _mb_down(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos})


def _open_settings(tmp_path, monkeypatch) -> tuple[Game, SettingsScene]:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    g = Game()
    g.push(MenuScene())
    s = SettingsScene()
    g.push(s)
    return g, s


def _btn(scene: SettingsScene, label: str):
    return next(b for b in scene._buttons if b.label == label or b.label.startswith(label))


def test_starts_with_current_size_displayed(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    assert g.display.size == (800, 600)


def test_right_arrow_cycles_to_next_preset(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    s.handle_event(_mb_down(_btn(s, "▶").rect.center))
    assert g.display.size == settings.RESOLUTION_PRESETS[1]


def test_left_arrow_cycles_to_previous_preset(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    s.handle_event(_mb_down(_btn(s, "◀").rect.center))
    # Wraps from index 0 to last.
    assert g.display.size == settings.RESOLUTION_PRESETS[-1]


def test_resolution_change_persists(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    s.handle_event(_mb_down(_btn(s, "▶").rect.center))
    saved = config.load(tmp_path / "edge_king" / "settings.json")
    assert saved.size == settings.RESOLUTION_PRESETS[1]


def test_fullscreen_toggle_flips_and_persists(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    assert g.display.fullscreen is False
    s.handle_event(_mb_down(_btn(s, "Tela cheia").rect.center))
    assert g.display.fullscreen is True
    saved = config.load(tmp_path / "edge_king" / "settings.json")
    assert saved.fullscreen is True


def test_voltar_pops_back_to_caller(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    s.handle_event(_mb_down(_btn(s, "Voltar").rect.center))
    assert isinstance(g.scenes.current, MenuScene)


def test_escape_pops_back(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    s.handle_event(_kd(pygame.K_ESCAPE))
    assert isinstance(g.scenes.current, MenuScene)


def test_keyboard_left_right_cycle_resolution(tmp_path, monkeypatch):
    g, s = _open_settings(tmp_path, monkeypatch)
    s.handle_event(_kd(pygame.K_RIGHT))
    assert g.display.size == settings.RESOLUTION_PRESETS[1]
    s.handle_event(_kd(pygame.K_LEFT))
    assert g.display.size == settings.RESOLUTION_PRESETS[0]


def test_settings_reachable_from_menu(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    g = Game()
    m = MenuScene()
    g.push(m)
    cfg_btn = next(b for b in m._buttons if b.label == "Configurações")
    m.handle_event(_mb_down(cfg_btn.rect.center))
    assert isinstance(g.scenes.current, SettingsScene)
