"""DisplayManager: letterbox math, mouse translation, fullscreen toggle."""
import pygame

from engine.display import DisplayManager


def _make(size, fullscreen=False):
    return DisplayManager(size=size, fullscreen=fullscreen)


def test_native_size_no_letterbox():
    dm = _make((800, 600))
    assert dm.blit_rect == pygame.Rect(0, 0, 800, 600)


def test_letterbox_at_1280x720():
    # 1280x720 is 16:9; logical is 4:3.
    # Scale = min(1280/800, 720/600) = min(1.6, 1.2) = 1.2
    # Output: 800*1.2 = 960 wide, 600*1.2 = 720 tall.
    # Bars: (1280-960)/2 = 160 each side.
    dm = _make((1280, 720))
    assert dm.blit_rect == pygame.Rect(160, 0, 960, 720)


def test_letterbox_at_1920x1080():
    # Scale = min(1920/800, 1080/600) = min(2.4, 1.8) = 1.8
    # Output: 800*1.8 = 1440, 600*1.8 = 1080
    # Bars: (1920-1440)/2 = 240 each side
    dm = _make((1920, 1080))
    assert dm.blit_rect == pygame.Rect(240, 0, 1440, 1080)


def test_letterbox_when_window_taller_than_logical_aspect():
    # 800x900 is taller than 4:3; scale by width.
    # Scale = min(800/800, 900/600) = 1.0
    # Output: 800x600. Bars top/bottom: (900-600)/2 = 150
    dm = _make((800, 900))
    assert dm.blit_rect == pygame.Rect(0, 150, 800, 600)


def test_screen_to_logical_native():
    dm = _make((800, 600))
    assert dm.screen_to_logical((0, 0)) == (0, 0)
    assert dm.screen_to_logical((400, 300)) == (400, 300)
    assert dm.screen_to_logical((799, 599)) == (799, 599)


def test_screen_to_logical_at_1280x720():
    dm = _make((1280, 720))
    # Center of the letterboxed area: screen (640, 360) → logical (400, 300)
    assert dm.screen_to_logical((640, 360)) == (400, 300)
    # Top-left of letterboxed area: screen (160, 0) → logical (0, 0)
    assert dm.screen_to_logical((160, 0)) == (0, 0)


def test_screen_to_logical_clamps_to_canvas():
    dm = _make((1280, 720))
    # A click on the left black bar (x < 160) clamps to logical x=0.
    assert dm.screen_to_logical((50, 360))[0] == 0
    # A click outside the right edge clamps to last logical x.
    assert dm.screen_to_logical((9999, 360))[0] == 799


def test_translate_event_rewrites_mouse_motion():
    dm = _make((1280, 720))
    raw = pygame.event.Event(pygame.MOUSEMOTION,
                             {"pos": (640, 360), "rel": (0, 0), "buttons": (0, 0, 0)})
    out = dm.translate_event(raw)
    assert out.type == pygame.MOUSEMOTION
    assert out.pos == (400, 300)


def test_translate_event_rewrites_mouse_button_down():
    dm = _make((1280, 720))
    raw = pygame.event.Event(pygame.MOUSEBUTTONDOWN, {"pos": (160, 0), "button": 1})
    out = dm.translate_event(raw)
    assert out.pos == (0, 0)
    assert out.button == 1


def test_translate_event_passes_keydown_through():
    dm = _make((1280, 720))
    raw = pygame.event.Event(pygame.KEYDOWN, {"key": pygame.K_UP, "mod": 0,
                                              "unicode": "", "scancode": 0})
    out = dm.translate_event(raw)
    assert out is raw  # unchanged identity for non-mouse events


def test_set_mode_recomputes_blit_rect():
    dm = _make((800, 600))
    dm.set_mode((1920, 1080), fullscreen=False)
    assert dm.blit_rect == pygame.Rect(240, 0, 1440, 1080)
    assert dm.size == (1920, 1080)
    assert dm.fullscreen is False


def test_toggle_fullscreen_flips_flag():
    dm = _make((1024, 768), fullscreen=False)
    dm.toggle_fullscreen()
    assert dm.fullscreen is True
    dm.toggle_fullscreen()
    assert dm.fullscreen is False


def test_present_does_not_raise():
    dm = _make((1024, 768))
    # Draw something on the logical surface and present.
    dm.logical_surface.fill((128, 64, 32))
    dm.present()
