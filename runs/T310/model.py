"""T310: the rule of the match engine's tile restore and placement `1998:0A16` (a model, checked against the routine's machine code).

`rule(name, args, rec, ds, map_a, map_b)`: `rec` the bytes of the 32-byte record the far pointer names, `ds` the 64 KiB data segment (not changed), `map_a`, `map_b` the two pitch maps (`DS:D08A`, `D092`; 64 KiB each).
It returns (None, no calls, rec, ds, map_a, map_b), the record and the maps changed on copies.

The weighted distance `1998:0B3F` is F261's rule (`runs/T266/model.py`), called with the record at hand.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


T266 = _load('t310_t266_model', HERE.parent / 'T266/model.py')

NONE_POSITION = 0xD2E                        # DS:0D2E: the word that means "no position" (the initial data holds 0x000B)
KINDS = 0xD70                         # DS:0D70 + flag: the byte +4 of the record (the initial data holds 7, 9)
GIVE_BACK = (7, 9)                           # the low bytes of the old cell's tile that are given back
NEAR = 2                                     # the weighted distance above which the second kind is chosen
CELLS = 0x90E                                # the first cell of a map; a row is 160 bytes, a cell 2
ROW_BYTES, CELL_BYTES = 0xA0, 2
DISTANCE_BYTE = 0xE                          # the record's byte +0xE: the weighted distance is asked when it is not 0


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


def cell(row, col):
    """The offset of the cell (row, col) (signed bytes) in a map."""
    return (s8(row) * ROW_BYTES + s8(col) * CELL_BYTES + CELLS) & 0xFFFF


def rule(name, args, rec, ds, map_a, map_b):
    rec, map_a, map_b = bytearray(rec), bytearray(map_a), bytearray(map_b)
    if name != '0A16':
        raise ValueError(name)
    old, new = w16(rec, 2), w16(rec, 0)
    if old != w16(ds, NONE_POSITION) and old != new:
        spot = cell(rec[2], rec[3])
        if map_a[spot] in GIVE_BACK:
            put16(map_a, spot, w16(map_b, spot))
    put16(rec, 2, new)
    far = 0
    if rec[DISTANCE_BYTE] != 0:
        far = 1 if T266.rule('0B3F', [], bytes(rec), b'', b'', b'', {}, [])['value'] > NEAR else 0
    rec[4] = ds[KINDS + far]
    if new != w16(ds, NONE_POSITION):
        spot = cell(rec[0], rec[1])
        if w16(map_a, spot) == w16(map_b, spot):
            put16(map_a, spot, w16(rec, 4))
    return None, [], bytes(rec), bytearray(ds), bytes(map_a), bytes(map_b)
