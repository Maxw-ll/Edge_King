"""Pause overlay: freezes gameplay, resume/quit/back-to-menu actions."""
import pygame

from engine.app import Game
from engine.scene import Scene, SceneManager
from game.scenes.gameplay_scene import GameplayScene
from game.scenes.menu_scene import MenuScene
from game.scenes.pause_scene import PauseScene


def _kd(key: int) -> pygame.event.Event:
    return pygame.event.Event(pygame.KEYDOWN, {"key": key, "mod": 0, "unicode": "", "scancode": 0})


def _mb_down(pos: tuple[int, int]) -> pygame.event.Event:
    return pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"button": 1, "pos": pos})


# ---------- Engine-level: transparent overlay support ----------

class _OpaqueScene(Scene):
    def __init__(self): super().__init__(); self.entered = 0; self.exited = 0
    def on_enter(self): self.entered += 1
    def on_exit(self): self.exited += 1
    def handle_event(self, e): pass
    def update(self, dt): pass
    def draw(self, s): pass


class _TransparentScene(Scene):
    transparent = True
    def __init__(self): super().__init__()
    def handle_event(self, e): pass
    def update(self, dt): pass
    def draw(self, s): pass


def test_transparent_push_does_not_exit_underlying():
    sm = SceneManager()
    bottom = _OpaqueScene()
    sm.push(bottom)
    assert (bottom.entered, bottom.exited) == (1, 0)
    sm.push(_TransparentScene())
    assert (bottom.entered, bottom.exited) == (1, 0)
    sm.pop()
    # Bottom should still be entered exactly once — no re-enter on pop.
    assert (bottom.entered, bottom.exited) == (1, 0)


def test_visible_stack_includes_underlying_when_top_is_transparent():
    sm = SceneManager()
    bottom = _OpaqueScene()
    overlay = _TransparentScene()
    sm.push(bottom); sm.push(overlay)
    visible = sm.visible_stack()
    assert visible == [bottom, overlay]


def test_visible_stack_when_top_is_opaque():
    sm = SceneManager()
    a = _OpaqueScene(); b = _OpaqueScene()
    sm.push(a); sm.push(b)
    assert sm.visible_stack() == [b]


# ---------- PauseScene wiring ----------

def test_escape_pushes_pause_overlay():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.handle_event(_kd(pygame.K_ESCAPE))
    assert isinstance(g.scenes.current, PauseScene)
    # Gameplay scene survives underneath
    assert g.scenes.visible_stack()[0] is gp


def test_pause_freezes_gameplay_timer():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    # Tick gameplay forward a bit
    gp.update(0.5)
    elapsed_before = gp._elapsed
    gp.handle_event(_kd(pygame.K_ESCAPE))
    pause = g.scenes.current
    # Pause's update is the only thing called now (per Game.run); pause does
    # nothing in update(). Simulate a few frames passing.
    for _ in range(10):
        pause.update(0.1)
    # GameplayScene._elapsed should be unchanged: confirm by reading directly.
    assert gp._elapsed == elapsed_before


def test_resume_pops_pause_and_keeps_gameplay():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.handle_event(_kd(pygame.K_ESCAPE))
    pause = g.scenes.current
    assert isinstance(pause, PauseScene)
    pause.handle_event(_kd(pygame.K_ESCAPE))
    assert g.scenes.current is gp
    # Gameplay state intact
    assert gp._level_index == 1


def test_resume_via_continuar_button():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.handle_event(_kd(pygame.K_ESCAPE))
    pause = g.scenes.current
    pause.handle_event(_mb_down(pause._buttons[0].rect.center))
    assert g.scenes.current is gp


def test_back_to_menu_replaces_gameplay_with_menu(tmp_path, monkeypatch):
    from engine.transitions import FadeTransition
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.handle_event(_kd(pygame.K_ESCAPE))
    pause = g.scenes.current
    btn = next(b for b in pause._buttons if b.label == "Voltar ao menu")
    pause.handle_event(_mb_down(btn.rect.center))
    # Drain any in-flight fade transitions.
    for _ in range(20):
        if not isinstance(g.scenes.current, FadeTransition):
            break
        g.scenes.current.update(1.0)
    assert isinstance(g.scenes.current, MenuScene)


def test_quit_button_quits_from_pause():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    g._running = True
    gp.handle_event(_kd(pygame.K_ESCAPE))
    pause = g.scenes.current
    btn = next(b for b in pause._buttons if b.label == "Sair")
    pause.handle_event(_mb_down(btn.rect.center))
    assert g._running is False


def test_pause_keyboard_navigation_and_enter_resumes():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    gp.handle_event(_kd(pygame.K_ESCAPE))
    pause = g.scenes.current
    assert pause._focus == 0  # Continuar focused by default
    pause.handle_event(_kd(pygame.K_RETURN))
    assert g.scenes.current is gp


def test_pause_does_not_reset_gameplay_state():
    from game.player import STEP_DURATION_S
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    # Walk a few steps; advance the step animation between presses.
    for k in [pygame.K_RIGHT, pygame.K_RIGHT]:
        gp.handle_event(_kd(k))
        gp.update(STEP_DURATION_S + 0.01)
    tiles_destroyed = gp._destruction.tiles_destroyed
    player_pos = (gp._player.col, gp._player.row)
    # Pause and resume.
    gp.handle_event(_kd(pygame.K_ESCAPE))
    g.scenes.current.handle_event(_kd(pygame.K_ESCAPE))
    assert gp._destruction.tiles_destroyed == tiles_destroyed
    assert (gp._player.col, gp._player.row) == player_pos
