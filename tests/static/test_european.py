"""T200 (F197): the European cups' advance test and the European Cup's group stage: 1B55:1ADA, 06E8:120B, 1B55:24C3, 3B99."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t200_check", ROOT / "runs/T200/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_a_higher_aggregate_goes_through_a_lower_one_does_not():
    assert check.advances(3, 2, 0, 5, False) and not check.advances(2, 3, 5, 0, True)
    assert check.advances(1, 0, 0, 0, False) and not check.advances(0, 1, 0, 0, True)


def test_a_level_aggregate_goes_to_the_club_with_more_away_goals():
    assert check.advances(2, 2, 1, 0, False) and not check.advances(2, 2, 0, 1, True)
    assert check.advances(0, 0, 3, 2, False) and not check.advances(0, 0, 2, 3, True)


def test_a_full_tie_goes_to_the_club_the_decider_marked_with_eight():
    assert check.advances(2, 2, 1, 1, True) and not check.advances(2, 2, 1, 1, False)
    assert check.advances(0, 0, 0, 0, True) and not check.advances(0, 0, 0, 0, False)


def test_without_the_away_goals_rule_a_level_aggregate_goes_to_the_marked_club_only():
    assert not check.advances(2, 2, 1, 0, False, away_rule=False) and check.advances(2, 2, 1, 0, True, away_rule=False)


def test_a_home_win_is_two_points_a_home_win_and_an_away_loss():
    a, b = check.group_update([0] * 10, [0] * 10, 2, 1)
    assert a == [1, 2, 1, 0, 0, 0, 0, 0, 2, 1] and b == [1, 0, 0, 0, 0, 0, 0, 1, 1, 2]


def test_an_away_win_is_two_points_for_the_visitor_and_a_home_loss():
    a, b = check.group_update([0] * 10, [0] * 10, 0, 3)
    assert a == [1, 0, 0, 0, 0, 0, 1, 0, 0, 3] and b == [1, 2, 0, 1, 0, 0, 0, 0, 3, 0]


def test_a_draw_is_a_point_each_a_home_and_an_away_draw():
    a, b = check.group_update([0] * 10, [0] * 10, 1, 1)
    assert a == [1, 1, 0, 0, 1, 0, 0, 0, 1, 1] and b == [1, 1, 0, 0, 0, 1, 0, 0, 1, 1]
    a, b = check.group_update([1, 2, 1, 0, 0, 0, 0, 0, 5, 4], [2, 3, 0, 1, 1, 0, 0, 0, 3, 3], 0, 0)
    assert a[0] == 2 and a[1] == 3 and a[8] == 5 and b[0] == 3 and b[1] == 4 and b[9] == 3


def test_the_schedule_has_each_ordered_pair_once_two_matches_a_week():
    weeks = {(i, j): check.fixture_week(i, j) for i in range(1, 5) for j in range(1, 5)}
    assert all(weeks[(i, i)] is None for i in range(1, 5))
    played = [w for w in weeks.values() if w]
    assert sorted(played) == sorted(list(check.GROUP_WEEKS) * 2) and len(played) == 12
    assert all(weeks[(i, j)] != weeks[(j, i)] for i in range(1, 5) for j in range(1, 5) if i != j)
    assert [weeks[(1, j)] for j in (2, 3, 4)] == [48, 27, 53] and [weeks[(2, j)] for j in (1, 3, 4)] == [33, 39, 43]
    assert [weeks[(3, j)] for j in (1, 2, 4)] == [43, 53, 33] and [weeks[(4, j)] for j in (1, 2, 3)] == [39, 27, 48]


def test_a_group_fixture_has_the_first_club_home_and_its_opponent_away():
    assert check.fixture_venues(0) == (1, 0) and check.fixture_venues(1) == (2, 2)


def test_the_saved_season_holds_the_relations_and_changed_readings_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    img = path.read_bytes()
    base = check.survey(img)
    assert check.refused(base) == [] and base["ties"] == 84 and base["ties_away"] == 9 and base["e4_played"] == 24
    for kw in ({"away_rule": False}, {"points": 3}):
        assert check.refused(check.survey(img, **kw)), kw
