"""T193 (F190): the AI's buyer search for a listed player: 06E8:2BA1 with 2B23, and the attempt loop of 3A1D."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t193_check", ROOT / "runs/T193/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_and_tables_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_room_is_capacity_at_least_the_size():
    assert check.has_room(0, 19) and not check.has_room(0, 20)       # level 0: 19
    assert check.has_room(5, 14) and not check.has_room(5, 15)       # level 5: 14
    assert check.has_room(6, 18) and not check.has_room(6, 19)
    assert not check.has_room(7, 1)                                  # level 7 has no capacity


def test_the_rating_window_is_centred_on_the_rank_and_the_rating():
    # |0xB1 - rank - (rating - 0x50)| < 12
    assert check.in_window(rank=100, rating=0x50 + 0xB1 - 100)       # the centre
    assert check.in_window(100, 0x50 + 0xB1 - 100 + 11)
    assert not check.in_window(100, 0x50 + 0xB1 - 100 + 12)
    assert check.in_window(100, 0x50 + 0xB1 - 100 - 11)
    assert not check.in_window(100, 0x50 + 0xB1 - 100 - 12)


def test_the_position_is_searched_in_the_thirteen_bytes_of_the_row():
    row = 18
    wanted = {check.DS[0x9404 + 14 * row + k] for k in range(1, 14)}
    assert all(check.wanted_position(row, q) for q in wanted)
    assert not all(check.wanted_position(row, q) for q in range(14))        # a row misses a position
    assert not check.wanted_position(row, 99)


def test_the_position_quota_is_strict():
    assert check.quota_free(0, 2) and not check.quota_free(0, 3)             # DS:0362[0] = 3
    assert check.quota_free(2, 4) and not check.quota_free(2, 5)             # DS:0362[2] = 5
    assert check.quota_free(13, 3) and not check.quota_free(13, 4)


def test_the_attempts_by_owner_and_week():
    assert check.attempts(True, 0) == 9 and check.attempts(True, 40) == 9
    assert check.attempts(False, 4) == 2 and check.attempts(False, 0) == 2
    assert check.attempts(False, 5) == 1 and check.attempts(False, 30) == 1


def test_the_transfers_of_the_saves_pass_and_the_changed_readings_do_not():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    found = check.transfers(gs)
    base = check.survey(found)
    assert base["all"] == base["n"] > 50
    assert check.survey(found, width=11)["all"] < base["n"]
    assert check.survey(found, centre=0xB0)["all"] < base["n"]
    assert check.survey(found, strict=True)["all"] < base["n"]
