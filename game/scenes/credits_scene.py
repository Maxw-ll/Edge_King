"""Credits screen. PT-BR strings preserved verbatim from the original."""
from __future__ import annotations

from dataclasses import dataclass

import pygame

from engine import settings
from engine.assets import assets
from engine.audio import audio
from engine.scene import Scene
from game.progression import Profile

WHITE = (255, 255, 255)


@dataclass
class FinalStats:
    seconds: float
    minutes: int
    hours: int
    deaths: int


class CreditsScene(Scene):
    def __init__(self, stats: FinalStats, profile: Profile | None = None) -> None:
        super().__init__()
        self.stats = stats
        self.profile = profile
        self._lines: list[tuple[pygame.Surface, tuple[int, int]]] = []

    def on_enter(self) -> None:
        audio().play_track("Awake.wav")
        am = assets()
        f = am.font(settings.DEFAULT_FONT, settings.HUD_FONT_SIZE)
        f_data = am.font(settings.DEFAULT_FONT, 25, italic=True)
        f_insp = am.font(settings.DEFAULT_FONT, settings.HUD_FONT_SIZE, italic=True)
        f_final = am.font("Segoe Script", settings.HUD_FONT_SIZE)
        s = self.stats
        self._lines = [
            (f.render("Agradeço por jogar Edge King", True, WHITE), (225, 75)),
            (f.render(f"Tempo total  |{s.hours}:{s.minutes}:{s.seconds:.2f}|", True, WHITE), (275, 200)),
            (f.render(f"{s.deaths} Mortes", True, WHITE), (350, 300)),
            (f_insp.render("Inspirado em On The Edge", True, WHITE), (235, 450)),
            (f_final.render("By Max", True, WHITE), (325, 525)),
            (f_data.render("14/07/2022", True, WHITE), (650, 550)),
        ]
        if self.profile is not None:
            self._lines.extend(self._profile_lines(f_data))

    def _profile_lines(self, font: pygame.font.Font) -> list[tuple[pygame.Surface, tuple[int, int]]]:
        p = self.profile
        assert p is not None
        completed = sum(1 for r in p.levels.values() if r.completed)
        total_play_min = int(p.total_play_seconds // 60)
        lines: list[tuple[pygame.Surface, tuple[int, int]]] = [
            (font.render(f"Mortes ao longo da vida: {p.total_deaths}", True, WHITE), (260, 340)),
            (font.render(f"Fases concluídas: {completed}/30  •  Tempo de jogo: {total_play_min} min",
                         True, WHITE), (180, 380)),
        ]
        if p.easter_egg_discovered:
            lines.append((font.render("Easter egg descoberto ✓", True, WHITE), (300, 410)))
        return lines

    def handle_event(self, event: pygame.event.Event) -> None:
        pass

    def update(self, dt: float) -> None:
        pass

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill((0, 0, 0))
        for surf, pos in self._lines:
            surface.blit(surf, pos)
