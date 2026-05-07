"""Atomic JSON-backed key-value store.

Engine-level so it can be reused for settings or future games. Single file,
single class. Atomic write via tmp + os.replace (atomic on POSIX).
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


def default_save_dir(app_name: str = "edge_king") -> Path:
    """Return the platform-appropriate user data directory.

    Honors XDG_DATA_HOME on Linux; falls back to ~/.local/share/<app> then
    ~/.<app>. Creates the directory if it doesn't exist.
    """
    xdg = os.environ.get("XDG_DATA_HOME")
    if xdg:
        base = Path(xdg)
    else:
        base = Path.home() / ".local" / "share"
        if not base.parent.exists():
            base = Path.home() / f".{app_name}"
            base.parent.mkdir(parents=True, exist_ok=True)
            base.mkdir(exist_ok=True)
            return base
    target = base / app_name
    target.mkdir(parents=True, exist_ok=True)
    return target


class SaveStore:
    """Simple JSON file at a fixed path with atomic save semantics."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def load(self) -> dict[str, Any]:
        if not self.path.exists():
            return {}
        try:
            with self.path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            return data if isinstance(data, dict) else {}
        except (json.JSONDecodeError, OSError):
            return {}

    def save(self, data: dict[str, Any]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self.path)
