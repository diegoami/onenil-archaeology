"""T405: the marking assignment `0AB9:10B9` and the runtime's string routines `26C9:0C6F` and `0BFE`, run as machine code with the string routines for real (T387's oracle with `0C6F` and `0BFE` no longer stubbed).

`mark(state, values)` runs `10B9` as T387 does, but `1000`, `26C9:0C6F` (a one-character string) and `26C9:0BFE` (the position of a string in another) run as the listing has them; only `24BC:0259` (`count`) and `0AB9:1CA1` (`present`) are stubbed and answer from `values`.
`char(byte)` and `pos(sub, text)` call the two string routines on their own: the strings are laid out in the stack segment and read back.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


BASE = _load('t405_t387_mark_oracle', ROOT / 'runs/T387/mark_oracle.py')
SS_SEG = BASE.SS_SEG
BP = 0xFFEC                  # 10B9's frame pointer: the near entry has pushed one return word below 0xFFF0 and `enter` pushes bp
STRING_AT = {'sub': 0x2000, 'text': 0x2100, 'buf': 0x2200}


def mark(state, values):
    """`0AB9:10B9()` with the string routines real: the events are `count` and `present` only."""
    return BASE.runner('count', 'present').run((0x0AB9, 0x10B9), [], state, values, near=True)


def _call(entry, args, stack):
    return BASE.runner('count', 'present').run(entry, args, {'stack': stack}, {}, near=False)


def char(byte, word=None):
    """`26C9:0C6F(buf, byte)`: the two bytes it leaves at `buf` (the argument is a word: its high byte is whatever the caller held)."""
    out = _call((0x26C9, 0x0C6F), [SS_SEG, STRING_AT['buf'], byte if word is None else word], {STRING_AT['buf']: bytes([0xEE] * 4)})
    return bytes(out['stack'][STRING_AT['buf']:STRING_AT['buf'] + 4])


def pos(sub, text):
    """`26C9:0BFE(sub, text)`: AX, for two Pascal strings given as their content bytes (the length byte is added)."""
    out = _call((0x26C9, 0x0BFE), [SS_SEG, STRING_AT['sub'], SS_SEG, STRING_AT['text']],
                {STRING_AT['sub']: bytes([len(sub)]) + bytes(sub), STRING_AT['text']: bytes([len(text)]) + bytes(text)})
    return out['ax']


def data():
    return BASE.data()
