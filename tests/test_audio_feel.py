"""Audio polish: crossfade, ducking, step SFX volume jitter."""
from unittest.mock import MagicMock, patch

import pygame

from engine.audio import AudioManager, MUSIC_VOLUMES, SFX_VOLUMES


def test_play_track_with_fade_ms_calls_fadeout_then_play():
    am = AudioManager()
    # First play to set _current.
    am.play_track("Space.mp3")
    with patch("pygame.mixer.music.fadeout") as fade, \
         patch("pygame.mixer.music.unload"), \
         patch("pygame.mixer.music.load"), \
         patch("pygame.mixer.music.set_volume"), \
         patch("pygame.mixer.music.play") as play:
        am.play_track("Sentimental.wav", fade_ms=500)
        fade.assert_called_once_with(500)
        play.assert_called_once_with(-1, fade_ms=500)


def test_play_track_without_fade_does_not_fadeout():
    am = AudioManager()
    am.play_track("Space.mp3")
    with patch("pygame.mixer.music.fadeout") as fade, \
         patch("pygame.mixer.music.unload"), \
         patch("pygame.mixer.music.load"), \
         patch("pygame.mixer.music.set_volume"), \
         patch("pygame.mixer.music.play"):
        am.play_track("Sentimental.wav", fade_ms=0)
        fade.assert_not_called()


def test_next_in_playlist_uses_crossfade():
    am = AudioManager()
    am.play_track("Space.mp3")
    with patch.object(am, "play_track") as inner:
        am.next_in_playlist()
        inner.assert_called_once()
        kwargs = inner.call_args.kwargs
        assert kwargs.get("fade_ms") == AudioManager.PLAYLIST_CROSSFADE_MS


def test_prev_in_playlist_uses_crossfade():
    am = AudioManager()
    am.play_track("Space.mp3")
    with patch.object(am, "play_track") as inner:
        am.prev_in_playlist()
        kwargs = inner.call_args.kwargs
        assert kwargs.get("fade_ms") == AudioManager.PLAYLIST_CROSSFADE_MS


def test_duck_drops_volume_then_restores():
    am = AudioManager()
    am.play_track("Space.mp3")
    base = MUSIC_VOLUMES.get("Space.mp3", 0.25)
    with patch("pygame.mixer.music.set_volume") as setv:
        am.duck(amount=0.5, duration=0.3)
        # Initial set_volume called with halved volume.
        last_call_arg = setv.call_args.args[0]
        assert last_call_arg < base
    # After full duration, volume is back to base.
    with patch("pygame.mixer.music.set_volume") as setv:
        am.tick_duck(0.31)
        assert any(call.args[0] == base for call in setv.call_args_list)


def test_step_volume_jitter_varies_volume():
    am = AudioManager()
    sound = MagicMock()
    with patch("engine.audio.assets") as assets_mod:
        assets_mod.return_value.effect.return_value = sound
        seen = set()
        for _ in range(50):
            am.play_effect("Step.wav", volume_jitter=0.30)
            # Capture the volume passed to set_volume.
            seen.add(round(sound.set_volume.call_args.args[0], 4))
        # With 50 trials and ±30% jitter, we should see many distinct values.
        assert len(seen) > 5


def test_zero_jitter_uses_base_volume():
    am = AudioManager()
    sound = MagicMock()
    with patch("engine.audio.assets") as assets_mod:
        assets_mod.return_value.effect.return_value = sound
        am.play_effect("Step.wav", volume_jitter=0.0)
        sound.set_volume.assert_called_once_with(SFX_VOLUMES["Step.wav"])
