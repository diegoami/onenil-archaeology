"""F172: the listing facts that the readings of 1B55:54A6, 1B55:5284 and 24BC:04FA rest on."""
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


S1B55 = listing("seg_1B55_08.asm")
S24BC = listing("seg_24BC_01.asm")
S06E8 = listing("seg_06E8_05.asm")


def test_54a6_draws_by_age_and_writes_three_bytes():
    assert S1B55["54D5"] == "add ax, 4"                       # byte +2 plus 4 ...
    assert S1B55["54E0"] == "cmp ax, dx" and S1B55["54E2"] == "jle 0x54f4"   # ... against the age
    assert (S1B55["54E4"], S1B55["54E6"]) == ("push 0x19", "call far 232A:076D")   # age > +2 + 4
    assert (S1B55["54F4"], S1B55["54F6"]) == ("push 0x20", "call far 232A:076D")   # otherwise
    assert S1B55["54EE"] == "mov byte ptr es:[di + 7], al"
    assert S1B55["54FE"] == "mov byte ptr es:[di + 7], al"
    assert S1B55["5505"] == "mov al, byte ptr es:[di + 7]"
    assert S1B55["5509"] == "mov byte ptr es:[di + 8], al"    # +8 := +7
    assert S1B55["550D"] == "mov byte ptr es:[di + 0xe], 0"


def test_5284_is_an_age_penalty_on_byte_3():
    assert S1B55["529A"] == "mov al, byte ptr es:[di + 1]"    # age
    assert S1B55["529E"] == "cmp al, byte ptr es:[di + 2]" and S1B55["52A2"] == "jb 0x52c4"
    assert S1B55["52AA"] == "add ax, 3" and S1B55["52B7"] == "jg 0x52c4"
    assert S1B55["52B9"] == "mov al, byte ptr es:[di + 3]"
    assert S1B55["52BD"] == "mov byte ptr es:[di + 4], al"    # inside the window: +4 := +3
    assert S1B55["52C7"] == "mov al, byte ptr es:[di + 3]" and S1B55["52CD"] == "mov word ptr [bp - 4], ax"
    assert S1B55["52E3"] == "jle 0x5316"                      # age > +2 + 3 ? old : young
    # old: min(age - (+2 + 3), 15)
    assert (S1B55["52E5"], S1B55["52E7"]) == ("push 0", "push 0xf")
    assert S1B55["52FA"] == "sub ax, dx" and S1B55["52FF"] == "call far 24BC:04FA"
    # young: min((+2 - age) >> 1, 15)
    assert (S1B55["5316"], S1B55["5318"]) == ("push 0", "push 0xf")
    assert S1B55["532B"] == "sub ax, dx" and S1B55["532D"] == "shr ax, 1"
    assert S1B55["5332"] == "call far 24BC:04FA"
    # t := 16 - penalty ; +4 := (+3 * t) >> 4
    assert S1B55["5308"] == "mov ax, 0x10" and S1B55["530D"] == "sub ax, cx"
    assert S1B55["533B"] == "mov ax, 0x10" and S1B55["5340"] == "sub ax, cx"
    assert S1B55["534A"] == "mul word ptr [bp - 2]" and S1B55["534D"] == "shr ax, 4"
    assert S1B55["5353"] == "mov byte ptr es:[di + 4], al"


def test_24bc_04fa_is_a_signed_32_bit_minimum():
    assert S24BC["04FE"] == "mov ax, word ptr [bp + 0xa]" and S24BC["0501"] == "mov dx, word ptr [bp + 0xc]"
    assert S24BC["0504"] == "cmp dx, word ptr [bp + 8]"
    assert S24BC["0507"] == "jg 0x510" and S24BC["0509"] == "jl 0x51e"
    assert S24BC["050B"] == "cmp ax, word ptr [bp + 6]" and S24BC["050E"] == "jbe 0x51e"
    # first operand ([bp+0xa..0xc] = 15) above the second ([bp+6..8] = the value): the value wins
    assert S24BC["0510"] == "mov ax, word ptr [bp + 6]" and S24BC["051E"] == "mov ax, word ptr [bp + 0xa]"


def test_3123_calls_them_in_the_order_the_draws_come():
    assert S06E8["318D"] == "inc byte ptr es:[di + 1]"        # the age first
    assert S06E8["319F"] == "call far 1B55:54A6"              # then 54A6's draw
    assert (S06E8["31A4"], S06E8["31A6"]) == ("push 0x20", "call far 232A:076D")   # then +6
    assert S06E8["31E5"] == "call far 1B55:5284"              # a computer club that stays: 5284
