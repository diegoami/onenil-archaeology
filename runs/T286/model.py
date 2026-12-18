"""T286: the rule of the match engine's line tile set-up and phase start `0AB9:033E`, `0143`, `770E` and `6935` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, map_a, map_b, table2, script)`: `args` the words the routine takes besides the far pointer (`0143(rec, w0, w2)`: [w0, w2] in the order pushed; `770E(line, flag)`, `6935(flag)`:
[flag]), `rec` the bytes of the record the far pointer names (`0143`; `770E` works on the line record `DS:CF3C` in the data segment), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA`
points at, `map_a`, `map_b` the two pitch maps (`DS:D08A`, `D092`; 64 KiB each), `table2` the table `DS:D7D2` points at (its byte +2 is read), `script` {stub: [answers]} for what the routines call and the model does not
compute: `24BC:0D01(n)` (the library's `random(n)`: the answer is the draw), `0AB9:6E28(rec)`, `1998:00D6(w)`, `01E0(w)` and `093F(ptr)`. It returns (the value, the calls made in order, rec, ds, map_a, map_b); the
value is the whole word of `0143`, None for the others.

The pitch-map routine `087B` is F261's rule (`runs/T266/model.py`), called with the state at hand.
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


T266 = _load('t286_t266_model', HERE.parent / 'T266/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
SLOT = (11, 0)                               # DS:0D56, 0D57
LINE_RECORDS, LINE_STRIDE = 0xCF2E, 7        # DS:CF2E + 7 side: the two line records (F278)
LINE_AT = 0xCF3C                             # the record `770E` moves: a line record after the two
SPRITE_BASE = (150, 140)                     # DS:096A, 096B: the base of the index `0143` returns, by whether the record faces backward
TILE_BASE = 0x500                            # `033E`: the index plus this is the line's tile
BLOCKED = (6, 0, 3, 0, 16, 0, 255, 3, 254, 255, 255, 7, 0, 0, 0, 0, 1, 240, 252, 56, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)       # DS:0D36 ... 0D55: the bit set of the blocked tiles (F278)
SPEED = 4                                    # `770E`: the target byte +8 divided by this plus 1 is the byte +7
CLAMP = (-5, 5)                              # `770E`: the range of the byte +7
HEIGHT = {'up': (1, 0x1E), 'down': (-1, -0x1E)}       # `770E`: the point's byte +8: the extremes added to the draw
DRAW = 2                                     # `770E`: random(2)
ROUNDS = 10                                  # `6935`: the rounds of `770E`
FIRST_PHASE = 4                              # `6935`: the argument of `1998:01E0`
SHIFT = 2                                    # `6935`: the table's byte +2 times 4
GLOBALS = {'wide': 0xD0B8, 'excluded': 0xD0A0, 'tile_word': 0xCF5A, 'start': 0xD0BC, 'end': 0xD09E, 'x': 0xCF46, 'y': 0xCF47}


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


def rule(name, args, rec, ds, rows, map_a, map_b, table2, script):
    rec, ds, map_a, map_b = bytearray(rec), bytearray(ds), bytearray(map_a), bytearray(map_b)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def facing_byte(r):                       # `1ECC`: the byte (255 or 1)
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return DIRECTION[below(r) ^ turned]

    def pitch_move(base):                     # F261's `087B` on the 7-byte record at DS:base
        nonlocal map_a, map_b
        record = bytes(ds[(base + i) & 0xFFFF] for i in range(32))
        v = {'D074': ds[0xD074], '0D32': w16(ds, 0xD32), '0D2E': w16(ds, 0xD2E)}
        out = T266.rule('087B', [], record, map_a, map_b, bytes(15 * 256), v, [])
        for i in range(7):
            ds[(base + i) & 0xFFFF] = out['record'][i]
        map_a, map_b = bytearray(out['map_a']), bytearray(out['map_b'])

    def index_of(record, first, second):      # `0143(record, first, second)`: `first` the word pushed first (the new position), `second` the old one; a word, and the toggle of the record's byte +6
        old_x, old_y, new_x, new_y = second & 0xFF, second >> 8, first & 0xFF, first >> 8
        d = s8(facing_byte(record))
        backward = 1 if facing_byte(record) == 0xFF else 0
        base = SPRITE_BASE[backward]
        if old_y != new_y:
            ahead = 1 if s8(new_y) * d > s8(old_y) * d else 0
            backward = 1 if ahead == backward else 0
            base = SPRITE_BASE[backward]
        elif old_x != new_x:
            base = SPRITE_BASE[1] + 2
        base += 6
        result = record[6] + base
        if old_x != new_x or old_y != new_y:
            record[6] = 1 if record[6] == 0 else 0
        return result

    def tiles():                              # `033E()`
        side = 1 if ds[ACTOR] < SIDE_SPLIT else 0
        base = ACTORS + STRIDE * (SLOT[side] + 1)
        for i in (0, 1):
            line = LINE_RECORDS + LINE_STRIDE * i
            actor_rec = bytearray(ds[(base + k) & 0xFFFF] for k in range(32))
            put16(ds, line + 4, index_of(actor_rec, w16(ds, line), w16(ds, line + 2)) + TILE_BASE)
            for k in range(7):                # byte +6 of the record may toggle: write back the 25 bytes
                ds[(base + k) & 0xFFFF] = actor_rec[k]
        actor_rec = bytearray(ds[(base + k) & 0xFFFF] for k in range(32))
        put16(ds, 0xCF40, index_of(actor_rec, w16(ds, 0xCF3C), w16(ds, 0xCF3E)) + TILE_BASE)
        for k in range(7):
            ds[(base + k) & 0xFFFF] = actor_rec[k]

    def cell(row, col):
        return (s8(row) * 0xA0 + s8(col) * 2 + 0x90E) & 0xFFFF

    def move_line(flag):                      # `770E(DS:CF3C, flag)`
        R = LINE_AT
        if flag & 0xFF:
            ds[R + 8] = ds[GLOBALS['y']]
            ds[R + 7] = (s8(ds[GLOBALS['x']]) + 1) & 0xFF
            ds[R + 1] = (ds[R + 1] + s8(DIRECTION[1 if s8(ds[R + 8]) > s8(ds[R + 1]) else 0])) & 0xFF
            ds[R] = (ds[R] + s8(DIRECTION[1 if s8(ds[R + 7]) > s8(ds[R]) else 0])) & 0xFF
            tiles()
            pitch_move(R)
            map_a[cell(ds[R], ds[R + 1])] = ds[R + 4]
            map_a[cell(ds[R], ds[R + 1]) + 1] = ds[R + 5]
            return
        y = s8(ds[GLOBALS['y']])
        if y > 0:
            ds[R + 8] = min(y + HEIGHT['up'][0], s16(ask('0D01', DRAW) + HEIGHT['up'][1])) & 0xFF
        else:
            ds[R + 8] = max(y + HEIGHT['down'][0], s16(HEIGHT['down'][1] - ask('0D01', DRAW))) & 0xFF
        ds[R + 7] = (int(s8(ds[R + 8]) / SPEED) + 1) & 0xFF
        ds[R + 7] = max(CLAMP[0], min(CLAMP[1], s8(ds[R + 7]))) & 0xFF
        if w16(ds, R + 7) != w16(ds, R + 2):
            if ds[R + 8] != ds[R + 1]:
                ds[R + 1] = (ds[R + 1] + s8(DIRECTION[1 if s8(ds[R + 8]) > s8(ds[R + 1]) else 0])) & 0xFF
            if ds[R + 7] != ds[R]:
                ds[R] = (ds[R] + s8(DIRECTION[1 if s8(ds[R + 7]) > s8(ds[R]) else 0])) & 0xFF
            tile = map_b[cell(ds[R], ds[R + 1])]
            if BLOCKED[tile >> 3] & (1 << (tile & 7)):
                put16(ds, R, w16(ds, R + 2))
        tiles()
        pitch_move(R)

    value = None
    if name == '0143':
        value = index_of(rec, args[0], args[1])
    elif name == '033E':
        tiles()
    elif name == '770E':
        move_line(args[0])
    elif name == '6935':
        ds[GLOBALS['wide']] = 0
        ask('01E0', FIRST_PHASE)
        for _ in range(ROUNDS):
            for who in (ACTOR, GLOBALS['excluded']):
                ask('6E28', ('ds', ACTORS + STRIDE * ds[who]))
                ask('00D6', table2[2] << SHIFT)
            move_line(args[0])
        ask('093F', ('ds', 0xCF56))                                   # `1A38()` (F262)
        ds[GLOBALS['start']] = 0
        ds[GLOBALS['end']] = 0
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), ds, bytes(map_a), bytes(map_b)

