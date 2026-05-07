"""DisplaySettings persistence: load/save/defaults."""
from engine import config


def test_missing_settings_returns_defaults(tmp_path):
    s = config.load(path=tmp_path / "settings.json")
    assert s.width == 800 and s.height == 600 and s.fullscreen is False


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "settings.json"
    config.save(config.DisplaySettings(width=1280, height=720, fullscreen=True), path=path)
    s = config.load(path=path)
    assert s.size == (1280, 720)
    assert s.fullscreen is True


def test_corrupt_settings_returns_defaults(tmp_path):
    path = tmp_path / "settings.json"
    path.write_text("not json {", encoding="utf-8")
    s = config.load(path=path)
    assert s == config.DisplaySettings()
