"""F173: the listing facts behind the new-season club ratings (01EF:232F, 1B55:2A7C, 01EF:24E4, 23B9).

Capstone prints opcode 98 as `cwde` and 99 as `cdq`; in these 16-bit routines they are CBW and CWD.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "static/1-0-exe"
LINE = re.compile(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*([a-z].*?)\s*$")   # hex pairs are upper case, mnemonics lower


def listing(name):
    ins = {}
    for line in (STATIC / "code" / name).read_text().splitlines():
        m = LINE.match(line)
        if m:
            ins[m.group(1)] = m.group(3)
    return ins


def ds_bytes():
    """DS offset -> byte, from the committed hex dump of the initialised data segment."""
    out = {}
    for f in sorted((STATIC / "data").glob("ds_2864_0*.hex")):
        for line in f.read_text().splitlines():
            m = re.match(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)", line)
            if m and not line.startswith(";"):
                base = int(m.group(1), 16)
                for i, b in enumerate(m.group(2).split()):
                    out[base + i] = int(b, 16)
    return out


S01EF = listing("seg_01EF_03.asm") | listing("seg_01EF_04.asm")
S1B55 = listing("seg_1B55_04.asm")
S24BC = listing("seg_24BC_01.asm")
DS = ds_bytes()


def test_the_two_tables():
    assert [DS[0x21A + i] for i in range(7)] == [220, 200, 185, 180, 178, 178, 200]
    assert [DS[0x1088 + i] for i in range(3)] == [40, 12, 8]


def test_2cd1_order():
    assert S01EF["2D71"] == "mov byte ptr es:[di + 0x38], 0xa"   # club +0x38 := 10, every club
    assert S01EF["2D7D"] == "call 0x232f"
    assert S01EF["2D84"] == "cmp byte ptr es:[di + 1], 1" and S01EF["2D89"] == "je 0x2d93"
    assert S01EF["2D8B"] == "call far 1B55:2A7C" and S01EF["2D90"] == "call 0x24e4"
    assert S01EF["2D93"] == "call 0x2b18"


def test_232f_blend_toward_the_level_table():
    assert S01EF["235D"] == "cmp byte ptr es:[di + 1], 1" and S01EF["2362"] == "je 0x23b0"
    assert S01EF["2340"] == "mov al, byte ptr [di - 0x282b]"      # the club from the list
    assert S01EF["2367"] == "mov al, byte ptr es:[di + 0x33]"
    assert S01EF["236F"] == "mov al, byte ptr es:[di + 0x37]" and S01EF["2373"] == "cwde"   # signed index
    assert S01EF["2376"] == "mov al, byte ptr [di + 0x21a]" and S01EF["237C"] == "sub ax, dx"
    assert S01EF["238B"] == "mov al, byte ptr [di - 0x26cb]"       # DS:D935 + club
    assert (S01EF["2393"], S01EF["2395"], S01EF["2397"], S01EF["239A"]) == (
        "shl ax, 1", "add ax, si", "add ax, 3", "add ax, dx")      # 3R + 3 + (T - b33)
    assert S01EF["239C"] == "shr ax, 2" and S01EF["23AC"] == "mov byte ptr [di - 0x26cb], dl"
    assert S01EF["23B0"] == "cmp word ptr [bp - 2], 0xb0"


def test_2a7c_step_of_5_up_to_the_cap():
    assert S1B55["2A8E"] == "call 0xe7a" and S1B55["2A93"] == "jne 0x2ac6"     # computer clubs only
    assert S1B55["2AA3"] == "cmp byte ptr es:[di + 0x37], 3" and S1B55["2AA8"] == "jge 0x2ac6"
    assert S1B55["2AAE"] == "cwde" and S1B55["2AB1"] == "mov al, byte ptr [di + 0x1088]"
    assert S1B55["2AB8"] == "cmp al, byte ptr [di - 0x261b]" and S1B55["2ABC"] == "jbe 0x2ac6"
    assert S1B55["2AC1"] == "add byte ptr [di - 0x261b], 5"        # DS:D9E5 + club
    assert S1B55["2AC6"] == "cmp word ptr [bp - 2], 0xb0"


def test_24e4_pass_one_by_list_pass_two_by_club_number():
    assert S01EF["24F5"] == "mov al, byte ptr [di - 0x282b]" and S01EF["24FC"] == "call 0x23b9"
    assert S01EF["2510"] == "imul ax, word ptr [bp - 2], 0x3e"     # pass two: the club number itself
    assert S01EF["251A"] == "cmp word ptr es:[di - 0xe], 0"          # staff word at +0x30
    assert S01EF["2532"] == "shl ax, 2" and S01EF["2535"] == "les di, ptr [0xdcc8]"
    assert S01EF["2558"] == "mov al, byte ptr es:[di + 2]"           # the staff record's byte +2
    assert (S01EF["2565"], S01EF["2567"]) == ("push 0x20", "call far 232A:076D")   # d1, kept
    assert (S01EF["256D"], S01EF["256F"]) == ("push 0x20", "call far 232A:076D")   # d2
    assert S01EF["2574"] == "mov bx, ax"
    assert S01EF["2579"] == "mov al, byte ptr es:[di + 0x33]" and S01EF["2581"] == "mov ax, 0xb1"
    assert S01EF["2584"] == "sub ax, dx" and S01EF["2591"] == "add ax, 3" and S01EF["2594"] == "add ax, dx"
    assert S01EF["2596"] == "cdq" and S01EF["2597"] == "mov cx, 4" and S01EF["259A"] == "idiv cx"
    assert S01EF["259C"] == "add ax, bx" and S01EF["259E"] == "pop dx" and S01EF["259F"] == "sub ax, dx"
    assert (S01EF["2561"], S01EF["2563"]) == ("push 0", "push 1")    # the floor 1 ...
    assert S01EF["25A4"] == "call far 24BC:04C0"                     # ... through the signed maximum
    assert S01EF["25AC"] == "mov byte ptr es:[di + 2], al"           # stored as one byte


def test_24bc_04c0_is_a_signed_32_bit_maximum():
    assert S24BC["04C4"] == "mov ax, word ptr [bp + 0xa]" and S24BC["04C7"] == "mov dx, word ptr [bp + 0xc]"
    assert S24BC["04CA"] == "cmp dx, word ptr [bp + 8]" and S24BC["04CD"] == "jg 0x4d6"
    assert S24BC["04CF"] == "jl 0x4e4" and S24BC["04D1"] == "cmp ax, word ptr [bp + 6]"
    assert S24BC["04D4"] == "jbe 0x4e4"
    assert S24BC["04D6"] == "mov ax, word ptr [bp + 0xa]"           # first operand above: it wins
    assert S24BC["04E4"] == "mov ax, word ptr [bp + 6]"


def test_23b9_orders_a_computer_clubs_two_staff_entries():
    assert S01EF["23D4"] == "call far 1B55:0E7A" and S01EF["23DB"] == "jne 0x2417"
    assert S01EF["23E0"] == "cmp word ptr es:[di + 0x2a], 0" and S01EF["23E7"] == "cmp word ptr es:[di + 0x28], 0"
    assert S01EF["23FB"] == "mov dl, byte ptr es:[di + 2]"            # rating of the +0x28 entry
    assert S01EF["240F"] == "mov al, byte ptr es:[di + 2]"            # rating of the +0x2a entry
    assert S01EF["2413"] == "cmp al, dl" and S01EF["2415"] == "ja 0x241a"   # swap only if +0x2a is higher
    assert [S01EF[a] for a in ("2438", "243A")] == ["push 1", "call far 24BC:0203"]      # DS:DCD4 bytes
    assert [S01EF[a] for a in ("245F", "2461")] == ["push 0xb", "call far 24BC:0203"]    # DS:DCCC, 11 bytes
    assert [S01EF[a] for a in ("248A", "248C")] == ["push 4", "call far 24BC:0203"]      # DS:DCC8, 4 bytes
    assert [S01EF[a] for a in ("24AF", "24B1")] == ["push 1", "call far 24BC:0203"]      # DS:DCD0 bytes
    assert S01EF["24C6"] == "mov byte ptr es:[di + 3], 0"             # entry +0x28: flag 0
    assert S01EF["24DB"] == "mov byte ptr es:[di + 3], 1"             # entry +0x2a: flag 1
