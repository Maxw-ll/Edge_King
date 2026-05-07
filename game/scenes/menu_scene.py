"""Title screen with three buttons: Jogar, Continuar, Sair.

Mouse-clickable; also navigable with up/down + enter/space, and Esc to quit.
"""
from __future__ import annotations

import pygame

from engine import settings
from engine.assets import assets
from engine.audio import audio
from engine.input import input_manager
from engine.save import SaveStore, default_save_dir
from engine.scene import Scene
from engine.ui import Button, navigate_focus
from game.progression import Profile

WHITE = (255, 255, 255)

BUTTON_W = 280
BUTTON_H = 56
BUTTON_GAP = 16
BUTTON_FONT_SIZE = 36
HINT_FONT_SIZE = 18


class MenuScene(Scene):
    def __init__(self) -> None:
        super().__init__()
        self._background: pygame.Surface | None = None
        self._begin_sfx: pygame.mixer.Sound | None = None
        self._input = input_manager()
        self._buttons: list[Button] = []
        self._focus: int = 0
        self._profile: Profile = Profile()
        self._store: SaveStore | None = None

    # ---------- Lifecycle ----------

    def on_enter(self) -> None:
        am = assets()
        self._background = am.scaled_image(
            settings.SPRITES_DIR / "back_ground_menu.png", settings.WINDOW_SIZE)
        self._begin_sfx = am.effect("Win.wav")
        if self.game is not None:
            self.game.set_icon(str(settings.SPRITES_DIR / "icone.png"))
        audio().play_track("Awake.wav")
        self._store = SaveStore(default_save_dir() / "save.json")
        self._profile = Profile.from_dict(self._store.load())
        self._buttons = self._build_buttons()
        self._focus = 0  # default focus on "Jogar"
        self._buttons[self._focus].focused = True

    # ---------- Build buttons ----------

    def _build_buttons(self) -> list[Button]:
        cx = settings.WINDOW_WIDTH // 2
        x = cx - BUTTON_W // 2
        # 4 buttons: shift the stack up by half a row so it stays balanced.
        y0 = 340 - (BUTTON_H + BUTTON_GAP) // 2
        rects = [
            pygame.Rect(x, y0 + i * (BUTTON_H + BUTTON_GAP), BUTTON_W, BUTTON_H)
            for i in range(4)
        ]
        can_continue = self._profile.last_level_index > 1
        return [
            Button("Jogar", rects[0], self._on_play),
            Button("Continuar", rects[1], self._on_continue, enabled=can_continue),
            Button("Configurações", rects[2], self._on_settings),
            Button("Sair", rects[3], self._on_quit),
        ]

    # ---------- Button callbacks ----------

    def _on_play(self) -> None:
        self._start_run(starting_level=1)

    def _on_continue(self) -> None:
        self._start_run(starting_level=self._profile.last_level_index)

    def _on_settings(self) -> None:
        from game.scenes.settings_scene import SettingsScene
        if self.game is not None:
            self.game.push(SettingsScene())

    def _on_quit(self) -> None:
        if self.game is not None:
            self.game.quit()

    def _start_run(self, starting_level: int) -> None:
        from game.scenes.gameplay_scene import GameplayScene
        if self._begin_sfx is not None:
            self._begin_sfx.play()
        if self.game is not None:
            self.game.transition_replace(GameplayScene(starting_level=starting_level))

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
        if "MOVE_DOWN" in actions:
            self._move_focus(+1)
        elif "MOVE_UP" in actions:
            self._move_focus(-1)
        elif "CONFIRM" in actions:
            self._activate_focused()
        elif event.key == pygame.K_ESCAPE:
            self._on_quit()

    def _move_focus(self, delta: int) -> None:
        self._focus = navigate_focus(self._buttons, self._focus, delta)

    def _activate_focused(self) -> None:
        b = self._buttons[self._focus]
        if b.enabled:
            b.on_click()

    # ---------- Frame ----------

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(WHITE)
        if self._background is not None:
            surface.blit(self._background, (0, 0))
        font = assets().font(settings.DEFAULT_FONT, BUTTON_FONT_SIZE)
        for b in self._buttons:
            b.draw(surface, font)
        # Subtle hint line at the bottom.
        hint_font = assets().font(settings.DEFAULT_FONT, HINT_FONT_SIZE)
        hint = hint_font.render(
            "↑/↓ navegar  •  Enter selecionar  •  Esc sair", True, (220, 220, 220))
        surface.blit(hint, hint.get_rect(midbottom=(settings.WINDOW_WIDTH // 2,
                                                    settings.WINDOW_HEIGHT - 12)))
