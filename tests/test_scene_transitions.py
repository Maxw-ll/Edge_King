"""transition_replace: fade-out → swap → fade-in."""
import pygame

from engine.app import Game
from engine.scene import Scene
from engine.transitions import FadeTransition


class _SimpleScene(Scene):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name
    def handle_event(self, e): pass
    def update(self, dt): pass
    def draw(self, s): pass


def test_transition_replace_pushes_fade_out_first():
    g = Game()
    a = _SimpleScene("a")
    g.push(a)
    g.transition_replace(_SimpleScene("b"), duration=0.1)
    assert isinstance(g.scenes.current, FadeTransition)


def test_fade_out_swaps_to_new_scene_after_duration():
    g = Game()
    a = _SimpleScene("a")
    g.push(a)
    target = _SimpleScene("b")
    g.transition_replace(target, duration=0.1)
    # Tick the fade-out past its duration.
    g.scenes.current.update(0.2)
    # After swap: current is the fade-in (transition), then below it the new scene.
    assert any(s is target for s in g.scenes.visible_stack())


def test_full_transition_lands_on_new_scene():
    g = Game()
    a = _SimpleScene("a")
    g.push(a)
    target = _SimpleScene("b")
    g.transition_replace(target, duration=0.1)
    # Drain.
    for _ in range(10):
        if not isinstance(g.scenes.current, FadeTransition):
            break
        g.scenes.current.update(1.0)
    assert g.scenes.current is target


def test_fade_transition_swallows_input():
    g = Game()
    g.push(_SimpleScene("a"))
    g.transition_replace(_SimpleScene("b"), duration=0.1)
    fade = g.scenes.current
    # Should not raise; events are silently dropped.
    fade.handle_event(pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_RETURN,
                                                          "mod": 0, "unicode": "",
                                                          "scancode": 0}))
