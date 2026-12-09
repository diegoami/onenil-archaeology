"""T184 (F182): the season-history record, 06E8:26C3 with 246E, 24E9, 2207 and 25E7, from the committed listing."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t184_check", ROOT / "runs/T184/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_tables_are_the_committed_dump():
    assert check.START == [1, 17, 33, 49, 65]
    assert check.DIVCODE == [14, 3, 2, 12, 6, 5, 4, 0]
    assert 0x6AF + 0x3B == 0x6EA                         # the shift keeps 29 records and drops the oldest


def pair():
    n = check.save.SIZE
    src, dst = bytearray(n), bytearray(n)
    for i in range(1, 177):
        src[check.LIST + i - 1] = i
        dst[check.LIST + i - 1] = i
    src[check.YEAR:check.YEAR + 2] = (1995).to_bytes(2, "little")
    dst[check.GAME + 1] = 2
    for i in range(0x6AF):
        src[check.HIST + i] = (i * 7 + 1) & 255
    dst[check.HIST + 59:check.HIST + 59 + 0x6AF] = src[check.HIST:check.HIST + 0x6AF]
    dst[check.HIST + 0x27:check.HIST + 0x29] = (1997).to_bytes(2, "little")
    for k, x in enumerate(check.START):
        dst[check.HIST + 0x18 + 3 * k:check.HIST + 0x1B + 3 * k] = bytes([x, x + 1, x + 2])
        dst[check.C46 + (x - 1) * 46 + k] += 1                  # the champion of division k
    exp = {}
    for kind in check.KINDS:
        for j in (0, 1):
            cl = 20 + 2 * kind + j
            src[check.CLUB + (cl - 1) * 62 + 0x37] = 2 * j + 1                  # level 1 or 3
            dst[check.HIST + 2 * kind - 6 + j] = cl
            dst[check.HIST + 2 * kind + j + 6] = check.DIVCODE[2 * j + 1]
            off = (5 + j) if kind <= 4 else (7 + j)
            dst[check.C46 + (cl - 1) * 46 + off] += 1
    return bytes(src), dst


def test_the_rules_on_a_model_pair_and_on_changed_bytes():
    src, dst = pair()
    res = check.rules(src, bytes(dst))
    assert all(not v[1] for v in res.values()), {k: v for k, v in res.items() if v[1]}
    for off in (check.HIST + 0x18, check.HIST + 12, check.HIST + 0x27, check.HIST + 100, check.C46 + 5 * 46 + 3, check.C46 + 4 * 46 + 9):
        m = bytearray(dst)
        m[off] ^= 1
        assert any(v[1] for v in check.rules(src, bytes(m)).values()), off


def test_a_human_manager_entry():
    src, dst = pair()
    src = bytearray(src)
    src[check.GAME + 3] = 1
    src[check.HUM] = 9
    src[check.CLUB + 8 * 62 + 0x37], src[check.CLUB + 8 * 62 + 0x36] = 2, 5
    b = check.FIX + 8 * 174
    for wk, kind in ((5, 3), (6, 3), (7, 4), (8, 6)):
        src[b + 3 * (wk - 1):b + 3 * wk] = bytes([kind, 40, 0])
    src[b + 3 * 8:b + 3 * 9] = bytes([3, 0, 0])                       # an empty opponent does not count
    dst[check.HIST + 0x29:check.HIST + 0x32] = bytes([2, 5, 9, 2, 1, 0, 1, 0, 0])
    assert not check.rules(bytes(src), bytes(dst))["R6 the human managers' entries"][1]
    dst[check.HIST + 0x2C] += 1
    assert check.rules(bytes(src), bytes(dst))["R6 the human managers' entries"][1] == [9]
