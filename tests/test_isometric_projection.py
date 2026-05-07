"""Locks the isometric constants (405, 22, 11, 90) and the four step deltas.

Regression guard: every gameplay-visible position depends on these.
"""
from engine.camera import DEFAULT_PROJECTION


def test_origin_maps_to_405_90():
    assert DEFAULT_PROJECTION.grid_to_screen(0, 0) == (405, 90)


def test_first_col_step_matches_legacy():
    assert DEFAULT_PROJECTION.grid_to_screen(1, 0) == (427, 101)


def test_first_row_step_matches_legacy():
    assert DEFAULT_PROJECTION.grid_to_screen(0, 1) == (383, 101)


def test_step_offsets_match_legacy_arrow_deltas():
    # Legacy: K_UP -> (-22, -11), K_DOWN -> (22, 11),
    #         K_LEFT -> (-22, 11), K_RIGHT -> (22, -11)
    cases = {
        "UP": (-22, -11),
        "DOWN": (22, 11),
        "LEFT": (-22, 11),
        "RIGHT": (22, -11),
    }
    for direction, expected in cases.items():
        assert DEFAULT_PROJECTION.step_screen_offset(direction) == expected, direction
