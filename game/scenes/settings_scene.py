"""SettingsScene: change resolution + fullscreen.

Pushed as a transparent overlay above whatever scene called it (menu or
pause). Selections apply immediately and persist to disk via Game.
"""
from __future__ import annotations

import pygame

from engine import settings
from engine.assets import assets
from engine.input import input_manager
from engine.scene import Scene
from engine.ui import Button, navigate_focus

WHITE = (255, 255, 255)
DIM_OVERLAY = (0, 0, 0, 180)
PANEL_BG = (20, 20, 30, 230)

PANEL_W, PANEL_H = 520, 380
ROW_H = 56
ROW_GAP = 18
ARROW_W = 56
LABEL_FONT_SIZE = 28
TITLE_FONT_SIZE = 48
BUTTON_FONT_SIZE = 28
HINT_FONT_SIZE = 18


class SettingsScene(Scene):
    transparent = True

    def __init__(self) -> None:
        super().__init__()
        self._input = input_manager()
        self._buttons: list[Button] = []
        self._focus: int = 0
        self._title: pygame.Surface | None = None
        self._hint: pygame.Surface | None = None
        self._panel_rect: pygame.Rect = pygame.Rect(0, 0, PANEL_W, PANEL_H)
        self._resolution_label: pygame.Surface | None = None
        self._fullscreen_button_index: int = 0
        self._left_arrow_index: int = 0
        self._right_arrow_index: int = 0
        self._back_button_index: int = 0

    # ---------- Lifecycle ----------

    def on_enter(self) -> None:
        am = assets()
        self._title = am.font(settings.DEFAULT_FONT, TITLE_FONT_SIZE) \
            .render("Configurações", True, WHITE)
        self._hint = am.font(settings.DEFAULT_FONT, HINT_FONT_SIZE) \
            .render("Esc para voltar  •  F11 alterna tela cheia", True, (220, 220, 220))
        self._panel_rect = pygame.Rect(0, 0, PANEL_W, PANEL_H)
        self._panel_rect.center = (settings.WINDOW_WIDTH // 2,
                                   settings.WINDOW_HEIGHT // 2)
        self._buttons = self._build_buttons()
        self._focus = self._left_arrow_index  # start on the left arrow
        self._buttons[self._focus].focused = True
        self._refresh_resolution_label()

    # ---------- Build buttons ----------

    def _build_buttons(self) -> list[Button]:
        cx = self._panel_rect.centerx
        # Layout three rows inside the panel.
        first_row_y = self._panel_rect.top + 100
        row_y = [
            first_row_y,
            first_row_y + (ROW_H + ROW_GAP),
            first_row_y + 2 * (ROW_H + ROW_GAP),
        ]
        # Resolution arrow buttons flanking a (rendered separately) label.
        left_arrow_rect = pygame.Rect(cx - 180, row_y[0], ARROW_W, ROW_H)
        right_arrow_rect = pygame.Rect(cx + 180 - ARROW_W, row_y[0], ARROW_W, ROW_H)
        # Fullscreen toggle: full-width button.
        toggle_w = 360
        toggle_rect = pygame.Rect(cx - toggle_w // 2, row_y[1], toggle_w, ROW_H)
        # Voltar.
        back_w = 200
        back_rect = pygame.Rect(cx - back_w // 2, row_y[2], back_w, ROW_H)
        buttons = [
            Button("◀", left_arrow_rect, self._on_prev_resolution),
            Button("▶", right_arrow_rect, self._on_next_resolution),
            Button(self._fullscreen_label(), toggle_rect, self._on_toggle_fullscreen),
            Button("Voltar", back_rect, self._on_back),
        ]
        self._left_arrow_index = 0
        self._right_arrow_index = 1
        self._fullscreen_button_index = 2
        self._back_button_index = 3
        return buttons

    # ---------- State helpers ----------

    def _current_size(self) -> tuple[int, int]:
        if self.game is None:
            return settings.LOGICAL_SIZE
        return self.game.display.size

    def _current_fullscreen(self) -> bool:
        if self.game is None:
            return False
        return self.game.display.fullscreen

    def _resolution_index(self) -> int:
        size = self._current_size()
        try:
            return settings.RESOLUTION_PRESETS.index(size)
        except ValueError:
            return 0

    def _fullscreen_label(self) -> str:
        return "Tela cheia: " + ("☑" if self._current_fullscreen() else "☐")

    def _refresh_resolution_label(self) -> None:
        font = assets().font(settings.DEFAULT_FONT, LABEL_FONT_SIZE)
        w, h = self._current_size()
        self._resolution_label = font.render(f"{w} × {h}", True, WHITE)

    # ---------- Button callbacks ----------

    def _apply(self, size: tuple[int, int], fullscreen: bool) -> None:
        if self.game is None:
            return
        self.game.apply_display_settings(size, fullscreen)
        self._refresh_resolution_label()
        self._buttons[self._fullscreen_button_index].label = self._fullscreen_label()

    def _on_next_resolution(self) -> None:
        n = len(settings.RESOLUTION_PRESETS)
        idx = (self._resolution_index() + 1) % n
        self._apply(settings.RESOLUTION_PRESETS[idx], self._current_fullscreen())

    def _on_prev_resolution(self) -> None:
        n = len(settings.RESOLUTION_PRESETS)
        idx = (self._resolution_index() - 1) % n
        self._apply(settings.RESOLUTION_PRESETS[idx], self._current_fullscreen())

    def _on_toggle_fullscreen(self) -> None:
        self._apply(self._current_size(), not self._current_fullscreen())

    def _on_back(self) -> None:
        if self.game is not None:
            self.game.scenes.pop()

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
        if event.key == pygame.K_ESCAPE:
            self._on_back()
            return
        actions = self._input.actions_for_event(event)
        if "MOVE_DOWN" in actions:
            self._focus = navigate_focus(self._buttons, self._focus, +1)
        elif "MOVE_UP" in actions:
            self._focus = navigate_focus(self._buttons, self._focus, -1)
        elif "MOVE_LEFT" in actions:
            self._on_prev_resolution()
        elif "MOVE_RIGHT" in actions:
            self._on_next_resolution()
        elif "CONFIRM" in actions:
            self._buttons[self._focus].on_click()

    # ---------- Frame ----------

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        # Dim everything underneath.
        dim = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        dim.fill(DIM_OVERLAY)
        surface.blit(dim, (0, 0))
        # Panel.
        panel = pygame.Surface(self._panel_rect.size, pygame.SRCALPHA)
        panel.fill(PANEL_BG)
        pygame.draw.rect(panel, WHITE, panel.get_rect(), width=2)
        surface.blit(panel, self._panel_rect.topleft)
        # Title.
        if self._title is not None:
            surface.blit(self._title, self._title.get_rect(
                midtop=(self._panel_rect.centerx, self._panel_rect.top + 24)))
        # Buttons.
        font = assets().font(settings.DEFAULT_FONT, BUTTON_FONT_SIZE)
        for b in self._buttons:
            b.draw(surface, font)
        # Resolution label between the arrows.
        if self._resolution_label is not None:
            label_rect = self._resolution_label.get_rect(
                center=(self._panel_rect.centerx,
                        self._buttons[self._left_arrow_index].rect.centery))
            surface.blit(self._resolution_label, label_rect)
        # Hint.
        if self._hint is not None:
            surface.blit(self._hint, self._hint.get_rect(
                midbottom=(self._panel_rect.centerx, self._panel_rect.bottom - 16)))
