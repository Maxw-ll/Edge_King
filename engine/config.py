"""Display settings persistence (separate from gameplay save.json)."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path

from engine import settings
from engine.save import SaveStore, default_save_dir


SETTINGS_FILENAME = "settings.json"


@dataclass
class DisplaySettings:
    width: int = 800
    height: int = 600
    fullscreen: bool = False

    @property
    def size(self) -> tuple[int, int]:
        return (self.width, self.height)


def _store(path: Path | None = None) -> SaveStore:
    target = path if path is not None else default_save_dir() / SETTINGS_FILENAME
    return SaveStore(target)


def load(path: Path | None = None) -> DisplaySettings:
    raw = _store(path).load()
    if not raw:
        return DisplaySettings()
    try:
        return DisplaySettings(
            width=int(raw.get("width", 800)),
            height=int(raw.get("height", 600)),
            fullscreen=bool(raw.get("fullscreen", False)),
        )
    except (TypeError, ValueError):
        return DisplaySettings()


def save(s: DisplaySettings, path: Path | None = None) -> None:
    _store(path).save(asdict(s))
