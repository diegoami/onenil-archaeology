"""F171: the listing facts that the season-end ageing reading rests on (06E8:3123 and its callers).

No private bytes: the committed listings are parsed and each claim of F171 is pinned to the
instruction at its address.
"""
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


S06E8 = listing("seg_06E8_05.asm")
S1B55 = listing("seg_1B55_10.asm")
S01EF = listing("seg_01EF_04.asm")


def test_2cd1_runs_the_ageing_at_every_season_end_but_the_first_setup():
    assert S01EF["2CE1"] == "inc byte ptr es:[di + 1]"           # the season counter
    assert S01EF["2D2C"] == "cmp byte ptr es:[di + 1], 1"
    assert S01EF["2D31"] == "jne 0x2d3a" and S01EF["2D3A"] == "call far 06E8:32E3"
    assert S01EF["2D33"] == "call far 1B55:6284"                 # season 1: the initial setup instead


def test_32e3_visits_every_club_and_the_humans_extra_list():
    assert S06E8["32FB"] == "call far 1B55:0E7A" and S06E8["3300"] == "mov byte ptr [bp - 3], al"
    assert S06E8["332D"] == "imul ax, ax, 0x3e" and S06E8["3336"] == "add di, 0xffc2"
    assert S06E8["333D"] == "call 0x3123"                        # the club's twenty squad words
    assert S06E8["3340"] == "cmp byte ptr [bp - 3], 0" and S06E8["3344"] == "je 0x336c"
    assert S06E8["3359"] == "imul ax, ax, 0x28" and S06E8["3362"] == "add di, 0x30"
    assert S06E8["3369"] == "call 0x3123"                        # the human's list at +0x30 + 0x28 m
    assert S06E8["336C"] == "cmp word ptr [bp - 2], 0xb0"        # 176 clubs


def test_3123_per_player_steps_in_order():
    assert S06E8["313B"] == "cmp word ptr es:[di - 2], 0"        # empty slots are skipped
    assert S06E8["3180"] == "mov byte ptr es:[di + 4], 0"        # 15-byte record +4, +5 := 0
    assert S06E8["3185"] == "mov byte ptr es:[di + 5], 0"
    assert S06E8["318D"] == "inc byte ptr es:[di + 1]"           # age (8-byte +1) += 1
    assert S06E8["319F"] == "call far 1B55:54A6"
    assert (S06E8["31A4"], S06E8["31A6"]) == ("push 0x20", "call far 232A:076D")
    assert S06E8["31AE"] == "mov byte ptr es:[di + 6], al"       # 15-byte +6 := random(32)


def test_3123_retirement_test_and_branches():
    assert S06E8["31B5"] == "mov al, byte ptr es:[di + 2]" and S06E8["31BB"] == "add ax, 6"
    assert S06E8["31C0"] == "mov al, byte ptr es:[di + 1]"
    assert S06E8["31C6"] == "cmp ax, dx" and S06E8["31C8"] == "jl 0x31cd"      # age < +2 + 6: stays
    assert S06E8["31CA"] == "jmp 0x3267"                                       # else retires
    assert S06E8["31D0"] == "cmp byte ptr ss:[di - 3], 0"        # the caller's human flag
    assert S06E8["31D5"] == "jne 0x31fa"
    assert S06E8["31E5"] == "call far 1B55:5284"                 # computer: refresh, 15-byte +9 := +4
    assert S06E8["31ED"] == "mov al, byte ptr es:[di + 4]" and S06E8["31F8"] == "jmp 0x3265"
    assert S06E8["3203"] == "add ax, 5" and S06E8["3210"] == "jne 0x322f"      # human, age == +2 + 5
    assert S06E8["322A"] == "call 0x2fb1"                        # the notice screen
    assert S06E8["3232"] == "cmp byte ptr es:[di + 1], 0x11" and S06E8["3237"] == "jbe 0x3265"
    assert S06E8["323C"] == "cmp byte ptr es:[di + 0xd], 1" and S06E8["3262"] == "call 0x30cb"


def test_3123_computer_retirement_replaces_in_the_same_slot_and_leaves_the_count():
    assert S06E8["3275"] == "mov word ptr [bp - 4], ax"          # the old id, kept
    assert S06E8["3295"] == "call far 1B55:6170"                 # (position, slot, club)
    assert S06E8["329D"] == "call far 1B55:678A"                 # then the old records are zeroed
    assert "dec byte ptr" not in " ".join(S06E8[a] for a in ("3282", "3285", "328B", "329A"))
    assert S06E8["32A2"] == "jmp 0x32d6"


def test_3123_human_retirement_decrements_the_wrong_byte():
    assert S06E8["32B1"] == "call 0x2fb1"                        # the notice screen
    assert S06E8["32BC"] == "call far 1B55:67BD"                 # zeroes both records, then the word
    assert S06E8["32C1"] == "les di, ptr [bp - 0xc]"             # the 8-byte record, read AFTER
    assert S06E8["32C4"] == "mov al, byte ptr es:[di]"           # its club byte, now 0
    assert S06E8["32C9"] == "imul ax, ax, 0x3e"
    assert S06E8["32CC"] == "les di, ptr [0xd7c2]"
    assert S06E8["32D2"] == "dec byte ptr es:[di - 0xc]"         # clubs base - 0xc, not club +0x32
    # the call (5 bytes) is followed at once by the re-read: no instruction can restore the byte
    assert "32BC" in S06E8 and "32C1" in S06E8 and not [a for a in S06E8 if "32BC" < a < "32C1"]


def test_the_removal_helpers_zero_the_records_and_the_word():
    assert S1B55["679B"] == "push 8" and S1B55["679D"] == "push 0" and S1B55["679F"] == "call far 24BC:0222"
    assert S1B55["67B0"] == "push 0xf" and S1B55["67B2"] == "push 0" and S1B55["67B4"] == "call far 24BC:0222"
    assert S1B55["67CF"] == "call 0x678a"
    assert S1B55["67DC"] == "xor ax, ax" and S1B55["67DE"] == "mov word ptr es:[di - 2], ax"


def test_the_other_removals_take_the_club_before_the_call():
    # 1B55:67E6 (a release) decrements by a club passed in, read by its caller before 67BD
    assert S1B55["67F8"] == "imul ax, word ptr ss:[di - 2], 0x3e"
    assert S1B55["6803"] == "dec byte ptr es:[di - 0xc]"
    # 06E8:30CB (the contract path) decrements by its own argument [bp + 0xc]
    assert S06E8["30F0"] == "imul ax, word ptr [bp + 0xc], 0x3e"
    assert S06E8["30FA"] == "dec byte ptr es:[di - 0xc]"
    assert S06E8["3246"] == "mov al, byte ptr es:[di]" and S06E8["324B"] == "push ax"   # pushed first
