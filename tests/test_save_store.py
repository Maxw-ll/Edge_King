"""SaveStore: missing-file load, round-trip, atomicity."""
import json
import os

from engine.save import SaveStore


def test_missing_file_loads_empty(tmp_path):
    store = SaveStore(tmp_path / "save.json")
    assert store.load() == {}


def test_save_and_load_roundtrip(tmp_path):
    store = SaveStore(tmp_path / "save.json")
    payload = {"a": 1, "b": "two", "nested": {"x": [1, 2, 3]}, "f": 1.5}
    store.save(payload)
    assert store.load() == payload


def test_save_overwrites_previous(tmp_path):
    store = SaveStore(tmp_path / "save.json")
    store.save({"v": 1})
    store.save({"v": 2})
    assert store.load() == {"v": 2}


def test_save_creates_parent_directories(tmp_path):
    store = SaveStore(tmp_path / "nested" / "deep" / "save.json")
    store.save({"hi": True})
    assert store.path.exists()


def test_save_does_not_leave_tmp_file(tmp_path):
    store = SaveStore(tmp_path / "save.json")
    store.save({"v": 1})
    siblings = {p.name for p in tmp_path.iterdir()}
    assert siblings == {"save.json"}


def test_corrupt_file_loads_empty(tmp_path):
    path = tmp_path / "save.json"
    path.write_text("not valid json {", encoding="utf-8")
    store = SaveStore(path)
    assert store.load() == {}


def test_save_serializes_as_real_json(tmp_path):
    store = SaveStore(tmp_path / "save.json")
    store.save({"hello": "world"})
    raw = json.loads(store.path.read_text(encoding="utf-8"))
    assert raw == {"hello": "world"}
