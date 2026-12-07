"""F174: the listing facts behind 01EF:2B18 (the three per-club bytes +0x3B..+0x3D) and 1B55:1B8E."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "static/1-0-exe/code"
LINE = re.compile(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*([a-z].*?)\s*$")   # hex pairs are upper case, mnemonics lower


def listing(name):
    ins = {}
    for line in (CODE / name).read_text().splitlines():
        m = LINE.match(line)
        if m:
            ins[m.group(1)] = m.group(3)
    return ins


S01EF = listing("seg_01EF_04.asm")
S1B55 = listing("seg_1B55_03.asm")


def test_1b8e_is_the_loaded_countrys_test():
    assert S1B55["1B9B"] == "mov al, byte ptr es:[di - 1]"          # DS:D7B6 country byte of the club
    assert S1B55["1B9F"] == "cmp al, byte ptr [0xdcd8]"             # the league file's country byte
    assert S1B55["1BA5"] == "jne 0x1ba8" and S1B55["1BA7"] == "inc ax"


def test_2b18_clears_and_counts():
    assert S01EF["2B18"] == "enter 0xaec, 0"
    assert (S01EF["2B1C"], S01EF["2B22"], S01EF["2B27"]) == ("lea di, [bp - 0xa00]", "push 0xa00", "call far 24BC:0222")
    assert (S01EF["2B2C"], S01EF["2B32"], S01EF["2B37"]) == ("lea di, [bp - 0xae4]", "push 0x80", "call far 24BC:0222")
    assert S01EF["2B57"] == "add di, 0x3b" and S01EF["2B5D"] == "push 3" and S01EF["2B61"] == "call far 24BC:0222"
    assert S01EF["2B70"] == "mov al, byte ptr es:[di - 1]"          # D7B6[c - 1]
    assert S01EF["2B78"] == "inc byte ptr [bp + di - 0xae5]"        # cnt[g] += 1 before the store
    assert S01EF["2B80"] == "call far 1B55:1B8E" and S01EF["2B87"] == "je 0x2bad"


def test_2b18_stores_and_reads_by_the_same_one_based_index():
    # the loaded country's clubs: a one-dimensional list B[k], k = cnt[g] after the increment
    assert S01EF["2BA7"] == "mov byte ptr [bp + di - 0xa65], dl"
    # the other countries: a table A[k][g], 128 bytes per row
    assert S01EF["2BDD"] == "shl di, 7" and S01EF["2BE2"] == "mov byte ptr [bp + di - 0xa81], cl"
    # the draw is random(cnt[g]) = 1..cnt (F175) and is used as the index as it is: the same 1..cnt the
    # clubs were stored at, so no cell outside them is read
    assert S01EF["2C3F"] == "mov al, byte ptr [bp + di - 0xae5]" and S01EF["2C46"] == "call far 232A:076D"
    assert S01EF["2C4B"] == "mov di, ax" and S01EF["2C4D"] == "mov dl, byte ptr [bp + di - 0xa65]"
    assert S01EF["2C9E"] == "call far 232A:076D"
    assert S01EF["2CA3"] == "mov di, ax" and S01EF["2CA5"] == "shl di, 7" and S01EF["2CA8"] == "pop ax"
    assert S01EF["2CAB"] == "mov dl, byte ptr [bp + di - 0xa81]"


def test_2b18_second_loop_writes_three_bytes_per_club():
    assert S01EF["2C18"] == "call far 1B55:1B8E" and S01EF["2C1F"] == "je 0x2c68"
    assert S01EF["2C5B"] == "mov byte ptr es:[di + 0x3a], dl" and S01EF["2C5F"] == "cmp word ptr [bp - 0xae8], 3"
    assert S01EF["2CB9"] == "mov byte ptr es:[di + 0x3a], dl" and S01EF["2CBD"] == "cmp word ptr [bp - 0xae8], 3"
    assert S01EF["2CC4"] == "cmp word ptr [bp - 0xae6], 0xb0"      # 176 clubs
    assert S01EF["2D93"] == "call 0x2b18"                            # from 01EF:2CD1


def test_the_frame_layout_the_capacity_rests_on():
    cnt0 = -0xAE5          # cnt[g] at bp + g + cnt0
    b0 = -0xA65            # B[k] at bp + k + b0
    a0 = -0xA81            # A[k][g] at bp + 128k + g + a0
    cleared_cnt = (-0xAE4, -0xAE4 + 0x80)
    cleared_a = (-0xA00, -0xA00 + 0xA00)
    assert cnt0 + 1 == cleared_cnt[0]                      # g = 1 is the first count cell
    assert cnt0 + 128 == b0                                # cnt[128] is the byte just below B[1]
    assert b0 + 1 == cleared_cnt[1]                        # B[1] follows the counts
    assert b0 + 100 == cleared_a[0] - 1                    # B[100] is the last byte below A
    assert a0 + 128 * 1 + 1 == cleared_a[0]                # A[1][1] is A's first byte: row k - 1
    assert a0 + 128 * 20 + 128 == cleared_a[1] - 1                # A[20][128] is A's last byte
    # index 0 is not an element (and is never drawn, F175): B[0] is the count cell of country 128;
    # A[0][g] is below A
    assert b0 + 0 == cnt0 + 128
    assert a0 + 1 < cleared_a[0]
