"""Progression: best-time updates, persistence, medal computation."""
from dataclasses import dataclass

from engine import events as evt
from engine.events import EventBus
from engine.save import SaveStore
from game.progression import Profile, Progression, medal_for


@dataclass
class _Lvl:
    name: str = "Test"
    par_seconds: int = 0
    easter_egg_id: str | None = None


def _bus_pair(tmp_path):
    bus = EventBus()
    store = SaveStore(tmp_path / "save.json")
    return bus, store, Progression(bus, store)


def _complete_level(bus: EventBus, prog: Progression, *, level_index: int,
                     time: float, deaths: int) -> None:
    bus.publish(evt.LEVEL_LOADED, level_index=level_index, level=_Lvl())
    prog.tick(time)
    for _ in range(deaths):
        bus.publish(evt.PLAYER_DIED, deaths=0, level_index=level_index, cell=(0, 0))
    bus.publish(evt.LEVEL_COMPLETED)


def test_first_completion_records_best(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    _complete_level(bus, prog, level_index=1, time=12.34, deaths=2)
    rec = prog.best_for("01_level01.json")
    assert rec is not None and rec.completed
    assert rec.completions == 1
    assert rec.best_time_seconds == 12.34
    assert rec.best_deaths == 2


def test_faster_run_replaces_best_time(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    _complete_level(bus, prog, level_index=1, time=20.0, deaths=3)
    _complete_level(bus, prog, level_index=1, time=10.0, deaths=5)
    rec = prog.best_for("01_level01.json")
    assert rec.best_time_seconds == 10.0
    assert rec.best_deaths == 3   # fewer deaths in run 1 still wins
    assert rec.completions == 2


def test_slower_run_does_not_replace_best_time(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    _complete_level(bus, prog, level_index=1, time=10.0, deaths=0)
    _complete_level(bus, prog, level_index=1, time=20.0, deaths=0)
    rec = prog.best_for("01_level01.json")
    assert rec.best_time_seconds == 10.0


def test_total_deaths_accumulates(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    bus.publish(evt.LEVEL_LOADED, level_index=1, level=_Lvl())
    for _ in range(5):
        bus.publish(evt.PLAYER_DIED, deaths=0, level_index=1, cell=(0, 0))
    assert prog.profile.total_deaths == 5


def test_tick_accumulates_total_play_seconds(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    prog.tick(0.5); prog.tick(1.5); prog.tick(2.0)
    assert prog.profile.total_play_seconds == 4.0


def test_secret_level_does_not_record_completion(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    bus.publish(evt.LEVEL_LOADED, level_index=11,
                level=_Lvl(easter_egg_id="mx"))
    prog.tick(5.0)
    bus.publish(evt.LEVEL_COMPLETED)
    assert prog.best_for("secret_mx.json") is None


def test_easter_egg_flag_persists(tmp_path):
    bus, store, prog = _bus_pair(tmp_path)
    bus.publish("easter_egg_fired", level_file="secret_mx.json", music="Ressurections.wav")
    assert prog.profile.easter_egg_discovered is True
    # Reload from disk
    bus2 = EventBus()
    prog2 = Progression(bus2, store)
    assert prog2.profile.easter_egg_discovered is True


def test_persistence_roundtrip(tmp_path):
    bus, store, prog = _bus_pair(tmp_path)
    _complete_level(bus, prog, level_index=1, time=8.0, deaths=1)
    bus2 = EventBus()
    prog2 = Progression(bus2, store)
    rec = prog2.best_for("01_level01.json")
    assert rec is not None and rec.best_time_seconds == 8.0


def test_medal_thresholds():
    assert medal_for(par_seconds=10, time_seconds=9.0) == "gold"
    assert medal_for(par_seconds=10, time_seconds=10.0) == "gold"
    assert medal_for(par_seconds=10, time_seconds=14.0) == "silver"
    assert medal_for(par_seconds=10, time_seconds=15.0) == "silver"
    assert medal_for(par_seconds=10, time_seconds=19.0) == "bronze"
    assert medal_for(par_seconds=10, time_seconds=20.0) == "bronze"
    assert medal_for(par_seconds=10, time_seconds=21.0) is None
    assert medal_for(par_seconds=0, time_seconds=5.0) is None
    assert medal_for(par_seconds=-1, time_seconds=5.0) is None


def test_profile_to_dict_from_dict_roundtrip():
    p = Profile()
    p.total_deaths = 7
    p.total_completions = 3
    p.total_play_seconds = 123.45
    p.easter_egg_discovered = True
    p.levels["01_level01.json"] = type(p).__annotations__  # placeholder, replaced below
    from game.progression import LevelRecord
    p.levels["01_level01.json"] = LevelRecord(
        completed=True, best_time_seconds=9.5, best_deaths=2, completions=4
    )
    raw = p.to_dict()
    p2 = Profile.from_dict(raw)
    assert p2.total_deaths == 7
    assert p2.levels["01_level01.json"].best_time_seconds == 9.5


def test_last_level_index_tracks_loaded_level(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    bus.publish(evt.LEVEL_LOADED, level_index=1, level=_Lvl())
    assert prog.profile.last_level_index == 1
    bus.publish(evt.LEVEL_LOADED, level_index=5, level=_Lvl())
    assert prog.profile.last_level_index == 5


def test_last_level_index_skips_secret(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    bus.publish(evt.LEVEL_LOADED, level_index=11, level=_Lvl())
    bus.publish(evt.LEVEL_LOADED, level_index=11,
                level=_Lvl(easter_egg_id="mx"))
    # Secret load shouldn't change last_level_index
    assert prog.profile.last_level_index == 11


def test_last_level_index_persists(tmp_path):
    bus, store, prog = _bus_pair(tmp_path)
    bus.publish(evt.LEVEL_LOADED, level_index=8, level=_Lvl())
    bus2 = EventBus()
    prog2 = Progression(bus2, store)
    assert prog2.profile.last_level_index == 8


def test_level_deaths_reset_between_levels(tmp_path):
    bus, _store, prog = _bus_pair(tmp_path)
    bus.publish(evt.LEVEL_LOADED, level_index=1, level=_Lvl())
    bus.publish(evt.PLAYER_DIED, deaths=0, level_index=1, cell=(0, 0))
    bus.publish(evt.PLAYER_DIED, deaths=0, level_index=1, cell=(0, 0))
    prog.tick(5.0)
    bus.publish(evt.LEVEL_COMPLETED)
    assert prog.best_for("01_level01.json").best_deaths == 2

    bus.publish(evt.LEVEL_LOADED, level_index=2, level=_Lvl())
    prog.tick(3.0)
    bus.publish(evt.LEVEL_COMPLETED)
    rec = prog.best_for("02_level02.json")
    assert rec is not None and rec.best_deaths == 0
