"""Teleport feel: fade-in at destination + source puff + connecting link."""
import pygame

from engine import events as evt
from engine.app import Game
from game.scenes.gameplay_scene import GameplayScene


def test_teleport_fades_player_alpha_in():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    # Manually fire the teleport event (don't need to walk a real path).
    g.bus.publish(evt.PLAYER_TELEPORTED, from_cell=(2, 14), to_cell=(5, 5))
    # Alpha snaps to 0 at start of the fade tween.
    assert gp._player_alpha == 0
    # Halfway through fade — alpha is mid-range.
    gp.update(gp.TELEPORT_FADE_DURATION / 2)
    assert 0 < gp._player_alpha < 255
    # Past the fade — alpha back to 255.
    gp.update(gp.TELEPORT_FADE_DURATION)
    assert gp._player_alpha == 255


def test_teleport_emits_source_puff():
    g = Game()
    gp = GameplayScene()
    g.push(gp)
    before = gp._particles.count
    g.bus.publish(evt.PLAYER_TELEPORTED, from_cell=(2, 14), to_cell=(5, 5))
    assert gp._particles.count > before


def test_teleporter_link_drawn_when_two_alive():
    """Smoke: draw doesn't raise when level has live teleporters."""
    # Find a level that has teleporters, e.g. level18 typically has them.
    # Easier: stuff the instance with stub-able sprites and call the helper.
    from game.effects import draw_teleporter_link
    surf = pygame.Surface((800, 600), pygame.SRCALPHA)
    a = pygame.sprite.Sprite()
    b = pygame.sprite.Sprite()
    a.image = pygame.Surface((44, 22))
    b.image = pygame.Surface((44, 22))
    a.rect = a.image.get_rect(topleft=(100, 200))
    b.rect = b.image.get_rect(topleft=(500, 400))
    pygame.sprite.Group(a, b)  # add to a group so .alive() returns True
    draw_teleporter_link(surf, [a, b])  # should not raise


def test_teleporter_link_skips_when_only_one_alive():
    from game.effects import draw_teleporter_link
    surf = pygame.Surface((800, 600), pygame.SRCALPHA)
    a = pygame.sprite.Sprite()
    a.image = pygame.Surface((44, 22))
    a.rect = a.image.get_rect()
    pygame.sprite.Group(a)
    # Should not raise; nothing drawn.
    draw_teleporter_link(surf, [a])
