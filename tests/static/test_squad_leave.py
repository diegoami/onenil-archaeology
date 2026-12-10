"""T192 (F189): when a squad slot is refilled or closed: 06E8:2DC6 with 2D45 and 1B55:5C6E."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t192_check", ROOT / "runs/T192/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def squad(n):
    return [100 + k for k in range(1, n + 1)] + [0] * (20 - n)


def test_the_cited_instructions_and_the_quota_table_are_in_the_listing():
    assert check.listing_errors() == [] and check.table_errors() == []


def test_the_keeper_need_is_the_quota_of_the_level_above_the_keepers_left():
    assert check.keeper_need(0, 1) and not check.keeper_need(0, 2)
    assert check.keeper_need(2, 0) and not check.keeper_need(2, 1)
    assert check.keeper_need(6, 1) and not check.keeper_need(6, 2)
    assert not check.keeper_need(7, 0)                       # level 7: no quota


def test_a_small_squad_is_always_refilled_a_big_one_by_the_leavers_byte_and_the_need():
    assert check.refill(13, 5, 9, 2)                         # below 14: refilled, whoever leaves
    assert check.refill(13, 0, 9, 7)
    assert not check.refill(14, 5, 0, 2)                     # an outfield player leaves a squad of 14: no refill
    assert check.refill(14, 0, 0, 2)                         # a goalkeeper, none left, quota 1: refill
    assert not check.refill(14, 0, 1, 2)                     # one is left
    assert check.refill(14, 0, 1, 0) and not check.refill(14, 0, 2, 0)    # quota 2
    assert not check.refill(20, 0, 0, 7)                     # level 7 never needs one


def test_a_starter_is_replaced_by_the_picked_substitute_and_the_gap_closed():
    w, n, promoted = check.close(squad(15), 15, 3, picked=13)
    assert n == 14 and promoted == 13
    assert w[2] == 113                                       # the substitute takes the starter's slot
    assert w[12] == 114 and w[13] == 115 and w[14:] == [0] * 6   # the later words moved down
    assert check.compacted(w, n)


def test_a_player_beyond_the_eleventh_slot_just_closes_the_gap():
    w, n, promoted = check.close(squad(15), 15, 13, picked=None)
    assert promoted is None and n == 14
    assert w[:12] == squad(15)[:12] and w[12:14] == [114, 115] and w[14:] == [0] * 6
    w, n, _ = check.close(squad(15), 15, 15)
    assert n == 14 and w[:14] == squad(15)[:14] and w[14] == 0


def test_a_zero_pick_takes_the_last_filled_slot_from_the_twelfth():
    w, n, promoted = check.close(squad(16), 16, 5, picked=0)
    assert promoted == 16 and w[4] == 116 and n == 15 and check.compacted(w, n)
    w, n, promoted = check.close(squad(14), 14, 11, picked=None)
    assert promoted == 14 and w[10] == 114


def test_the_slot_twelve_is_a_substitute_and_the_slot_eleven_a_starter():
    _, _, promoted = check.close(squad(15), 15, 11, picked=12)
    assert promoted == 12
    _, _, promoted = check.close(squad(15), 15, 12, picked=None)
    assert promoted is None


def test_with_no_substitute_the_original_has_no_defined_result():
    with pytest.raises(ValueError):
        check.close(squad(11), 11, 3, picked=0)


def test_the_counts_depend_on_the_quota_table_in_the_saves():
    gs = sorted(check.T189.games() if check.T189.SAVES.exists() else [], key=lambda g: g[1][check.GAME])
    if not gs:
        pytest.skip("no saves")
    base = check.survey(gs)[0]
    for kw in ({"bound": 16}, {"quota": [0] * 8}, {"quota": [2] * 8}, {"quota": [x + 1 for x in check.QUOTA]}):
        assert check.survey(gs, **kw)[0] != base


def test_the_substitute_in_slot_twelve_closes_its_own_gap():
    w, n, promoted = check.close(squad(14), 14, 3, picked=12)
    assert promoted == 12 and n == 13 and w[2] == 112
    assert w[11:13] == [113, 114] and w[13:] == [0] * 7 and check.compacted(w, n)


def test_the_scan_for_a_substitute_starts_at_the_twelfth_slot():
    w = squad(14)
    for k in range(13, 15):
        w[k - 1] = 0                                         # only slot 12 is filled beyond the starters
    w, n, promoted = check.close(w, 14, 2, picked=0)
    assert promoted == 12 and w[1] == 112
