"""T199 (F196): the quick result of a computer fixture: 0AB9:E8F3 with D983, D904 and 17C2."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t199_check", ROOT / "runs/T199/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_each_side_loses_a_goal_only_when_both_are_level_zero_and_both_have_more_than_one():
    assert check.shave(2, 2, 0, 0) == (1, 1)
    assert check.shave(5, 3, 0, 0) == (4, 2)
    assert check.shave(2, 1, 0, 0) == (2, 1) and check.shave(1, 2, 0, 0) == (1, 2) and check.shave(1, 1, 0, 0) == (1, 1)
    assert check.shave(3, 3, 0, 1) == (3, 3) and check.shave(3, 3, 1, 0) == (3, 3)      # either club's level byte stops it
    assert check.shave(0, 4, 0, 0) == (0, 4)


def test_the_score_byte_holds_the_listed_clubs_goals_low_and_the_opponents_high():
    assert check.pack(2, 1) == 0x12 and check.unpack(0x12) == (2, 1)
    assert check.unpack(check.pack(7, 8)) == (7, 8) and check.unpack(0) == (0, 0)


def test_a_single_leg_cup_match_needs_a_decider_when_the_score_is_level():
    assert check.decider_needed(3, 8, check.pack(1, 1)) is True
    assert check.decider_needed(4, 23, check.pack(0, 0)) is True
    assert check.decider_needed(3, 8, check.pack(2, 1)) is False and check.decider_needed(4, 23, check.pack(1, 2)) is False


def test_the_finals_of_the_european_cups_are_single_leg_the_other_weeks_are_not():
    assert check.decider_needed(6, 0x39, check.pack(1, 1)) is True and check.decider_needed(7, 0x30, check.pack(2, 2)) is True
    assert check.decider_needed(6, 0x38, check.pack(1, 1)) is None and check.decider_needed(7, 0x31, check.pack(1, 1)) is None
    assert check.decider_needed(6, 0x30, check.pack(1, 1)) is None and check.decider_needed(7, 0x39, check.pack(1, 1)) is None
    assert check.decider_needed(0, 10, check.pack(1, 1)) is None


def test_the_second_legs_map_to_the_first_legs():
    assert [check.first_leg_week(w) for w in (12, 22, 33, 43, 53)] == [10, 20, 27, 39, 48]
    assert check.first_leg_week(10) is None and check.first_leg_week(57) is None


def test_the_coin_gives_status_eight_to_the_listed_club_or_its_opponent():
    assert check.decider_status((0x41, 0x40), True) == (0x81, 0x40)
    assert check.decider_status((0x41, 0x42), True) == (0x81, 0x42)
    assert check.decider_status((0x41, 0x42), False) == (0x41, 0x82)
    assert check.decider_status((0x4F, 0x4F), True) == (0x8F, 0x4F) and check.decider_status((0x4F, 0x4F), False) == (0x4F, 0x8F)


def test_the_saved_season_holds_the_relations_and_changed_readings_do_not():
    path = check.T189.SAVES / "post-league30/SAVE1.1-0"
    if not path.exists():
        pytest.skip("no saves")
    img = path.read_bytes()
    base = check.survey(img)
    assert check.refused(base) == []
    assert base["level0_matches"] == 240 and base["cup_ties"] >= 10 and base["level0_both2"] <= 5 and base["others_both2"] > 100
    for t in (0, 2):
        assert check.refused(check.survey(img, t)), t
