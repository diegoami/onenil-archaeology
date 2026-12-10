"""T195 (F192): the arrival of a computer club's purchase: 06E8:3576 with 2CEA, 3378 and 346F."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t195_check", ROOT / "runs/T195/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_arrival_takes_the_slot_after_the_last_and_raises_the_size():
    words = [11, 12, 13] + [0] * 17
    w, n = check.arrives(words, 3, 99)
    assert n == 4 and w[:4] == [11, 12, 13, 99] and w[4:] == [0] * 16
    assert words[3] == 0                                     # the input is not changed


def test_the_displaced_player_is_the_last_same_position_teammate():
    pos = {11: 5, 12: 7, 13: 5, 14: 5, 99: 5}
    words = [11, 12, 13, 14, 99] + [0] * 15
    assert check.displaced(words, 5, 99, pos.get) == 14      # from the end, skipping the arrival
    words = [11, 12, 99, 13, 14] + [0] * 15
    assert check.displaced(words, 5, 99, pos.get) == 14
    assert check.displaced([12, 99] + [0] * 18, 2, 99, pos.get) is None   # nobody of his position
    assert check.displaced([99] + [0] * 19, 1, 99, pos.get) is None


def test_only_the_last_slots_up_to_the_size_are_scanned():
    pos = {11: 5, 99: 5, 50: 5}
    words = [11, 99, 0, 50] + [0] * 16                        # an empty slot below the size is skipped; slots above are not seen
    assert check.displaced(words, 3, 99, pos.get) == 11


def test_a_goalkeeper_always_displaces_the_others_by_the_coin():
    assert check.runs_displace(0, 0) and check.runs_displace(0, 1)
    assert check.runs_displace(7, 1) and not check.runs_displace(7, 0)


def test_the_saves_hold_the_relations_and_changed_readings_do_not():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    base = check.survey(gs)
    assert base["n"] > 50 and base["club_is_buyer"] == base["flag_cleared"] == base["n"]
    assert base["keeper_with_mate"] and base["keeper_mate_marked"] == base["keeper_with_mate"]
    assert check.survey(gs, position_byte=6) != base
    assert check.survey(gs, flag_byte=0xC) != base
