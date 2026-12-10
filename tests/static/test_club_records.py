"""T194 (F191): the club's best-player records: 1B55:6447 with 6308."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t194_check", ROOT / "runs/T194/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_an_entry_is_replaced_only_by_a_strictly_better_candidate():
    assert check.improves(5, 4) and not check.improves(4, 4) and not check.improves(3, 4)


def test_the_candidates_of_a_player():
    p8 = bytes([1, 0, 0, 0, 0, 9, 0, 3])
    p15 = bytes([0x34, 0x12, 0x78, 0x56] + [0] * 11)
    assert check.tracked(p8, p15) == {0x28: 0x1234, 0x1C: 9, 0x22: 0x5678}
    keeper = bytes([1, 0, 0, 0, 0, 9, 0, 0])
    assert check.tracked(keeper, p15)[0x1C] is None           # a goalkeeper is not tracked for the byte +5 entry


def test_the_slots():
    assert check.SLOTS == (0x1C, 0x22, 0x28)


def test_the_saves_hold_the_relations_and_changed_readings_do_not():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    base = check.survey(gs)
    assert base["entries"] > 500 and base["k1"] == base["k2"] == base["entries"]
    assert base["k3_goalkeepers"] == 0 and base["k4_decreases"] == 0 and base["k5_holders_in_club"] == 0
    assert check.survey(gs, ncl_shift=1) != base
    assert check.survey(gs, pos_byte=6) != base
