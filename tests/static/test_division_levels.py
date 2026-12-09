"""T181 (F179): the division level of a club, 01EF:2142 with 1EAA, from the committed listing."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t181_check", ROOT / "runs/T181/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
S = check.listing("seg_01EF_03.asm")


def test_the_cited_instructions_are_in_the_listing():
    assert check.listing_errors() == []


def test_the_seven_ranges_and_their_levels():
    assert all(S[a] == "call 0x1eaa" for a in ("2185", "218F", "2199", "21A3", "21AD", "21B7", "21C2"))
    assert [S[a] for a in ("2180", "218A", "2194", "219E", "21A8", "21B2", "21BC")] == [
        "push 0x10", "push 0x20", "push 0x30", "push 0x40", "push 0x50", "push 0x60", "push 0xb0"]
    assert [S[a] for a in ("217E", "2182")] == ["push 1", "push 0"]
    assert [check.level(i) for i in (1, 16, 17, 80, 81, 96, 97, 176)] == [0, 0, 1, 4, 5, 5, 6, 6]


def test_only_level_5_asks_the_country():
    assert S["1EEF"] == "cmp byte ptr [bp + 6], 5" and S["1EFF"] == "call far 1B55:1B8E" and S["1F0B"] == "mov byte ptr es:[di + 0x37], 6"
    assert S["1F29"] == "mov byte ptr es:[di + 0x36], al" and S["1F32"] == "mov byte ptr es:[di + 0x36], 0"


def test_the_rules_see_a_wrong_image():
    res = check.rules(bytes(check.save.SIZE), bytes(60000))      # all zero: list entries 0, levels 0
    assert res["+0x37 = the level of the list position"][1][0] == 17 and res["+0x37 = the level of the list position"][0] == 176


def test_a_right_image_passes_and_a_changed_byte_fails():
    img = bytearray(check.save.SIZE)
    lf = bytearray(60000)
    img[check.HOME] = 9
    for i in range(1, 177):
        c = i                                                    # club i at position i
        img[check.LIST + i - 1] = c
        lv = check.level(i)
        if lv == 5 and i % 2:                                    # odd clubs of range 81-96 are foreign: level 6
            lf[check.COUNTRY + c - 1] = 1
            lv = 6
        else:
            lf[check.COUNTRY + c - 1] = 9
        base = check.CLUB + (c - 1) * 62
        img[base + 0x37] = lv
        img[base + 0x36] = (i - 1) % 16 + 1 if lv < 5 else 0
    res = check.rules(bytes(img), bytes(lf))
    assert all(not v[1] for v in res.values())
    img[check.CLUB + 4 * 62 + 0x36] ^= 1
    assert check.rules(bytes(img), bytes(lf))["+0x36 = the place in the range (0 from level 5)"][1] == [5]
