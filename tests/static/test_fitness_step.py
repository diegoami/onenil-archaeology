"""T197 (F194): the weekly fitness and injury step: 1998:14A5, 13F9 and the clamp 11EC."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t197_check", ROOT / "runs/T197/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []
    assert check.table_errors() == []


def test_the_clamp_keeps_one_to_the_cap():
    assert check.clamp(-5, 20, 20, 0) == 1 and check.clamp(0, 20, 20, 0) == 1 and check.clamp(1, 20, 20, 0) == 1
    assert check.clamp(40, 20, 20, 255) == 32                  # the first cap (age not above rating + 3)
    assert check.clamp(31, 20, 20, 255) == 31 and check.clamp(32, 20, 20, 255) == 32


def test_an_age_above_the_rating_plus_three_has_the_cap_of_25():
    assert check.clamp(40, 24, 20, 255) == 25 and check.clamp(40, 23, 20, 255) == 32
    assert check.clamp(40, 18, 14, 0) == 25                    # 18 > 14 + 3, not above 19: only the 25 applies
    assert check.clamp(40, 18, 15, 0) == 32                    # 18 > 15 + 3 is false
    assert check.clamp(26, 18, 14, 0) == 25 and check.clamp(25, 18, 14, 0) == 25


def test_the_physio_caps_players_above_nineteen_only():
    assert check.clamp(40, 20, 20, 0) == 27 and check.clamp(40, 20, 20, 31) == 27
    assert check.clamp(40, 20, 20, 32) == 28 and check.clamp(40, 20, 20, 255) == 32
    assert check.clamp(40, 20, 20, 160) == 32 and check.clamp(40, 20, 20, 128) == 31
    assert check.clamp(40, 19, 19, 0) == 32                    # nineteen is not above the limit
    assert check.clamp(40, 20, 20, 0) == 27 and check.clamp(40, 21, 21, 0) == 27


def test_the_physio_cap_combines_with_the_age_cap_by_the_lower():
    assert check.clamp(40, 30, 20, 255) == 25 and check.clamp(40, 30, 20, 0) == 25
    assert check.clamp(40, 22, 22, 0) == 27                    # the physio cap alone


def test_a_rested_player_gains_and_is_lifted_to_nineteen_five():
    # branch 0: v + r2 - r3, then +1 below 25 (0x19)
    assert check.rest_step(10, 20, 20, 255, r3=1, r2=1) == 11      # 10 + 0, then +1
    assert check.rest_step(10, 20, 20, 255, r3=3, r2=1) == 9       # 10 - 2, then +1
    assert check.rest_step(24, 20, 20, 255, r3=1, r2=1) == 25
    assert check.rest_step(25, 20, 20, 255, r3=1, r2=1) == 25     # not below 25: no extra one
    assert check.rest_step(26, 20, 20, 255, r3=1, r2=2) == 27
    assert check.rest_step(1, 20, 20, 255, r3=3, r2=1) == 2        # clamped to 1 first, then +1


def test_a_player_who_played_gains_up_to_seven_and_loses_up_to_one():
    assert check.play_step(10, 20, 20, 255, r2=1, r8=8) == 17
    assert check.play_step(10, 20, 20, 255, r2=2, r8=1) == 9
    assert check.play_step(31, 20, 20, 255, r2=1, r8=8) == 32      # clamped
    assert check.play_step(1, 20, 20, 255, r2=2, r8=1) == 1


def test_an_injured_player_loses_fitness_and_counts_down():
    assert check.injury_step(20, 5, 20, 20, 255, r2=1, r8=8, rd=1) == (13, 4, False)
    assert check.injury_step(20, 5, 20, 20, 255, r2=2, r8=1, rd=1) == (21, 4, False)
    assert check.injury_step(3, 1, 20, 20, 255, r2=1, r8=8, rd=1) == (1, 0, True)
    assert check.injury_step(20, 3, 20, 20, 255, r2=1, r8=1, rd=7) == (20, 0, True)   # not below 0
    assert check.injury_step(20, 2, 20, 20, 255, r2=1, r8=1, rd=1) == (20, 1, False)  # a counter of 1 is still injured


def test_the_saves_hold_the_relations_and_changed_readings_do_not():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    base, over = check.survey(gs)
    assert base["h1_bad"] == 0 and base["h2_under"] == 0 and base["h2_over"] == 3 and base["on_cap"] > 15000
    assert base["h4_too_fast"] == 0 and base["h4_rises_unexplained"] == 0 and base["h5_rise_over_g"] == 0
    assert 2.5 <= base["h5_fall"] / base["h5_weeks"] <= 3.5
    for kw in ({"caps": [31, 25]}, {"caps": [32, 24]}, {"base": 26}, {"base": 28}, {"young": 20}, {"shift": 4}, {"shift": 6}):
        other, _ = check.survey(gs, **kw)
        assert other != base, kw
    assert check.survey(gs, plus=0)[0]["h4_too_fast"] > 0
