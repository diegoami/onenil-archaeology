"""F175: the listing facts behind random(n) = 1..n (232A:076D -> 24BC:0D01 -> 24BC:0CDC)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = ROOT / "static/1-0-exe/code"
LINE = re.compile(r"^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*([a-z].*?)\s*$")   # hex pairs upper case, mnemonics lower


def listing(name):
    ins = {}
    for line in (CODE / name).read_text().splitlines():
        m = LINE.match(line)
        if m:
            ins[m.group(1)] = m.group(3)
    return ins


S24BC = listing("seg_24BC_02.asm")


def test_0cdc_steps_the_seed_and_scales_by_n_plus_one():
    assert S24BC["0CE6"] == "lodsw ax, word ptr [si]"               # the seed
    assert S24BC["0CE7"] == "mov bx, 0x7abd" and S24BC["0CEA"] == "mul bx"
    assert S24BC["0CEC"] == "add ax, 0x1b0f"
    assert S24BC["0CF1"] == "stosw word ptr es:[di], ax"            # stored back
    assert S24BC["0CF2"] == "mul word ptr [bp + 6]"                 # x' * n, high word in DX
    assert S24BC["0CF6"] == "inc dx"                                # the +1: the range is 1..n
    assert S24BC["0CF7"] == "mov word ptr [bp - 2], dx"


def test_0d01_passes_the_seed_pointer_and_n():
    assert S24BC["0D05"] == "les di, ptr [0xde84]"
    assert S24BC["0D0B"] == "push word ptr [bp + 6]" and S24BC["0D0F"] == "call 0xcdc"
