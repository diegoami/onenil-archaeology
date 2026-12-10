"""T196 (F193): the computer clubs' weekly contract pass and market list: 01EF:01B2 with 7B63."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t196_check", ROOT / "runs/T196/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_too_good_is_strictly_above_the_clubs_expectation():
    # p8[4] - 0x60 > 0xB1 - rank
    assert check.too_good(0x60 + 0xB1 - 100 + 1, 100)
    assert not check.too_good(0x60 + 0xB1 - 100, 100)
    assert not check.too_good(0x60 + 0xB1 - 100 - 1, 100)
    assert check.too_good(255, 176) and not check.too_good(0, 1)


def test_a_contract_falls_by_one_and_an_ended_one_stays():
    assert check.week_step(5) == (4, False)
    assert check.week_step(1) == (0, True)
    assert check.week_step(0) == (0, False)


def test_an_ended_contract_is_marked_by_the_draw_or_by_the_rating():
    assert check.ends_listed(0, 100, chance=1)               # the draw alone
    assert check.ends_listed(0x60 + 0xB1 - 100 + 1, 100, chance=0)
    assert not check.ends_listed(0x60 + 0xB1 - 100, 100, chance=0)     # renewed


def test_the_list_takes_a_marked_player_in_the_weeks_of_his_parity():
    assert check.listed_this_week(4, 14) and check.listed_this_week(5, 15)
    assert not check.listed_this_week(4, 15) and not check.listed_this_week(5, 14)
    assert check.listed_this_week(0, 0) and not check.listed_this_week(1, 0)


def test_the_saves_hold_the_relations_and_changed_readings_do_not():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    base = check.survey(gs)
    assert base["c1"] > 10000 and base["c1_bad"] == 0 and base["c3_bad"] == 0 and base["renewed_too_good"] == 0
    assert base["moves_byte8_positive"] == base["moves"]
    for kw in ({"shift": 0x5F}, {"shift": 0x61}, {"step": 2}):
        assert check.survey(gs, **kw) != base
