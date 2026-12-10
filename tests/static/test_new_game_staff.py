"""T185 (F183): a new game's staff table, 01EF:3CB1 with 3B5C, from the committed listing."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t185_check", ROOT / "runs/T185/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_rating_interval():
    assert check.interval(1, 0) == (145, 176)          # 177 - 1 = 176, -31 .. +31 capped at 0xB0
    assert check.interval(1, 1) == (113, 175)          # kind 1 loses 32
    assert check.interval(176, 0) == (1, 32)           # the minimum is 1
    assert check.interval(176, 1) == (1, 1)


def model():
    img = bytearray(check.save.SIZE)
    for c in range(1, 177):
        img[check.CLUB + (c - 1) * 62 + 0x33] = c
    for k in range(5):
        for j in range(1, 201):
            i = 200 * k + j
            e = check.STAFF + 4 * i
            img[e + 3] = k
            if j <= 176:
                img[e] = j
                lo, hi = check.interval(j, k)
                img[e + 2] = (lo + hi) // 2
                img[check.CLUB + (j - 1) * 62 + 0x28 + 2 * k:check.CLUB + (j - 1) * 62 + 0x2A + 2 * k] = i.to_bytes(2, "little")
            else:
                img[e + 2] = 20
    return img


def test_the_rules_on_a_model_image_and_on_changed_bytes():
    img = model()
    res = check.rules(bytes(img))
    assert all(not v[1] for v in res.values()) and res["club ratings in the interval"][0] == 880
    for off in (check.STAFF + 4 * 5 + 2, check.CLUB + 0x28, check.STAFF + 4 * 201 + 3, check.STAFF + 4 * 180 + 2, check.STAFF + 4 * 180):
        m = bytearray(img)
        m[off] = (m[off] + 100) & 255
        assert any(v[1] for v in check.rules(bytes(m)).values()), off
