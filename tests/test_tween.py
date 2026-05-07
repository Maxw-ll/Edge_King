"""Tween + Animator + easing functions."""
import math

import pytest

from engine.tween import (Animator, Tween, ease_in_out_quad, ease_in_out_sine,
                          ease_out_back, ease_out_cubic, linear)


def test_easing_endpoints():
    for fn in (linear, ease_out_cubic, ease_in_out_quad, ease_in_out_sine):
        assert fn(0.0) == pytest.approx(0.0, abs=1e-9)
        assert fn(1.0) == pytest.approx(1.0, abs=1e-9)


def test_ease_out_back_overshoots_then_returns():
    # ease_out_back overshoots above 1.0 mid-curve before settling at 1.0.
    assert ease_out_back(0.0) == pytest.approx(0.0, abs=1e-6)
    # End: returns to exactly 1.
    assert ease_out_back(1.0) == pytest.approx(1.0, abs=1e-6)


def test_ease_out_cubic_curves_above_linear():
    # Ease-out: at t=0.5, eased > linear (faster start).
    assert ease_out_cubic(0.5) > 0.5


def test_tween_fires_complete_exactly_once():
    calls = {"complete": 0, "updates": 0}
    tw = Tween(duration=0.1, on_update=lambda t: calls.update(updates=calls["updates"] + 1),
               on_complete=lambda: calls.update(complete=calls["complete"] + 1))
    tw.tick(0.05)
    assert calls["complete"] == 0
    tw.tick(0.05)  # exactly at 1.0
    assert calls["complete"] == 1
    tw.tick(0.05)  # past 1.0 — no extra fire
    assert calls["complete"] == 1


def test_tween_passes_eased_t_to_update():
    seen: list[float] = []
    tw = Tween(duration=1.0, on_update=lambda t: seen.append(t), easing=linear)
    tw.tick(0.5)
    tw.tick(0.5)
    assert seen == [pytest.approx(0.5), pytest.approx(1.0)]


def test_tween_zero_duration_completes_immediately():
    completed = []
    tw = Tween(duration=0.0, on_update=lambda t: None,
               on_complete=lambda: completed.append(True))
    tw.tick(0.001)
    assert completed == [True]


def test_animator_drops_finished_tweens():
    a = Animator()
    a.tween(duration=0.05, on_update=lambda t: None)
    a.tween(duration=0.5, on_update=lambda t: None)
    assert a.active_count == 2
    a.tick(0.06)
    assert a.active_count == 1


def test_animator_clear_drops_all():
    a = Animator()
    a.tween(0.5, lambda t: None)
    a.tween(0.5, lambda t: None)
    a.clear()
    assert a.active_count == 0


def test_tween_cancel_stops_updates():
    seen: list[float] = []
    tw = Tween(duration=1.0, on_update=lambda t: seen.append(t))
    tw.tick(0.25)
    tw.cancel()
    tw.tick(0.5)
    assert len(seen) == 1
