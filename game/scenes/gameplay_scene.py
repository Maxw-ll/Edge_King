"""GameplayScene: the level-by-level core loop.

Port of the original ``game_edge`` function as a Scene driven by the engine
main loop. Preserves the original semantics (timer, deaths counter, music
keys, teleporter swap, easter egg trigger) without any of the global state.
"""
from __future__ import annotations

import pygame

from engine import events as evt
from engine import settings
from engine.assets import assets
from engine.audio import audio
from engine.camera import DEFAULT_PROJECTION
from engine.input import input_manager
from engine.particles import ParticleSystem
from engine.scene import Scene
from engine.tween import Animator
from game import effects
from game import constants
from game.easter_egg import EasterEgg
from game.hud import HUD
from engine.save import SaveStore, default_save_dir
from game.level import LevelInstance, LevelLoader, spawn
from game.mechanics import (
    DeathHandler,
    DestructionHandler,
    GoalHandler,
    MovementHandler,
    TeleportHandler,
)
from game.player import Player
from game.progression import Progression
from game.scenes.credits_scene import CreditsScene, FinalStats


MOVE_ACTIONS = ("MOVE_UP", "MOVE_DOWN", "MOVE_LEFT", "MOVE_RIGHT")
ACTION_TO_DIRECTION = {
    "MOVE_UP": "UP",
    "MOVE_DOWN": "DOWN",
    "MOVE_LEFT": "LEFT",
    "MOVE_RIGHT": "RIGHT",
}

# Hold an arrow → move repeats every this many seconds. Initial press is
# always immediate; auto-repeat only kicks in while a direction is held.
HOLD_REPEAT_INTERVAL = 0.22


