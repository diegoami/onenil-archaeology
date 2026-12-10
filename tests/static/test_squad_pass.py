"""T198 (F195): the post-match squad pass: 1998:1897 with 12BE (cards), 0DAE (the form clamp) and the reserves' position reset."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t198_check", ROOT / "runs/T198/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
B = check.bit


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert check.table_errors() == []


def test_set_element_n_is_bit_n_minus_one():
    assert [B(n) for n in (1, 2, 4, 5, 6, 8)] == [1, 2, 8, 0x10, 0x20, 0x80]


def test_a_clean_player_stays_clean_and_the_rating_bit_is_kept():
    assert check.cards_step(0) == 0
    assert check.cards_step(B(1)) == B(1)


def test_a_served_suspension_is_cleared_and_the_marks_n2_n3_are_not_made():
    assert check.cards_step(B(8)) == 0
    assert check.cards_step(B(8) | B(1)) == B(1)
    assert check.cards_step(B(2)) == 0


def test_a_sending_off_suspends_and_keeps_a_yellow():
    assert check.cards_step(B(6)) == B(8)
    assert check.cards_step(B(6) | B(4)) == B(8) | B(4)                      # the red does not clear the yellow
    assert check.cards_step(B(6) | B(8)) == B(8)                              # a served suspension, then the new one


def test_the_first_yellow_is_carried_the_second_suspends():
    assert check.cards_step(B(5)) == B(4)
    assert check.cards_step(B(5) | B(4)) == B(8)
    assert check.cards_step(B(4)) == B(4)                                     # no booking: the carried yellow stays
    assert check.cards_step(B(5) | B(4) | B(8)) == B(8)                       # the old suspension is served, the new one is made
    assert check.cards_step(B(5) | B(6)) == B(8) | B(4)                       # a red and a first yellow


def test_the_form_is_clamped_to_one_to_thirty_two():
    assert check.form_clamp(0) == 1 and check.form_clamp(1) == 1 and check.form_clamp(-3) == 1
    assert check.form_clamp(32) == 32 and check.form_clamp(33) == 32 and check.form_clamp(16) == 16


def test_a_reserve_of_a_computer_club_gets_his_group_as_position():
    assert check.reserve_position(5, 3, 12, human=False) == 3
    assert check.reserve_position(5, 3, 20, human=False) == 3
    assert check.reserve_position(5, 3, 11, human=False) == 5                 # the eleventh slot is a starter
    assert check.reserve_position(5, 3, 12, human=True) == 5                  # the human club keeps his choice


def test_a_goal_needs_an_outfield_group_and_a_strictly_higher_rating_draw():
    assert check.scorer_accepts(1, 4, 5) and not check.scorer_accepts(1, 4, 4) and not check.scorer_accepts(1, 4, 3)
    assert not check.scorer_accepts(0, 1, 100)                                # a goalkeeper never scores


def test_the_saves_hold_the_relations_and_changed_readings_do_not():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    base, gaps = check.survey(gs)
    assert check.refused(base) == []
    assert base["k1_reserves"] > 9000 and base["k5_computer"] > 20000 and base["k6_goals"] > 7000
    for kw in ({"first_reserve": 11}, {"first_reserve": 13}, {"allowed": 0x8B}, {"allowed": 0x88}, {"lo": 0}, {"hi": 31}):
        other, _ = check.survey(gs, **kw)
        assert check.refused(other, kw.get("allowed", 0x89)), kw
