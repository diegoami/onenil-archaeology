"""T201 (F198): the European cups' later rounds and the group table's order: 06E8:1384, 1081, 102E, 117C; 01EF:41EC, 3FC3, 40A1; 1B55:4B1C."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t201_check", ROOT / "runs/T201/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def table(spec):
    rows = {i: [0] * 10 for i in range(1, len(spec) + 1)}
    for i, (pts, gf, ga) in spec.items():
        rows[i][1], rows[i][8], rows[i][9] = pts, gf, ga
    return rows


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_quicksort_puts_the_most_points_first():
    o = [1, 2, 3, 4]
    check.quicksort(o, {1: 1, 2: 4, 3: 2, 4: 3}, 1, 4)
    assert o == [2, 4, 3, 1]
    o = [1, 2, 3, 4]
    check.quicksort(o, {1: 1, 2: 4, 3: 2, 4: 3}, 1, 4, descending=False)
    assert o == [1, 3, 4, 2]


def test_the_quicksort_is_not_stable_on_equal_points():
    """Hand trace: [1,2,3,4] all equal: the swaps (1,4), (2,3) give [4,3,2,1]; the halves then swap again: [3,4,1,2]."""
    o = [1, 2, 3, 4]
    check.quicksort(o, {1: 3, 2: 3, 3: 3, 4: 3}, 1, 4)
    assert o == [3, 4, 1, 2]


def test_the_insertion_pass_orders_equal_points_by_goal_difference_then_goals_for():
    rows = table({1: (3, 2, 2), 2: (3, 5, 2), 3: (3, 4, 1), 4: (3, 4, 1)})
    o = [1, 2, 3, 4]
    check.insertion(o, rows, 1, 4)
    assert o == [2, 3, 4, 1]
    o = [1, 2, 3, 4]
    check.insertion(o, rows, 1, 4, gd=False)          # goals for alone: 2 (5), 3 and 4 (4), 1 (2)
    assert o == [2, 3, 4, 1]


def test_the_goal_difference_comes_before_the_goals_for():
    rows = table({1: (3, 9, 8), 2: (3, 3, 0)})         # goal difference 1 against 3; goals for 9 against 3
    o = [1, 2]
    check.insertion(o, rows, 1, 2)
    assert o == [2, 1]
    o = [1, 2]
    check.insertion(o, rows, 1, 2, gd=False)
    assert o == [1, 2]


def test_the_goal_difference_is_a_signed_byte():
    rows = table({1: (3, 130, 0), 2: (3, 0, 0)})       # 130 is -126 as a byte: the second club is ahead
    o = [1, 2]
    check.insertion(o, rows, 1, 2)
    assert o == [2, 1] and check.signed_byte(130) == -126 and check.signed_byte(127) == 127 and check.signed_byte(-1) == -1


def test_more_points_are_never_reordered_by_the_tie_breaks():
    rows = table({1: (4, 0, 9), 2: (3, 9, 0)})
    o = [1, 2]
    check.insertion(o, rows, 1, 2)
    assert o == [1, 2]
    rows = table({1: (3, 0, 0), 2: (4, 9, 0)})        # the insertion pass does not order by points (the quicksort did)
    o = [1, 2]
    check.insertion(o, rows, 1, 2)
    assert o == [1, 2]


def test_a_complete_tie_is_not_swapped():
    rows = table({1: (3, 4, 1), 2: (3, 4, 1)})
    o = [1, 2]
    check.insertion(o, rows, 1, 2)
    assert o == [1, 2]


def test_the_two_groups_are_sorted_apart():
    rows = table({1: (0, 0, 0), 2: (1, 0, 0), 3: (2, 0, 0), 4: (3, 0, 0), 5: (9, 0, 0), 6: (8, 0, 0), 7: (7, 0, 0), 8: (6, 0, 0)})
    o = list(range(1, 9))
    check.sort_41ec(o, rows)
    assert o == [4, 3, 2, 1, 5, 6, 7, 8]


def test_the_final_is_played_by_the_first_of_each_group():
    img = bytearray(check.T189.OFF['DS:DCAE'] + 16)
    for i in range(8):
        img[check.GROUP + i] = 20 + i
    for i, v in enumerate((3, 1, 4, 2, 6, 8, 5, 7)):
        img[check.DCAE + i] = v
    assert check.final_clubs(img) == (22, 25) and check.final_clubs(img, (0, 1)) == (22, 20)


def test_the_second_legs_are_the_weeks_102e_gives():
    assert check.SECOND == {20: 22, 27: 33, 39: 43, 48: 53} and check.WINDOWS[0][2] == 20


def test_the_saved_season_holds_the_relations_and_changed_readings_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    final = path.read_bytes()
    games = check.T189.games() + [("post-league30", final)]
    before = {g[check.GAME]: g for _, g in games}[47]
    base = check.survey(games, final, before)
    assert check.refused(base) == [] and base["sorted_ok"] == 5 and base["second_ok"] == 37 and base["single_ok"] == 1 and base["group_exact"] == 8
    assert base["finalists_ok"] == 1 and base["final_ok"] == 1 and base["record_ok"] == 1
    assert base["exact"] == 80 and base["sel"] == 84 and base["below"] == 0
    for kw in ({"gd": False}, {"gf": False}, {"descending": False}, {"idx": (0, 1)}, {"unit": 3}, {"unit": 5}, {"factor": 1}, {"factor": 3}):
        assert check.refused(check.survey(games, final, before, **kw)), kw
