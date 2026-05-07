"""ParticleSystem: emit, update, draw, gravity, lifetime."""
import pygame

from engine.particles import Particle, ParticleSystem


def _make() -> Particle:
    return Particle(x=400, y=300, vx=10, vy=-50,
                    color=(200, 100, 50), size=4, life=0.4, gravity=500)


def test_emit_adds_one():
    sys = ParticleSystem()
    sys.emit(_make())
    assert sys.count == 1


def test_burst_adds_n():
    sys = ParticleSystem()
    sys.emit_burst(7, _make)
    assert sys.count == 7


def test_update_decays_life_and_drops_dead():
    sys = ParticleSystem()
    sys.emit(_make())
    sys.update(0.5)  # > life=0.4
    assert sys.count == 0


def test_gravity_increases_vy_and_changes_position():
    p = _make()
    p.vy = 0
    p.update(0.1)
    assert p.vy > 0  # gravity accumulated downward
    assert p.y > 300  # moved downward


def test_alpha_fades_over_lifetime():
    p = _make()
    p.age = 0.0
    a0 = p.alpha
    p.age = p.life / 2
    a_mid = p.alpha
    p.age = p.life
    a_end = p.alpha
    assert a0 == 255
    assert 0 < a_mid < 255
    assert a_end == 0


def test_draw_does_not_raise():
    surf = pygame.Surface((800, 600), pygame.SRCALPHA)
    sys = ParticleSystem()
    sys.emit_burst(5, _make)
    sys.update(0.05)
    sys.draw(surf)


def test_clear_drops_all():
    sys = ParticleSystem()
    sys.emit_burst(5, _make)
    sys.clear()
    assert sys.count == 0
