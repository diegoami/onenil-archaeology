"""T183 (F181): the new-season calendar, 1B55:4019 with 3F0F, 3C82 and 3B99, from the committed listing and tables."""
import importlib.util
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t183_check", ROOT / "runs/T183/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_tables_are_the_committed_dump():
    assert [check.DS[0x1263 + k] for k in range(1, 12)] == list(range(0, 161, 16))
    assert [check.DS[0x126F + w] for w in range(1, 5)] == [28, 15, 4, 12]
    assert [check.DS[0x113C + k] for k in range(4)] == [1, 2, 0, 2]
    assert [check.DS[0x89FD + r] for r in (1, 2, 3, 30)] == [5, 6, 7, 56]
    cells = [check.cell(i, j) for i in range(1, 17) for j in range(1, 17)]
    assert sorted(c for c in cells if c) == sorted(list(range(1, 31)) * 8)      # 240 cells: each round 8 times


def test_the_friendly_rounds_pair_every_club_once_a_week():
    ranks = {c: c for c in range(1, 177)}
    for a in (1, 2, 3):
        pred = check.friendlies(ranks, a)
        assert len(pred) == 4 * 176 and all((c, w) in pred for c in range(1, 177) for w in range(1, 5))
    assert check.ranked_list(ranks, 1) != check.ranked_list(ranks, 3)


def test_the_rules_on_a_model_image_and_on_a_changed_entry():
    n = check.save.SIZE
    img = bytearray(n)
    perm = list(range(1, 177))
    random.Random(7).shuffle(perm)
    for r, c in enumerate(perm, 1):
        img[check.CLUB + (c - 1) * 62 + 0x33] = r
    random.Random(8).shuffle(perm)
    img[check.LIST:check.LIST + 176] = bytes(perm)
    ranks = {c: img[check.CLUB + (c - 1) * 62 + 0x33] for c in range(1, 177)}
    pred = check.friendlies(ranks, 2)
    pred.update(check.league([0] + perm))
    for (c, w), v in pred.items():
        b = check.FIX + (c - 1) * 174 + 3 * (w - 1)
        img[b:b + 3] = bytes(v)
    res = check.rules(bytes(img))
    assert all(not v[1] for v in res.values()) and "friendlies weeks 1-4 (draw a=2)" in res
    assert res["league weeks of the 80 clubs"][0] == 2400
    img[check.FIX + (perm[0] - 1) * 174 + 3 * 4 + 1] ^= 1
    assert check.rules(bytes(img))["league weeks of the 80 clubs"][1]


def test_an_entry_is_home_for_the_first_club_and_away_for_the_second():
    out = {}
    check.entry(5, 9, 7, 0, out)
    assert out == {(5, 7): (0, 9, 1), (9, 7): (0, 5, 0)}
