"""Tweens and an Animator that ticks them.

A Tween is a one-shot value-over-time interpolation. The caller provides an
on_update(t01) callback receiving normalized time in [0, 1] (already eased).
Optional on_complete fires once when t reaches 1.

The Animator owns a list of active tweens and is ticked once per frame by
whatever scene/system needs it.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable


# ---------- Easing functions ----------

def linear(t: float) -> float:
    return t


def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def ease_in_out_quad(t: float) -> float:
    if t < 0.5:
        return 2 * t * t
    return 1 - (-2 * t + 2) ** 2 / 2


def ease_out_back(t: float) -> float:
    """Slight overshoot at the end — good for squash/pop effects."""
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_in_out_sine(t: float) -> float:
    return -(math.cos(math.pi * t) - 1) / 2


# ---------- Tween / Animator ----------

EasingFn = Callable[[float], float]
UpdateFn = Callable[[float], None]
CompleteFn = Callable[[], None]


@dataclass
class Tween:
    duration: float
    on_update: UpdateFn
    on_complete: CompleteFn | None = None
    easing: EasingFn = ease_out_cubic
    elapsed: float = 0.0
    finished: bool = False

    def tick(self, dt: float) -> None:
        if self.finished:
            return
        self.elapsed += dt
        t01 = min(1.0, self.elapsed / self.duration) if self.duration > 0 else 1.0
        self.on_update(self.easing(t01))
        if t01 >= 1.0:
            self.finished = True
            if self.on_complete is not None:
                self.on_complete()

    def cancel(self) -> None:
        self.finished = True


class Animator:
    def __init__(self) -> None:
        self._tweens: list[Tween] = []

    def add(self, tween: Tween) -> Tween:
        self._tweens.append(tween)
        return tween

    def tween(self, duration: float, on_update: UpdateFn,
              on_complete: CompleteFn | None = None,
              easing: EasingFn = ease_out_cubic) -> Tween:
        return self.add(Tween(duration=duration, on_update=on_update,
                              on_complete=on_complete, easing=easing))

    def tick(self, dt: float) -> None:
        for tw in list(self._tweens):
            tw.tick(dt)
        self._tweens = [t for t in self._tweens if not t.finished]

    def clear(self) -> None:
        self._tweens.clear()

    @property
    def active_count(self) -> int:
        return len(self._tweens)
