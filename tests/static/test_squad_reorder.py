"""F170: the listing facts that the squad-reorder reading rests on (1B55:7777 and its sorts).

No private bytes: the committed listings are parsed, and each claim of F170 is pinned to the
instruction at its address, so that a changed reading or a regenerated listing fails here.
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


SEG = listing("seg_1B55_11.asm")
E7A = listing("seg_1B55_02.asm")
X203 = listing("seg_24BC_01.asm")


def window(ins, lo, hi):
    return [ins[a] for a in sorted(ins) if lo <= int(a, 16) <= hi]


def test_selector_0e7a_is_the_human_manager_test():
    # 0E7A(club) = 1 iff club is DS:DCBA or DS:DCBB, else 0 (the two human managers).
    assert E7A["0E7E"] == "mov al, byte ptr [0xdcba]"
    assert E7A["0E86"] == "je 0xe96"
    assert E7A["0E88"] == "mov al, byte ptr [0xdcbb]"
    assert E7A["0E90"] == "je 0xe96"
    assert E7A["0E92"] == "mov al, 0" and E7A["0E96"] == "mov al, 1"


def test_7777_picks_the_sort_by_that_test():
    assert SEG["77CF"] == "call 0xe7a"
    assert SEG["77D4"] == "je 0x77e0"            # 0 (computer club) -> 7541
    assert SEG["77DB"] == "call 0x7688"          # 1 (human club) -> 7688
    assert SEG["77E5"] == "call 0x7541"
    assert (SEG["77D6"], SEG["77D8"]) == ("push 1", "push 0xb")   # slots 1..11, 1-based


def test_7777_saves_and_restores_the_key_byte_and_sets_the_empty_sentinel():
    assert SEG["77A2"] == "mov al, byte ptr es:[di + 6]"          # saved[j] = key(list[j])
    assert SEG["77A9"] == "mov byte ptr [bp + di - 0xd], al"
    assert SEG["77B6"] == "cmp word ptr es:[di - 2], 0"           # list[j] == 0
    assert SEG["77C0"] == "mov byte ptr es:[di + 6], 0xe"         # key(0) := 14
    assert SEG["7812"] == "mov al, byte ptr [bp + di - 0xd]"      # restore, in the new order
    assert SEG["7818"] == "mov byte ptr es:[di + 6], al"
    assert SEG["77C9"] == "jne 0x7782" and SEG["781C"] == "cmp word ptr [bp - 0xe], 0xb"


def test_7688_is_a_stable_ascending_bubble_sort_on_byte_6():
    assert SEG["7695"] == "inc ax" and SEG["7699"] == "jbe 0x769e"   # i := lo + 1
    assert SEG["76AC"] == "mov ax, word ptr [bp + 6]"                # j := hi
    assert SEG["76B7"] == "mov word ptr [bp - 4], ax"
    assert SEG["76BC"] == "dec word ptr [bp - 4]"                    # j downwards ...
    assert SEG["7760"] == "cmp ax, word ptr [bp - 8]" and SEG["7763"] == "je 0x7768"   # ... to i
    assert SEG["76A3"] == "inc word ptr [bp - 2]"                    # i upwards ...
    assert SEG["776B"] == "cmp ax, word ptr [bp - 6]" and SEG["776E"] == "je 0x7773"   # ... to hi
    # key(list[j]) against key(list[j-1]): the saved pointer is list[j-1], the new byte list[j]
    assert SEG["7703"] == "cmp al, byte ptr es:[di + 6]"
    assert SEG["7707"] == "jae 0x775d"                               # swap only when strictly less
    # the swap: one saved key byte (j-1, j), then one list word (j-1, j), both through 24BC:0203
    assert (SEG["7726"], SEG["7728"]) == ("push 1", "call far 24BC:0203")
    assert (SEG["7756"], SEG["7758"]) == ("push 2", "call far 24BC:0203")
    assert window(SEG, 0x7709, 0x7711)[-1] == "add di, 0xfff3"
    assert SEG["771A"] == "dec ax"


def test_7541_is_wirths_quicksort_with_the_middle_pivot():
    assert SEG["7551"] == "mov ax, word ptr [bp + 8]" and SEG["7554"] == "add ax, word ptr [bp + 6]"
    assert (SEG["7557"], SEG["7559"]) == ("shr ax, 1", "shl ax, 1")   # pivot = list[(lo + hi) >> 1]
    assert SEG["759E"] == "jae 0x75a5" and SEG["75A0"] == "inc word ptr [bp - 2]"   # i++ while key < pivot
    assert SEG["75C9"] == "jbe 0x75d0" and SEG["75CB"] == "dec word ptr [bp - 4]"   # j-- while key > pivot
    assert SEG["75D6"] == "ja 0x764f"                                # swap when i <= j, equal keys too
    assert SEG["7644"] == "call far 24BC:0203" and SEG["7642"] == "push 1"
    assert SEG["7649"] == "inc word ptr [bp - 2]" and SEG["764C"] == "dec word ptr [bp - 4]"
    assert SEG["7657"] == "jmp 0x757a"                               # repeat while i <= j
    assert SEG["7660"] == "jae 0x766f"                               # recurse (lo, j) if lo < j
    assert SEG["766C"] == "call 0x7541" and SEG["7681"] == "call 0x7541"   # then (i, hi) if i < hi
    assert SEG["7675"] == "jae 0x7684"


def test_24bc_0203_swaps_count_bytes_between_two_far_pointers():
    assert X203["020F"] == "mov cx, word ptr [bp + 6]"
    assert X203["0214"] == "mov al, byte ptr es:[di]"
    assert X203["0217"] == "xchg byte ptr [si], al"
    assert X203["021A"] == "stosb byte ptr es:[di], al"
    assert X203["021B"] == "loop 0x214"
