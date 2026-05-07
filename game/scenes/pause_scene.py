"""Pause overlay.

Pushed on top of GameplayScene; transparent so the game stays visible
underneath. While active, GameplayScene's update() is not called by the
engine, so the timer and progression freeze. Audio is paused on entry and
resumed on exit (or stopped if returning to menu).
"""
from __future__ import annotations

import pygame

from engine import settings
from engine.assets import assets
from engine.audio import audio
from engine.input import input_manager
from engine.scene import Scene
from engine.ui import Button, navigate_focus

WHITE = (255, 255, 255)
DIM_OVERLAY = (0, 0, 0, 150)

BUTTON_W = 280
BUTTON_H = 56
BUTTON_GAP = 16
BUTTON_FONT_SIZE = 36
TITLE_FONT_SIZE = 56
HINT_FONT_SIZE = 18


class PauseScene(Scene):
    transparent = True

    def __init__(self) -> None:
        super().__init__()
        self._buttons: list[Button] = []
        self._focus: int = 0
        self._input = input_manager()
        self._title_surface: pygame.Surface | None = None
        self._hint_surface: pygame.Surface | None = None

    # ---------- Lifecycle ----------

    def on_enter(self) -> None:
        audio().pause()
        am = assets()
        self._title_surface = am.font(settings.DEFAULT_FONT, TITLE_FONT_SIZE) \
            .render("Pausa", True, WHITE)
        self._hint_surface = am.font(settings.DEFAULT_FONT, HINT_FONT_SIZE) \
            .render("Esc para retomar  •  ↑/↓ + Enter", True, (220, 220, 220))
        self._buttons = self._build_buttons()
        self._focus = 0
        self._buttons[self._focus].focused = True

    def on_exit(self) -> None:
        # If the run resumes, audio.resume() restores playback. If we're
        # leaving for the main menu, the next scene plays its own track and
        # this resume is a no-op on the new track.
        audio().resume()

    # ---------- Build buttons ----------

    def _build_buttons(self) -> list[Button]:
        cx = settings.WINDOW_WIDTH // 2
        x = cx - BUTTON_W // 2
        y0 = 260 - (BUTTON_H + BUTTON_GAP) // 2
        rects = [
            pygame.Rect(x, y0 + i * (BUTTON_H + BUTTON_GAP), BUTTON_W, BUTTON_H)
            for i in range(4)
        ]
        return [
            Button("Continuar", rects[0], self._on_resume),
            Button("Configurações", rects[1], self._on_settings),
            Button("Voltar ao menu", rects[2], self._on_back_to_menu),
            Button("Sair", rects[3], self._on_quit),
        ]

    # ---------- Button callbacks ----------

    def _on_resume(self) -> None:
        if self.game is not None:
            self.game.scenes.pop()  # remove this overlay → gameplay resumes

    def _on_settings(self) -> None:
        from game.scenes.settings_scene import SettingsScene
        if self.game is not None:
            self.game.push(SettingsScene())

    def _on_back_to_menu(self) -> None:
        if self.game is None:
            return
        # Pop self (pause), then fade gameplay → menu.
        from game.scenes.menu_scene import MenuScene
        self.game.scenes.pop()
        self.game.transition_replace(MenuScene())

    def _on_quit(self) -> None:
        if self.game is not None:
            self.game.quit()

    # ---------- Input ----------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.MOUSEMOTION:
            for b in self._buttons:
                b.hovered = b.hit_test(event.pos)
            return
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for b in self._buttons:
                if b.hit_test(event.pos):
                    b.on_click()
                    return
            return
        if event.type != pygame.KEYDOWN:
            return
        actions = self._input.actions_for_event(event)
        if event.key == pygame.K_ESCAPE:
            self._on_resume()
        elif "MOVE_DOWN" in actions:
            self._focus = navigate_focus(self._buttons, self._focus, +1)
        elif "MOVE_UP" in actions:
            self._focus = navigate_focus(self._buttons, self._focus, -1)
        elif "CONFIRM" in actions:
            self._buttons[self._focus].on_click()

    # ---------- Frame ----------

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        # Dim the gameplay frame underneath.
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill(DIM_OVERLAY)
        surface.blit(dim, (0, 0))
        if self._title_surface is not None:
            surface.blit(self._title_surface,
                         self._title_surface.get_rect(
                             midtop=(settings.WINDOW_WIDTH // 2, 140)))
        font = assets().font(settings.DEFAULT_FONT, BUTTON_FONT_SIZE)
        for b in self._buttons:
            b.draw(surface, font)
        if self._hint_surface is not None:
            surface.blit(self._hint_surface,
                         self._hint_surface.get_rect(
                             midbottom=(settings.WINDOW_WIDTH // 2,
                                        settings.WINDOW_HEIGHT - 12)))
