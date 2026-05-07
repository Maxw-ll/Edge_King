"""Music playlist + SFX manager.

Owns the per-track volume rules (F2 → 0.18, Sentimental → 0.20, default 0.25)
and the playlist used by the music keys. SFX go through here too so volume
overrides live in one config dict.
"""
from __future__ import annotations

from pathlib import Path

import pygame

from engine import settings
from engine.assets import assets

DEFAULT_MUSIC_VOLUME: float = 0.25

# Music tracks the player can cycle with L/K. Filenames preserve disk casing.
PLAYLIST: tuple[str, ...] = (
    "Space.mp3",
    "Elvis.WAV",
    "Enemy.WAV",
    "I_need_some_sleep.WAV",
    "Another_love.WAV",
    "Radioactive.WAV",
    "The_scientist.WAV",
    "Sentimental.wav",
    "Rick_Morty.WAV",
    "F2.WAV",
    "Touch_Daft_Punk.WAV",
)

# Per-track overrides. Anything not listed gets DEFAULT_MUSIC_VOLUME.
MUSIC_VOLUMES: dict[str, float] = {
    "F2.WAV": 0.18,
    "Sentimental.wav": 0.20,
    "Ressurections.wav": 0.18,
    "Awake.wav": 0.25,
}

# SFX volume rules.
SFX_VOLUMES: dict[str, float] = {
    "Step.wav": 0.18,
    "Teleport.wav": 0.18,
    "FX292.mp3": 0.36,
    "Win.wav": 1.0,
}


class AudioManager:
    def __init__(self) -> None:
        self._current: str | None = None
        self._stopped: bool = False
        # Ducking state (filled in by duck(); ticked by tick_duck()).
        self._duck_base_volume: float = DEFAULT_MUSIC_VOLUME
        self._duck_target_amount: float = 1.0
        self._duck_remaining: float = 0.0
        self._duck_total: float = 0.0

    @property
    def current_track(self) -> str | None:
        return self._current

    @property
    def is_stopped(self) -> bool:
        return self._stopped

    def _music_path(self, name: str) -> Path:
        return settings.MUSIC_DIR / name

    def play_track(self, name: str, fade_ms: int = 0) -> None:
        if fade_ms > 0 and self._current is not None and not self._stopped:
            pygame.mixer.music.fadeout(fade_ms)
        else:
            pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        pygame.mixer.music.load(str(self._music_path(name)))
        pygame.mixer.music.set_volume(MUSIC_VOLUMES.get(name, DEFAULT_MUSIC_VOLUME))
        if fade_ms > 0:
            pygame.mixer.music.play(-1, fade_ms=fade_ms)
        else:
            pygame.mixer.music.play(-1)
        self._current = name
        self._stopped = False

    def stop(self) -> None:
        pygame.mixer.music.stop()
        self._stopped = True

    def toggle_stop(self) -> None:
        if self._stopped:
            if self._current is not None:
                self.play_track(self._current)
        else:
            self.stop()

    def pause(self) -> None:
        """Suspend playback while preserving the current position."""
        if not self._stopped:
            pygame.mixer.music.pause()

    def resume(self) -> None:
        """Resume playback that was suspended by ``pause()``."""
        if not self._stopped:
            pygame.mixer.music.unpause()

    def duck(self, amount: float = 0.4, duration: float = 0.4) -> None:
        """Briefly lower music volume then restore it.

        ``amount`` is the multiplier applied at the trough (0.0 = silent,
        1.0 = no duck). The volume restores linearly over ``duration`` seconds.
        Implementation is timer-driven via the caller's update loop — see
        ``tick_duck``.
        """
        if self._stopped or self._current is None:
            return
        base_vol = MUSIC_VOLUMES.get(self._current, DEFAULT_MUSIC_VOLUME)
        self._duck_base_volume = base_vol
        self._duck_target_amount = max(0.0, min(1.0, amount))
        self._duck_remaining = max(0.0, duration)
        self._duck_total = self._duck_remaining
        # Snap to ducked volume immediately.
        pygame.mixer.music.set_volume(base_vol * self._duck_target_amount)

    def tick_duck(self, dt: float) -> None:
        """Advance the duck-restore curve. Call once per frame."""
        if self._duck_remaining <= 0 or self._current is None:
            return
        self._duck_remaining = max(0.0, self._duck_remaining - dt)
        if self._duck_remaining <= 0:
            # Restored.
            base_vol = MUSIC_VOLUMES.get(self._current, DEFAULT_MUSIC_VOLUME)
            pygame.mixer.music.set_volume(base_vol)
            self._duck_target_amount = 1.0
            self._duck_total = 0.0
            return
        # Linear lerp from ducked volume back to base.
        progress = 1.0 - (self._duck_remaining / self._duck_total) if self._duck_total > 0 else 1.0
        amt = self._duck_target_amount + (1.0 - self._duck_target_amount) * progress
        pygame.mixer.music.set_volume(self._duck_base_volume * amt)

    PLAYLIST_CROSSFADE_MS = 750

    def next_in_playlist(self) -> str:
        idx = PLAYLIST.index(self._current) if self._current in PLAYLIST else -1
        idx = (idx + 1) % len(PLAYLIST)
        track = PLAYLIST[idx]
        self.play_track(track, fade_ms=self.PLAYLIST_CROSSFADE_MS)
        return track

    def prev_in_playlist(self) -> str:
        idx = PLAYLIST.index(self._current) if self._current in PLAYLIST else 0
        idx = (idx - 1) % len(PLAYLIST)
        track = PLAYLIST[idx]
        self.play_track(track, fade_ms=self.PLAYLIST_CROSSFADE_MS)
        return track

    def play_effect(self, name: str, volume_jitter: float = 0.0) -> None:
        """Play a one-shot SFX, optionally with ±jitter on the base volume.

        ``volume_jitter`` is a fraction in [0, 1]; e.g. 0.10 = ±10% randomized
        each call. Used by step SFX to avoid identical-sounding repeats.
        """
        import random
        sound = assets().effect(name)
        base = SFX_VOLUMES.get(name, 1.0)
        if volume_jitter > 0:
            jitter = random.uniform(-volume_jitter, volume_jitter)
            sound.set_volume(max(0.0, min(1.0, base * (1.0 + jitter))))
        else:
            sound.set_volume(base)
        sound.play()


_default: AudioManager | None = None


def audio() -> AudioManager:
    global _default
    if _default is None:
        _default = AudioManager()
    return _default
