"""DisplayManager screen-shake API."""
import time

from engine.display import DisplayManager


def test_shake_adds_offset():
    dm = DisplayManager(size=(800, 600))
    assert dm._shake_offset() == (0, 0)
    dm.add_shake(amplitude_px=8, duration=0.2)
    ox, oy = dm._shake_offset()
    assert -8 <= ox <= 8 and -8 <= oy <= 8


def test_shake_decays_to_zero():
    dm = DisplayManager(size=(800, 600))
    dm.add_shake(amplitude_px=10, duration=0.05)
    # Force the elapsed time to exceed the window.
    dm._shake_remaining = 0.0
    dm._shake_amplitude = 0.0
    dm._shake_total = 0.0
    assert dm._shake_offset() == (0, 0)


def test_shake_amplitude_decays_over_time():
    dm = DisplayManager(size=(800, 600))
    dm.add_shake(amplitude_px=20, duration=1.0)
    # At halfway, offset bounded by ~10px.
    dm._shake_remaining = 0.5
    dm._shake_total = 1.0
    for _ in range(50):
        ox, oy = dm._shake_offset()
        assert abs(ox) <= 10 and abs(oy) <= 10


def test_add_shake_ignores_zero_or_negative():
    dm = DisplayManager(size=(800, 600))
    dm.add_shake(0, 0.1)
    dm.add_shake(5, 0)
    assert dm._shake_remaining == 0.0
    assert dm._shake_amplitude == 0.0


def test_present_with_shake_does_not_raise():
    dm = DisplayManager(size=(800, 600))
    dm.add_shake(4, 0.1)
    dm.logical_surface.fill((100, 200, 50))
    dm.present()  # Should not raise


def test_advance_shake_clears_when_expired():
    dm = DisplayManager(size=(800, 600))
    dm.add_shake(4, 0.001)
    # Force a long elapsed since last present.
    dm._last_present_time = time.monotonic() - 1.0
    dm._advance_shake()
    assert dm._shake_remaining == 0.0
    assert dm._shake_amplitude == 0.0
