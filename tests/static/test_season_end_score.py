"""T182 (F180): the season-end club score and its rank, 01EF:25FD with 25BC and 22CE, from the committed listing."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t182_check", ROOT / "runs/T182/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_tables_are_the_committed_dump():
    assert check.T == [0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 16]
    assert [e for e in range(256) if check.member(0x232, e)] == [30, 31, 32, 46, 47, 48, 62, 63, 64]
    assert [e for e in range(256) if check.member(0x252, e)] == [33, 34, 35, 49, 50, 51, 65, 66, 67]
    assert check.DS[0xE69 + 9] == 100 and check.DS[0xE69 + 1] == 50


def test_the_value_added_by_position():
    assert check.adds(1, True, 9) == (0x80, 0x88) and check.adds(1, False, 3) == (0x80, 0x90)
    assert check.adds(30, True, 9) == (0x81 - 30 - 6,) * 2          # the last three of the second level lose 6
    assert check.adds(33, True, 9) == (0x81 - 33 + 6,) * 2          # the first three of the third gain 6
    assert check.adds(40, False, 3) == (0x81 - 40,) * 2             # no draw between 17 and 80
    assert check.adds(90, True, 9) == (0x81 - 90,) * 2 and check.adds(90, False, 9) == (100, 116)
    assert check.adds(120, True, 9) == (100, 116) and check.adds(120, False, 200) == (0x61, 0x61 + 16)


def test_the_rules_on_a_consistent_pair_and_on_a_swap():
    n = check.save.SIZE
    lf = bytearray(60000)
    src, dst = bytearray(n), bytearray(n)
    src[check.HOME] = dst[check.HOME] = 9
    for i in range(1, 177):
        src[check.LIST + i - 1] = i
        lf[check.COUNTRY + i - 1] = 9
    # rank by the lowest score: exact where the interval is a point; position 1 first, then the others by position
    order = sorted(range(1, 177), key=lambda c: -check.adds(c, True, 9)[0])
    for rank, c in enumerate(order, 1):
        dst[check.CLUB + (c - 1) * 62 + 0x33] = rank
    res = check.rules(bytes(src), bytes(dst), bytes(lf))
    assert all(not v[1] for v in res.values()) and res["a higher lowest score ranks higher"][0] > 0
    a, b = order[0], order[-1]
    dst[check.CLUB + (a - 1) * 62 + 0x33], dst[check.CLUB + (b - 1) * 62 + 0x33] = 176, 1
    assert check.rules(bytes(src), bytes(dst), bytes(lf))["a higher lowest score ranks higher"][1]
    dst[check.CLUB + (a - 1) * 62 + 0x34] = 1
    assert check.rules(bytes(src), bytes(dst), bytes(lf))["+0x34 is 0 after the season end"][1] == [a]
