"""Game: window, clock, SceneManager, fixed-FPS main loop.

Owns the DisplayManager. Scenes draw to a fixed-size logical surface, which
the DisplayManager scales and letterboxes onto the actual window each frame.
Mouse events are translated screen→logical at the engine entry point so
scenes never see raw window coordinates.
"""
from __future__ import annotations

import pygame

from engine import config, settings
from engine.display import DisplayManager
from engine.events import EventBus
from engine.scene import Scene, SceneManager


class Game:
    def __init__(self, title: str = settings.WINDOW_TITLE,
                 fps: int = settings.FPS) -> None:
        pygame.init()
        ds = config.load()
        self.display: DisplayManager = DisplayManager(size=ds.size,
                                                       fullscreen=ds.fullscreen)
        self.screen: pygame.Surface = self.display.logical_surface
        pygame.display.set_caption(title)
        self.clock: pygame.time.Clock = pygame.time.Clock()
        self.fps: int = fps
        self._base_fps: int = fps
        self._fps_override_remaining: float = 0.0
        self.scenes: SceneManager = SceneManager()
        self.bus: EventBus = EventBus()
        self._running: bool = False

    # ---------- Public API ----------

    def set_icon(self, path: str) -> None:
        pygame.display.set_icon(pygame.image.load(path))

    def push(self, scene: Scene) -> None:
        scene.game = self
        self.scenes.push(scene)

    def replace(self, scene: Scene) -> None:
        scene.game = self
        self.scenes.replace(scene)

    def transition_replace(self, scene: Scene, duration: float = 0.25) -> None:
        """Replace the top scene with a fade-out → swap → fade-in pair."""
        from engine.transitions import FadeTransition

        def do_swap() -> None:
            self.replace(scene)
            # Fade-in over the new scene.
            fade_in = FadeTransition(duration=duration, color=(0, 0, 0),
                                     start_alpha=255, end_alpha=0)
            self.push(fade_in)

        fade_out = FadeTransition(duration=duration, color=(0, 0, 0),
                                  start_alpha=0, end_alpha=255,
                                  on_complete=do_swap)
        self.push(fade_out)

    def quit(self) -> None:
        self._running = False

    def set_fps(self, target: int, duration: float) -> None:
        """Temporarily override the FPS for a fixed window (slow-mo / fast-fwd)."""
        self.fps = max(1, int(target))
        self._fps_override_remaining = max(0.0, float(duration))

    def apply_display_settings(self, size: tuple[int, int],
                               fullscreen: bool) -> None:
        """Switch resolution / fullscreen and persist the choice to disk."""
        self.display.set_mode(size, fullscreen)
        config.save(config.DisplaySettings(width=size[0], height=size[1],
                                           fullscreen=fullscreen))

    def toggle_fullscreen(self) -> None:
        self.display.toggle_fullscreen()
        config.save(config.DisplaySettings(width=self.display.size[0],
                                           height=self.display.size[1],
                                           fullscreen=self.display.fullscreen))

    # ---------- Main loop ----------

    def run(self) -> None:
        self._running = True
        while self._running and not self.scenes.is_empty:
            dt = self.clock.tick(self.fps) / 1000.0
            # Decay any active FPS override.
            if self._fps_override_remaining > 0:
                self._fps_override_remaining = max(0.0,
                                                    self._fps_override_remaining - dt)
                if self._fps_override_remaining == 0:
                    self.fps = self._base_fps
            scene = self.scenes.current
            for raw in pygame.event.get():
                if raw.type == pygame.QUIT:
                    self._running = False
                    break
                # F11 toggles fullscreen at any scene; consumed here.
                if raw.type == pygame.KEYDOWN and raw.key == pygame.K_F11:
                    self.toggle_fullscreen()
                    continue
                event = self.display.translate_event(raw)
                if scene is not None:
                    scene.handle_event(event)
            if not self._running:
                break
            scene = self.scenes.current
            if scene is None:
                break
            scene.update(dt)
            for s in self.scenes.visible_stack():
                s.draw(self.screen)
            self.display.present()
        pygame.quit()
