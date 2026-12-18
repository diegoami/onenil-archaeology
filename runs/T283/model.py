"""T283: the rule of the match engine's line records and position walk `0AB9:6D83`, `6F6E`, `759A`, `75E5`, `760C`, `6F98` and `70D5` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, map_a, map_b, script)`: `args` the words the routine takes besides the frame pointers (`759A`: [side, link]), `rec` the bytes of the record the far pointer (or the frame) names,
`ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at (byte +6 the role), `map_a`, `map_b` the two pitch maps (`DS:D08A`, `D092`; 64 KiB each), `script` {stub: [answers]} for what the
routines call and the model does not compute: `24BC:0D01(n)` (the library's `random(n)`: the answer is the draw), `24BC:0D3F()` (the draw `random(2) = 1`, F187) and `0AB9:1E14(w)`. It returns (the value, the calls made in
order, rec, ds, map_a, map_b); the value is the low byte of `6D83` and `6F98`, None for the others.

The pitch-map routines `087B` and `09A3` are F261's rule (`runs/T266/model.py`), called with the state at hand.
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


T266 = _load('t283_t266_model', HERE.parent / 'T266/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
SLOT = (11, 0)                               # DS:0D56, 0D57
LINE_RECORDS, LINE_STRIDE = 0xCF2E, 7        # DS:CF2E + 7 side: the two line records (bytes +0 and +1 the position, words +2 the old one, +4 the tile)
BLOCKED = (6, 0, 3, 0, 16, 0, 255, 3, 254, 255, 255, 7, 0, 0, 0, 0, 1, 240, 252, 56, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)       # DS:0D36 ... 0D55: the bit set of the blocked tiles (a tile's byte is its bit's index)
NEW_CELL = {1: (0, -1), 2: (0, 1), 3: (1, -1), 4: (1, 1)}     # `6F98`: the direction code of the byte +0x10 -> (the byte, the step)
STOP_CODE = 5                                # byte +0x10 = 5: the walk is over
FREE_KIND = 5                                # a cell whose byte +1 is 5 is free
BOUND_CELLS = (8, 0x25)                      # `1998:084B`: |byte +0| at most, |byte +1| at most
SIDE_LINE = 0xCF2F                           # DS:CF2F + 7 idx: the line `70D5` compares with (byte +1 of the line records)
ORDER_STATES = (5, 8)                        # `70D5`: the states 5, 7 ... 8 and 0xB set the aim byte +9
STATE_EXTRA = 0xB
STATE_FIRST = 7
DRAW = 5                                     # `70D5`: the direction code is redrawn with random(5)
TURN_ID = 0x42                               # `6D83`: the id `1E14` is given
SHIFT = 3                                    # `759A`: the line's byte +0 is the direction times 8
MAX_LOOPS = 40                               # a model that loops longer has no draw that stops it (the machine would run out of steps)
GLOBALS = {'chosen': 0xD0A1, 'excluded': 0xD0A0, 'wide': 0xD0B8, 'step_len': 0xCF51, 'flag53': 0xCF53, 'kick': 0xCF54, 'mode': 0xD0BB, 'spot_y': 0xCF47, 'tile': 0xCF5A, 'start': 0xD0BC}


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


class Window:
    """The record at `base` of the data segment (the routines read it through a far pointer): a byte is read when asked for."""

    def __init__(self, ds, base):
        self.ds, self.base = ds, base

    def __getitem__(self, index):
        return self.ds[(self.base + index) & 0xFFFF]


def rule(name, args, rec, ds, rows, map_a, map_b, script):
    rec, ds, map_a, map_b = bytearray(rec), bytearray(ds), bytearray(map_a), bytearray(map_b)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def facing(r):
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def window(i):
        return Window(ds, ACTORS + STRIDE * i)

    def pitch(routine, routine_args, base):   # F261's `087B` / `09A3` on the 7-byte record at DS:base (a record of the data segment)
        nonlocal map_a, map_b
        record = bytes(ds[(base + i) & 0xFFFF] for i in range(32))
        v = {'D074': ds[0xD074], '0D32': w16(ds, 0xD32), '0D2E': w16(ds, 0xD2E)}
        out = T266.rule(routine, routine_args, record, map_a, map_b, bytes(15 * 256), v, [])
        for i in range(7):
            ds[(base + i) & 0xFFFF] = out['record'][i]
        map_a, map_b = bytearray(out['map_a']), bytearray(out['map_b'])

    def step():                               # `6F98(frame)` on the record `rec`: 1 when the step is accepted
        put16(rec, 0, w16(rec, 2))
        code = rec[0x10]
        if code in NEW_CELL:
            byte, delta = NEW_CELL[code]
            rec[byte] = (rec[byte] + delta) & 0xFF
        if rec[0x10] == STOP_CODE:
            return 1
        if not (abs(s8(rec[0])) <= BOUND_CELLS[0] and abs(s8(rec[1])) <= BOUND_CELLS[1]):
            return 0
        if not ds[GLOBALS['wide']] or rec[7] == ds[GLOBALS['excluded']] or rec[7] == ds[ACTOR]:
            return 1
        if rows[8 * w16(rec, 0xE) + 6] == 0:
            return 1
        spot = (s8(rec[0]) * 0xA0 + s8(rec[1]) * 2) & 0xFFFF
        if map_a[(spot + 0x90F) & 0xFFFF] == FREE_KIND:
            return 1
        tile = map_a[(spot + 0x90E) & 0xFFFF]
        return 0 if BLOCKED[tile >> 3] & (1 << (tile & 7)) else 1

    value = None
    if name == '6D83':
        value = 0
        if ds[GLOBALS['chosen']]:
            side = 1 if ds[ACTOR] < SIDE_SPLIT else 0
            if below(window(ds[GLOBALS['chosen']])) != side:
                ask('1E14', TURN_ID)
                ds[GLOBALS['chosen']] = 0
                value = 1
    elif name == '6F6E':
        ds[ACTOR] = rec[7]
        put16(ds, GLOBALS['step_len'], 0)
        ds[GLOBALS['excluded']] = 0
        ds[GLOBALS['flag53']] = 0
        ds[GLOBALS['kick']] = 0
        ds[GLOBALS['mode']] = 0
    elif name == '759A':
        side = s8(args[0])
        line = LINE_RECORDS + LINE_STRIDE * side
        ds[line & 0xFFFF] = (facing(window(SLOT[side] + 1)) << SHIFT) & 0xFF
        ds[(line + 1) & 0xFFFF] = 0
        put16(ds, line + 2, w16(ds, line))
    elif name == '75E5':
        for side in (1, 0):
            sub = rule('759A', [side, 0], rec, ds, rows, map_a, map_b, queue)
            ds = bytearray(sub[3])
        ds[0xCF3D] = 0
        ds[0xCF3C] = 1
        put16(ds, 0xCF3E, w16(ds, 0xCF3C))
        put16(ds, 0xCF43, w16(ds, 0xCF3C))
    elif name == '760C':
        for i in (0, 1):
            line = LINE_RECORDS + LINE_STRIDE * i
            ds[(line + 1) & 0xFFFF] = 0
            d = facing(window(SLOT[i] + 1)) & 0xFFFF
            for j in range(SLOT[i] + 2, SLOT[i] + 0xC):
                product = (s8(window(j)[1]) * d) & 0xFFFF
                if s16(product) < s8(ds[(line + 1) & 0xFFFF]):
                    ds[(line + 1) & 0xFFFF] = product & 0xFF
            ds[(line + 1) & 0xFFFF] = (s8(ds[(line + 1) & 0xFFFF]) * d) & 0xFF
            pitch('087B', [], line)
            if (s8(ds[(line + 1) & 0xFFFF]) > 0) == (s8(ds[GLOBALS['spot_y']]) > 0) and ds[GLOBALS['start']] and ds[(line + 1) & 0xFFFF]:
                pitch('09A3', [w16(ds, GLOBALS['tile']), w16(ds, line)], 0xCF56)
    elif name == '6F98':
        value = step()
    elif name == '70D5':
        d = facing(rec)
        if not (ds[GLOBALS['flag53']] and s8(ds[GLOBALS['spot_y']]) * d > s8(rec[1]) * d) and rec[7] != ds[ACTOR] and rec[7] != ds[GLOBALS['excluded']]:
            idx = 1 if below(rec) == 0 else 0
            line = abs(s8(ds[SIDE_LINE + LINE_STRIDE * idx]))
            if (d > 0) == (s8(rec[9]) > 0) and abs(s8(rec[9])) >= line and (rec[0x13] == ORDER_STATES[0] or STATE_FIRST <= rec[0x13] <= ORDER_STATES[1] or rec[0x13] == STATE_EXTRA):
                rec[9] = (s8(ds[SIDE_LINE + LINE_STRIDE * idx]) - d) & 0xFF
        lo = (w16(rec, 8) - rec[0]) & 0xFF
        hi = ((w16(rec, 8) >> 8) - rec[1]) & 0xFF
        if w16(rec, 0) == w16(rec, 8):
            rec[0x10] = STOP_CODE
        elif ask('0D3F') & 0xFF:
            rec[0x10] = (1 if s8(lo) > 0 else 0) + 1 if abs(s8(lo)) > 0 else (1 if s8(hi) > 0 else 0) + 3
        else:
            rec[0x10] = (1 if s8(hi) > 0 else 0) + 3 if abs(s8(hi)) > 0 else (1 if s8(lo) > 0 else 0) + 1
        for _ in range(MAX_LOOPS):
            if step():
                break
            rec[0x10] = ask('0D01', DRAW) & 0xFF
        else:
            raise RuntimeError('no draw stops the walk')
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), ds, bytes(map_a), bytes(map_b)
