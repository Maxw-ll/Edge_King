"""Every level file in the manifest (and the secret) must load and validate."""
from game.level import LevelLoader, validate
from game.tiles import TILE_STACKS


def test_manifest_lists_30_levels():
    loader = LevelLoader()
    manifest = loader.load_manifest()
    assert len(manifest) == 30


def test_every_manifest_level_validates():
    loader = LevelLoader()
    for filename in loader.load_manifest():
        level = loader.load(filename)
        validate(level)


def test_secret_level_validates():
    loader = LevelLoader()
    secret = loader.load("secret_mx.json")
    assert secret.easter_egg_id == "mx"
    validate(secret)


def test_every_grid_char_is_known_tile_code():
    loader = LevelLoader()
    seen = set()
    for filename in loader.load_manifest() + ["secret_mx.json"]:
        for line in loader.load(filename).grid:
            seen.update(line)
    unknown = seen - set(TILE_STACKS)
    assert not unknown, f"unknown tile codes: {unknown}"
