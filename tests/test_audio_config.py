"""Locks the per-track volume rules carried over from the original."""
from engine.audio import DEFAULT_MUSIC_VOLUME, MUSIC_VOLUMES, PLAYLIST, SFX_VOLUMES


def test_playlist_has_eleven_tracks():
    assert len(PLAYLIST) == 11


def test_legacy_volume_rules():
    # The original main.py forced 0.18 for F2 and 0.20 for Sentimental,
    # default 0.25 for everything else.
    assert MUSIC_VOLUMES["F2.WAV"] == 0.18
    assert MUSIC_VOLUMES["Sentimental.wav"] == 0.20
    assert DEFAULT_MUSIC_VOLUME == 0.25


def test_legacy_sfx_volumes():
    assert SFX_VOLUMES["Step.wav"] == 0.18
    assert SFX_VOLUMES["Teleport.wav"] == 0.18
    assert SFX_VOLUMES["FX292.mp3"] == 0.36


def test_easter_egg_track_is_quiet():
    assert MUSIC_VOLUMES["Ressurections.wav"] == 0.18