class GameplayScene(Scene):
    def __init__(self, starting_level: int = 1) -> None:
        super().__init__()
        self._loader = LevelLoader()
        self._manifest: list[str] = self._loader.load_manifest()
        # Clamp to the manifest range so an out-of-date save doesn't crash us.
        self._level_index: int = max(1, min(starting_level, len(self._manifest)))
        self._deaths: int = 0
        self._elapsed: float = 0.0
        self._instance: LevelInstance | None = None
        self._player_group = pygame.sprite.GroupSingle()
        self._player: Player | None = None
        self._background: pygame.Surface | None = None
        self._hud: HUD | None = None
        self._input = input_manager()
        # Mechanics — wired in on_enter once we have a player + instance provider.
        self._movement: MovementHandler | None = None
        self._destruction: DestructionHandler | None = None
        self._teleport: TeleportHandler | None = None
        self._goal: GoalHandler | None = None
        self._death: DeathHandler | None = None
        self._easter: EasterEgg | None = None
        self._progression: Progression | None = None
        self._level_loaded_at: float = 0.0
        self._current_level_filename: str | None = None
        self._initialized: bool = False
        # Movement / input feel state.
        self._animator: Animator = Animator()
        self._pending_direction: str | None = None
        self._held_direction: str | None = None
        self._move_cooldown: float = 0.0
        self._gameplay_blocked: bool = False  # set during transitions / death anims
        self._level_changed_during_check: bool = False
        # Visual effects.
        self._particles: ParticleSystem = ParticleSystem()
        self._tile_flashes: effects.TileFlashSystem = effects.TileFlashSystem()
        self._red_vignette: effects.FullScreenOverlay = effects.FullScreenOverlay((255, 0, 0))
        self._player_alpha: int = 255
        self._player_y_offset: float = 0.0
        self._player_rotation: float = 0.0
        # Goal pulse (active while threshold met but level not yet completed).
        self._goal_pulse_active: bool = False
        self._goal_pulse_phase: float = 0.0

    # ---------- Lifecycle ----------

    def on_enter(self) -> None:
        # Idempotent: a pause overlay above us shouldn't reset the run.
        if self._initialized:
            return
        self._initialized = True
        am = assets()
        self._background = am.scaled_image(
            settings.SPRITES_DIR / "back_ground.png", settings.WINDOW_SIZE
        )
        self._player = Player(DEFAULT_PROJECTION, self._player_group)
        self._hud = HUD()
        bus = self.game.bus if self.game is not None else None
        if bus is None:
            raise RuntimeError("GameplayScene needs an attached Game with an EventBus")
        self._destruction = DestructionHandler(self._get_instance, bus)
        self._teleport = TeleportHandler(self._get_instance, self._destruction, bus)
        self._goal = GoalHandler(self._get_instance, self._destruction, bus)
        self._death = DeathHandler(self._get_instance, bus)
        self._movement = MovementHandler(self._player, bus)
        self._easter = EasterEgg(bus)
        bus.subscribe("easter_egg_fired", self._on_easter_fired)
        bus.subscribe(evt.TILE_DESTROYED, self._on_tile_destroyed)
        bus.subscribe(evt.PLAYER_TELEPORTED, self._on_player_teleported)
        bus.subscribe(evt.LEVEL_LOADED, self._on_level_loaded_for_pulse)
        bus.subscribe(evt.LEVEL_COMPLETED, self._on_level_completed_burst)
        self._progression = Progression(bus, SaveStore(default_save_dir() / "save.json"))
        self._load_level(self._level_index)

    TELEPORT_FADE_DURATION = 0.18
    GOAL_PULSE_PERIOD = 1.0
    GOAL_PULSE_AMPLITUDE = 0.10  # 10% scale wobble

    def _on_level_loaded_for_pulse(self, **_) -> None:
        # New level → reset pulse state (recomputed each frame from threshold).
        self._goal_pulse_active = False
        self._goal_pulse_phase = 0.0

    def _on_level_completed_burst(self, **_) -> None:
        """Big burst from the goal cell + larger shake + slow-mo."""
        if self._instance is None or self._player is None:
            return
        gx, gy = DEFAULT_PROJECTION.grid_to_screen(self._player.col, self._player.row)
        for p in effects.goal_completion_burst((gx + 22, gy + 11), count=30):
            self._particles.emit(p)
        if self.game is not None:
            self.game.display.add_shake(amplitude_px=5, duration=0.25)
            self.game.set_fps(30, 0.25)  # brief slow-mo

    def _on_player_teleported(self, *, from_cell, to_cell, **_) -> None:
        """Blip the player in at the destination after the teleport snap.

        Also emits a small particle puff at the source so the user reads "you
        left from there".
        """
        # Source puff: small blue burst at the source cell.
        sx, sy = DEFAULT_PROJECTION.grid_to_screen(*from_cell)
        for p in effects.tile_destruction_burst("blue", (sx + 22, sy + 11), count=8):
            self._particles.emit(p)
        # Destination fade-in: alpha 0 → 255 over the fade duration.
        self._player_alpha = 0

        def update(t: float) -> None:
            self._player_alpha = int(255 * t)

        def done() -> None:
            self._player_alpha = 255

        self._animator.tween(self.TELEPORT_FADE_DURATION, update,
                             on_complete=done)

    def _on_tile_destroyed(self, *, col: int, row: int, spec, **_) -> None:
        """Spawn particles + flash + small shake when a tile is destroyed."""
        # Tile screen position via the projection (logical coords).
        sx, sy = DEFAULT_PROJECTION.grid_to_screen(col, row)
        # Center the burst on the visual middle of the tile sprite.
        burst_pos = (sx + 22, sy + 11)
        for p in effects.tile_destruction_burst(spec.name, burst_pos):
            self._particles.emit(p)
        # Brief flash where the tile lived. Tile sprites are ~44x22 isometric;
        # draw a flash rect covering that area.
        flash_rect = pygame.Rect(sx, sy, 44, 22)
        self._tile_flashes.emit(flash_rect)
        # Small screen shake.
        if self.game is not None:
            self.game.display.add_shake(amplitude_px=2, duration=0.08)

    def _get_instance(self) -> LevelInstance:
        assert self._instance is not None
        return self._instance

    # ---------- Level transitions ----------

    def _load_level(self, level_index: int, override_file: str | None = None) -> None:
        assert self._player is not None
        self._level_index = level_index
        filename = override_file if override_file is not None else self._manifest[level_index - 1]
        level = self._loader.load(filename)
        self._instance = spawn(level, self._player)
        self._current_level_filename = filename
        self._level_loaded_at = self._elapsed
        # Cancel any in-flight movement and discard buffered input — the
        # next level starts fresh.
        self._animator.clear()
        self._pending_direction = None
        self._move_cooldown = 0.0
        self._level_changed_during_check = True
        if self._instance is not None:
            audio().play_track(level.music)
        if self.game is not None:
            self.game.bus.publish(evt.LEVEL_LOADED,
                                  level_index=level_index,
                                  level=level)

    def _restart_current(self) -> None:
        # Whatever level the player is on right now (regular or secret).
        if self._instance and self._instance.level.easter_egg_id == "mx":
            self._load_level(self._level_index, override_file="secret_mx.json")
        else:
            self._load_level(self._level_index)

    def _on_easter_fired(self, *, level_file: str, music: str) -> None:
        assert self._player is not None
        # Switch to secret level immediately. Music override is in the level JSON.
        self._load_level(self._level_index, override_file=level_file)

    def _open_pause(self) -> None:
        if self.game is None:
            return
        from game.scenes.pause_scene import PauseScene
        self.game.push(PauseScene())

    # ---------- Input ----------

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        if event.key == pygame.K_ESCAPE:
            self._open_pause()
            return
        actions = self._input.actions_for_event(event)
        if not actions:
            return
        if "MUSIC_NEXT" in actions:
            audio().next_in_playlist()
        if "MUSIC_PREV" in actions:
            audio().prev_in_playlist()
        if "MUSIC_TOGGLE" in actions:
            audio().toggle_stop()
        for a in actions:
            if a in MOVE_ACTIONS:
                self._on_move(ACTION_TO_DIRECTION[a])
                break

    def _on_move(self, direction: str) -> None:
        """Handle a move request (from KEYDOWN, hold-repeat, or buffer drain)."""
        assert self._movement is not None and self._player is not None
        if self._gameplay_blocked:
            return
        if self._player.is_animating:
            self._pending_direction = direction
            return
        self._begin_move(direction)

    def _begin_move(self, direction: str) -> None:
        assert self._movement is not None
        self._movement.try_step_animated(direction, self._animator,
                                          on_complete=self._after_move)
        # Start the hold-repeat cooldown so an immediately-held key doesn't
        # auto-fire on the very next frame.
        self._move_cooldown = HOLD_REPEAT_INTERVAL

    def _after_move(self) -> None:
        """Run post-step gameplay checks. Drain a buffered input if any."""
        self._level_changed_during_check = False
        self._post_move_checks()
        # Don't auto-drain a buffered move into a freshly-loaded level —
        # the user pressed it for the previous one.
        if (self._pending_direction is not None
                and not self._gameplay_blocked
                and not self._level_changed_during_check):
            d = self._pending_direction
            self._pending_direction = None
            self._begin_move(d)
        else:
            self._pending_direction = None

    def _post_move_checks(self) -> None:
        assert self._teleport and self._goal and self._death and self._player
        # Teleport before goal/death so the post-teleport cell is what's checked.
        self._teleport.maybe_teleport(self._player)
        if self._goal.check(self._player):
            self._advance_level()
            return
        if self._death.check(self._player):
            self._deaths += 1
            if self.game is not None:
                self.game.bus.publish(evt.PLAYER_DIED,
                                      deaths=self._deaths,
                                      level_index=self._level_index,
                                      cell=(self._player.col, self._player.row))
            self._begin_death_sequence()

    DEATH_DURATION = 0.6
    DEATH_FALL_DISTANCE = 200  # px
    RED_VIGNETTE_PEAK_ALPHA = 130

    def _begin_death_sequence(self) -> None:
        """Animate the player falling, flash a red vignette, duck music, then reset."""
        if self._gameplay_blocked:
            return  # already in flight
        self._gameplay_blocked = True
        self._pending_direction = None  # discard buffered moves
        # Player visual: start at current position, fall + fade + rotate over duration.
        self._player_y_offset = 0.0
        self._player_rotation = 0.0
        self._player_alpha = 255

        def tick_player(t: float) -> None:
            self._player_y_offset = self.DEATH_FALL_DISTANCE * (t * t)
            self._player_alpha = max(0, int(255 * (1.0 - t)))
            self._player_rotation = -360.0 * t  # one full spin

        # Red vignette: ramps up fast, decays.
        def tick_vignette(t: float) -> None:
            # Triangular: 0 → peak at 0.5 → 0
            v = 1.0 - abs(2 * t - 1.0)
            self._red_vignette.alpha = self.RED_VIGNETTE_PEAK_ALPHA * v

        def reset_after_death() -> None:
            self._red_vignette.alpha = 0.0
            self._player_y_offset = 0.0
            self._player_alpha = 255
            self._player_rotation = 0.0
            # Easter egg may have already swapped the level during PLAYER_DIED.
            if (self._easter and self._easter.state.triggered and self._instance
                    and self._instance.level.easter_egg_id != "mx"):
                pass  # _on_easter_fired already loaded the secret level
            else:
                self._restart_current()
            self._gameplay_blocked = False

        self._animator.tween(self.DEATH_DURATION, tick_player, easing=lambda t: t)
        self._animator.tween(0.4, tick_vignette, easing=lambda t: t)
        self._animator.tween(self.DEATH_DURATION, lambda t: None,
                             on_complete=reset_after_death,
                             easing=lambda t: t)
        # Larger screen shake.
        if self.game is not None:
            self.game.display.add_shake(amplitude_px=4, duration=0.2)
        # Duck music for the duration of the fall.
        audio().duck(amount=0.4, duration=self.DEATH_DURATION)

    def _advance_level(self) -> None:
        if self._level_index < len(self._manifest):
            self._load_level(self._level_index + 1)
        else:
            self._finish()

    def _finish(self) -> None:
        if self.game is None:
            return
        hours, rem = divmod(self._elapsed, 3600)
        minutes, seconds = divmod(rem, 60)
        stats = FinalStats(seconds=seconds, minutes=int(minutes),
                           hours=int(hours), deaths=self._deaths)
        profile = self._progression.profile if self._progression is not None else None
        self.game.transition_replace(CreditsScene(stats, profile=profile))

    # ---------- Frame ----------

    def update(self, dt: float) -> None:
        self._elapsed += dt
        if self._progression is not None:
            self._progression.tick(dt)
        self._animator.tick(dt)
        self._particles.update(dt)
        self._tile_flashes.update(dt)
        if self._hud is not None:
            self._hud.update(dt)
        audio().tick_duck(dt)
        # Update goal pulse state.
        self._update_goal_pulse(dt)
        self._poll_held_direction()
        if self._move_cooldown > 0:
            self._move_cooldown = max(0.0, self._move_cooldown - dt)
        # Auto-repeat for held arrows: only when not animating, not blocked,
        # and the cooldown has elapsed since the last move.
        if (self._held_direction is not None
                and self._player is not None
                and not self._player.is_animating
                and not self._gameplay_blocked
                and self._move_cooldown <= 0):
            self._on_move(self._held_direction)

    def _update_goal_pulse(self, dt: float) -> None:
        """Pulse the goal tile when the player can finish the level."""
        if self._instance is None or self._destruction is None:
            self._goal_pulse_active = False
            return
        threshold_met = (self._destruction.tiles_destroyed
                          >= self._instance.total_progress_tiles)
        self._goal_pulse_active = threshold_met
        if threshold_met:
            self._goal_pulse_phase = (self._goal_pulse_phase + dt) % self.GOAL_PULSE_PERIOD

    def _draw_goal_pulse(self, surface: pygame.Surface) -> None:
        if not self._goal_pulse_active or self._instance is None:
            return
        # Find every goal tile in the live cells dict.
        import math
        scale = 1.0 + self.GOAL_PULSE_AMPLITUDE * math.sin(
            2 * math.pi * self._goal_pulse_phase / self.GOAL_PULSE_PERIOD)
        for stack in self._instance.cells.values():
            for tile in stack:
                if not tile.spec.is_goal:
                    continue
                w = int(tile.image.get_width() * scale)
                h = int(tile.image.get_height() * scale)
                if w <= 0 or h <= 0:
                    continue
                scaled = pygame.transform.scale(tile.image, (w, h))
                rect = scaled.get_rect(center=tile.rect.center)
                surface.blit(scaled, rect)

    def _poll_held_direction(self) -> None:
        """Read current arrow-key state and remember the held direction."""
        for action, direction in (("MOVE_UP", "UP"),
                                  ("MOVE_DOWN", "DOWN"),
                                  ("MOVE_LEFT", "LEFT"),
                                  ("MOVE_RIGHT", "RIGHT")):
            if self._input.is_pressed(action):
                self._held_direction = direction
                return
        self._held_direction = None

    def draw(self, surface: pygame.Surface) -> None:
        surface.fill(constants.WHITE)
        if self._background is not None:
            surface.blit(self._background, (0, 0))
        if self._instance is not None:
            self._instance.object_group.draw(surface)
            # Connecting line between living teleporters so the pairing reads.
            alive_tels = [t for t in self._instance.teleporters if t.alive()]
            effects.draw_teleporter_link(surface, alive_tels)
            # Goal pulse drawn over the goal tile when completable.
            self._draw_goal_pulse(surface)
        # Tile flashes between tiles and player so the flash sits over the
        # destroyed tile's last visual position.
        self._tile_flashes.draw(surface)
        self._draw_player(surface)
        # Particles last so they always read above gameplay sprites.
        self._particles.draw(surface)
        # Red death vignette on top of gameplay (but below HUD).
        self._red_vignette.draw(surface)
        # HUD on top of everything.
        if self._hud is not None and self._destruction is not None and self._instance is not None:
            best_time, medal = self._best_overlay_for_current_level()
            self._hud.draw(
                surface,
                elapsed_seconds=self._elapsed,
                deaths=self._deaths,
                level_index=self._level_index,
                tiles_destroyed=self._destruction.tiles_destroyed,
                tiles_total=self._instance.total_progress_tiles,
                show_secret_message=(self._easter is not None
                                     and self._easter.state.showing_message),
                best_time_seconds=best_time,
                best_medal=medal,
            )

    def _draw_player(self, surface: pygame.Surface) -> None:
        """Render the player applying transient death-sequence transforms."""
        if self._player is None:
            return
        # Fast path: no transforms needed.
        if (self._player_alpha == 255 and self._player_rotation == 0
                and self._player_y_offset == 0):
            self._player_group.draw(surface)
            return
        img = self._player.image
        if self._player_rotation != 0:
            img = pygame.transform.rotate(img, self._player_rotation)
        if self._player_alpha != 255:
            img = img.copy()
            img.set_alpha(self._player_alpha)
        rect = img.get_rect(center=self._player.rect.center)
        rect.y += int(self._player_y_offset)
        surface.blit(img, rect)

    BEST_OVERLAY_DURATION = 2.0

    def _best_overlay_for_current_level(self) -> tuple[float | None, str | None]:
        """Returns (best_time, medal) only for the first 2s after a level loads."""
        if (self._progression is None or self._instance is None
                or self._current_level_filename is None):
            return None, None
        if self._elapsed - self._level_loaded_at > self.BEST_OVERLAY_DURATION:
            return None, None
        record = self._progression.best_for(self._current_level_filename)
        if record is None or record.best_time_seconds is None:
            return None, None
        medal = self._progression.medal_for(
            self._instance.level.par_seconds, record.best_time_seconds)
        return record.best_time_seconds, medal
