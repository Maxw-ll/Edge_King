"""Verifies that the tile registry covers all level grid characters and that
the semantics of each tile code match the original game rules.
"""
from game.tiles import TILE_STACKS, stack_for


def test_all_legacy_codes_present():
    for code in "012345":
        assert code in TILE_STACKS, code


def test_void_is_empty_stack():
    assert stack_for("0") == ()


def test_white_single_destructible_counts():
    stack = stack_for("1")
    assert len(stack) == 1
    assert stack[0].destructible
    assert stack[0].counts_for_progress
    assert not stack[0].is_goal


def test_black_is_white_under_black_two_step():
    """Original: '2' draws black on top of white. Player destroys black on first
    leave (no count) then white on second leave (counts).
    """
    stack = stack_for("2")
    assert [t.name for t in stack] == ["white", "black"]
    assert stack[0].counts_for_progress and stack[0].destructible       # white counts
    assert not stack[1].counts_for_progress and stack[1].destructible   # black does not


def test_blue_is_teleporter_destructible_counts():
    spec = stack_for("3")[0]
    assert spec.is_teleporter and spec.destructible and spec.counts_for_progress


def test_red_is_goal_not_destructible():
    spec = stack_for("4")[0]
    assert spec.is_goal and not spec.destructible


def test_spawn_marks_player_start_and_counts():
    spec = stack_for("5")[0]
    assert spec.is_spawn and spec.destructible and spec.counts_for_progress
