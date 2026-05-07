"""Player profile + lifetime stats, persisted via SaveStore.

Subscribes to the gameplay event bus and updates the on-disk save file
whenever something noteworthy happens: a level completes, the player dies,
the easter egg fires.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

from engine import events as evt
from engine.events import EventBus
from engine.save import SaveStore


PROFILE_VERSION = 1


@dataclass
class LevelRecord:
    completed: bool = False
    best_time_seconds: float | None = None
    best_deaths: int | None = None
    completions: int = 0


@dataclass
class Profile:
    version: int = PROFILE_VERSION
    total_deaths: int = 0
    total_play_seconds: float = 0.0
    total_completions: int = 0
    easter_egg_discovered: bool = False
    last_level_index: int = 1
    levels: dict[str, LevelRecord] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "total_deaths": self.total_deaths,
            "total_play_seconds": self.total_play_seconds,
            "total_completions": self.total_completions,
            "easter_egg_discovered": self.easter_egg_discovered,
            "last_level_index": self.last_level_index,
            "levels": {k: asdict(v) for k, v in self.levels.items()},
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Profile":
        if not raw:
            return cls()
        levels_raw = raw.get("levels", {})
        levels = {k: LevelRecord(**v) for k, v in levels_raw.items()
                  if isinstance(v, dict)}
        return cls(
            version=int(raw.get("version", PROFILE_VERSION)),
            total_deaths=int(raw.get("total_deaths", 0)),
            total_play_seconds=float(raw.get("total_play_seconds", 0.0)),
            total_completions=int(raw.get("total_completions", 0)),
            easter_egg_discovered=bool(raw.get("easter_egg_discovered", False)),
            last_level_index=int(raw.get("last_level_index", 1)),
            levels=levels,
        )


def medal_for(par_seconds: float, time_seconds: float) -> str | None:
    """Returns 'gold' / 'silver' / 'bronze' / None.

    par_seconds <= 0 means the level has no par configured (no medal).
    """
    if par_seconds is None or par_seconds <= 0:
        return None
    if time_seconds <= par_seconds:
        return "gold"
    if time_seconds <= par_seconds * 1.5:
        return "silver"
    if time_seconds <= par_seconds * 2:
        return "bronze"
    return None


class Progression:
    """Bridges the EventBus to a persisted Profile."""

    def __init__(self, bus: EventBus, store: SaveStore) -> None:
        self.bus = bus
        self.store = store
        self.profile: Profile = Profile.from_dict(store.load())
        self._current_filename: str | None = None
        self._level_elapsed: float = 0.0
        self._level_deaths: int = 0
        self._last_completion_was_new_best: bool = False
        bus.subscribe(evt.LEVEL_LOADED, self._on_level_loaded)
        bus.subscribe(evt.LEVEL_COMPLETED, self._on_level_completed)
        bus.subscribe(evt.PLAYER_DIED, self._on_player_died)
        bus.subscribe("easter_egg_fired", self._on_easter)

    # ---------- Public API ----------

    def tick(self, dt: float) -> None:
        self._level_elapsed += dt
        self.profile.total_play_seconds += dt

    def best_for(self, filename: str) -> LevelRecord | None:
        return self.profile.levels.get(filename)

    def medal_for(self, par_seconds: float, time_seconds: float) -> str | None:
        return medal_for(par_seconds, time_seconds)

    @property
    def current_level_elapsed(self) -> float:
        return self._level_elapsed

    @property
    def last_completion_was_new_best(self) -> bool:
        return self._last_completion_was_new_best

    # ---------- Event handlers ----------

    def _on_level_loaded(self, *, level_index: int, level, **_: object) -> None:
        # Track filename so we know which record to update on completion.
        from game.level import LevelLoader  # avoid import cycle at module load
        is_secret = getattr(level, "easter_egg_id", None) == "mx"
        loader = LevelLoader()
        try:
            manifest = loader.load_manifest()
            if is_secret:
                self._current_filename = "secret_mx.json"
            elif 1 <= level_index <= len(manifest):
                self._current_filename = manifest[level_index - 1]
            else:
                self._current_filename = None
        except Exception:
            self._current_filename = None
        self._level_elapsed = 0.0
        self._level_deaths = 0
        self._last_completion_was_new_best = False
        # Persist the last *regular* level the player was on so the menu's
        # Continue button can resume there. Secret level is skipped.
        if not is_secret and self.profile.last_level_index != level_index:
            self.profile.last_level_index = level_index
            self._save()

    def _on_player_died(self, **_: object) -> None:
        self._level_deaths += 1
        self.profile.total_deaths += 1
        self._save()

    def _on_level_completed(self, **_: object) -> None:
        if not self._current_filename:
            return
        # Don't record completions for the easter-egg level.
        if self._current_filename == "secret_mx.json":
            return
        rec = self.profile.levels.get(self._current_filename) or LevelRecord()
        rec.completed = True
        rec.completions += 1
        new_best = False
        if rec.best_time_seconds is None or self._level_elapsed < rec.best_time_seconds:
            rec.best_time_seconds = self._level_elapsed
            new_best = True
        if rec.best_deaths is None or self._level_deaths < rec.best_deaths:
            rec.best_deaths = self._level_deaths
        self.profile.levels[self._current_filename] = rec
        self.profile.total_completions += 1
        self._last_completion_was_new_best = new_best
        self._save()

    def _on_easter(self, **_: object) -> None:
        if not self.profile.easter_egg_discovered:
            self.profile.easter_egg_discovered = True
            self._save()

    def _save(self) -> None:
        self.store.save(self.profile.to_dict())
