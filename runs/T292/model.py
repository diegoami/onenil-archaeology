"""T292: the rule of the match engine's event queue and scene set-up `0AB9:0F94`, `0F42`, `0E45`, `0D7E`, `4F95`, `0207`, `02D7`, `03BB` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, teams, table2, script)`: `args` the words in the order the routine takes them (`0F94`, `0E45`: the words pushed, the first pushed first: [side, w8, w6, code]; `0F42`, `0D7E`: the
words of the caller's frame at +4, +6, +8, +0xA: [code, w6, w8, side]; `0207`: the scene index, the parent's local), `rec` the bytes of the record the far pointer names (`02D7`; `0207`'s parent's), `ds` the 64 KiB data segment
(changed on a copy), `rows` the rows `DS:D7BA` points at, `teams` the team records `DS:D7C2` points at, `table2` the bytes `DS:D0C0` points at (byte 0: the mode of `0207`), `script` {stub: [answers]} for what the routines
call and the model does not compute: `24BC:0D01(n)` (the library's `random(n)`), `0D3F()`, `1B55:4F89(w)` and `0AB9:09BD(...)`. It returns (the value, the calls made in order, rec, ds); the value is the low byte of
`0E45`, `0D7E` and `0207`, None for the others.

`0143`, `033E` are F281's rule (`runs/T286/model.py`), `1D3A` F284's (`runs/T289/model.py`), called with the state at hand.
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


T286 = _load('t292_t286_model', HERE.parent / 'T286/model.py')
T289 = _load('t292_t289_model', HERE.parent / 'T289/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
SLOT = (11, 0)                               # DS:0D56, 0D57
QUEUE, ENTRY = 0xA52A, 6                     # DS:A52A + 6 n: the queue's records of 6 bytes (code, two team words, the side)
COUNT = 0x380                                # the number of the last record, 1 ... LAST
LAST = 0x6A4
SIDE_COUNTS = 0xD1C0                         # DS:D1C0 + 2 side: a word per side
WEIGHTS = 0x97A                              # DS:097A + code (signed byte): the weight of an event code
SCORES = 0xD146                              # DS:D146 + 40 side + 2 w8: the words `0F42` adds the weight to
TEAM_WORDS = 0xD6E4
TEAM_SIZE = 0x3E
NEXT_FLAG = 0xFF                             # `0E45`: the byte +0 of the record after the last
SHOWN = (0xD08A, 0xD09A)                     # `0F94` copies the far pointer DS:D08A to D09A
MARK = (0x2A, 4)                             # `0F94`: the id 0x2A and the base 4 of the second word `09BD` is given
ROLE_TABLE = 0x8716                          # DS:8716 + role (`0207`, mode 1)
MODE_TABLES = (0x96C, 0x96E)                 # DS:096C ..., 096E ... (modes 3 and 2)
CODE_BASE = 0x2F                             # `0207`, mode 4: (index - 1) mod 11 + 0x2F
DRAW = 10                                    # `4F95`: random(10)
GOALKEEPER_BYTES, SIDE_BYTES = 0xD0CA, 0xD0C8     # DS:D0CA + side, D0C8 + side: the high byte of the word +4 of `02D7`
LONG = (0x19, 10, 7)                         # `4F95`: random(0x19) + 10, the factor 7
SHORT = (0x24, 5)                            # `4F95`: the factor 0x24, random(5)
POINT = 0x0A                                 # `4F95`: the word +0xA is the point `1F5E` turns
PLAYERS = 22
MAP = bytes(65536)


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


def rule(name, args, rec, ds, rows, teams, table2, script):
    rec, ds = bytearray(rec), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def sub(result):                          # the calls of a rule called with the rest of the script: they join this one's and use its answers
        value, sub_calls, out_rec, out_ds = result[0], result[1], result[2], result[3]
        for call in sub_calls:
            calls.append(call)
            if queue.get(call[0]):
                queue[call[0]].pop(0)
        return value, out_rec, out_ds

    def at(i):
        return (ACTORS + STRIDE * i) & 0xFFFF

    def record(i):
        return bytearray(ds[(at(i) + k) & 0xFFFF] for k in range(32))

    def write_record(i, r):
        for k in range(7):
            ds[(at(i) + k) & 0xFFFF] = r[k]

    def side_of_actor():
        return 1 if ds[ACTOR] < SIDE_SPLIT else 0

    def facing(r):                            # `1ECC(record)`: the signed direction
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[(1 if r[7] < SIDE_SPLIT else 0) ^ turned])

    def team_word(side, w):                   # the word of the side's team record: 0 when w is 0
        if w == 0:
            return 0
        base = (w16(ds, TEAM_WORDS + 2 * s8(side)) * TEAM_SIZE - TEAM_SIZE) & 0xFFFF
        return w16(teams, base + 2 * w - 2)

    def current_differs(code, w8, w6, side):  # `0D7E`: 1 when the new event is not the last record
        at_end = (QUEUE + ENTRY * w16(ds, COUNT)) & 0xFFFF
        same = (code & 0xFF == ds[at_end] and team_word(side, w8) == w16(ds, at_end + 1) and team_word(side, w6) == w16(ds, at_end + 3) and side & 0xFF == ds[(at_end + 5) & 0xFFFF])
        return 0 if same else 1

    def step_count(n):                        # `24BC:042B(n, 1, 0x6A4, 1)`: the next number of the queue
        return n + 1 if n + 1 <= LAST else n + 1 - LAST

    def append(side, w8, w6, code):           # `0E45`
        if w16(ds, COUNT) != 0 and not current_differs(code, w8, w6, side):
            return 0
        put16(ds, SIDE_COUNTS + 2 * s8(side), w16(ds, SIDE_COUNTS + 2 * s8(side)) + 1)
        n = step_count(w16(ds, COUNT))
        put16(ds, COUNT, n)
        at_n = (QUEUE + ENTRY * n) & 0xFFFF
        ds[at_n] = code & 0xFF
        put16(ds, at_n + 1, team_word(side, w8))
        put16(ds, at_n + 3, team_word(side, w6))
        ds[(at_n + 5) & 0xFFFF] = side & 0xFF
        ds[(QUEUE + ENTRY * step_count(n)) & 0xFFFF] = NEXT_FLAG
        return 1

    def weigh(side, w8, code):                # `0F42`
        weight = s8(ds[(WEIGHTS + s8(code)) & 0xFFFF])
        spot = (SCORES + 0x28 * s8(side) + 2 * w8) & 0xFFFF
        put16(ds, spot, w16(ds, spot) + weight)

    def turned_point(r, point):               # `1F5E(rec, point)`: the two bytes of the point each times the direction
        d = facing(r)
        return ((s8(point & 0xFF) * d) & 0xFF) | (((s8(point >> 8) * d) & 0xFF) << 8)

    def goalkeeper(i):                        # `0000(i)`
        return i == 1 or i == 12

    def scene(local, r):                      # `0207`: the parent's local index `local`, the record `r` (the parent's argument)
        mode = table2[0]
        below = 1 if local < SIDE_SPLIT else 0
        if mode == 0:
            result = T286.rule('0143', [w16(r, 0), w16(r, 2)], r, ds, rows, MAP, MAP, table2, {})
            r[:] = result[2]
            return result[0] & 0xFF
        if mode == 1:
            return ds[(ROLE_TABLE + rows[8 * w16(ds, at(local) + 0xE) + 6]) & 0xFFFF]
        if mode == 2:
            word, signed = w16(ds, TURN_WORD), s8(ds[TURN_BYTE])
            turned = 1 if word > signed else 0                  # a negative byte always turns (the 32-bit signed compare of `0207`)
            return ds[MODE_TABLES[1] + (below ^ turned)]
        if mode == 3:
            return ds[MODE_TABLES[0] + below]
        if mode == 4:
            return (((local - 1) & 0xFFFF) % 11 + CODE_BASE) & 0xFF
        raise ValueError(mode)

    def scene_word(r):                        # `02D7(rec)`: the word +4 of a scene record
        index = r[7]
        side = 1 if r[7] < SIDE_SPLIT else 0
        if goalkeeper(index):
            put16(r, 4, (ds[(GOALKEEPER_BYTES + side) & 0xFFFF] << 8) + 1)
        else:
            put16(r, 4, (ds[(SIDE_BYTES + side) & 0xFFFF] << 8) + scene(index, r))

    def set_up():                             # `4F95()`
        if goalkeeper(ds[ACTOR]):
            r = record(ds[ACTOR])
            put16(ds, at(ds[ACTOR]) + 8, turned_point(r, w16(r, POINT)))
            ds[ACTOR] = (SLOT[side_of_actor()] + ask('0D01', DRAW) + 1) & 0xFF
            _, _, out_ds = sub(T289.rule('1D3A', [], b'', ds, rows, teams, queue))
            ds[:] = out_ds
        r = record(ds[ACTOR])
        here = at(ds[ACTOR])
        if ds[0xD074]:
            put16(ds, here + 8, w16(ds, here))
        elif ask('0D3F') & 0xFF:
            ds[here + 9] = ((ask('0D01', LONG[0]) + LONG[1]) * facing(r)) & 0xFF
            ds[here + 8] = (s8(DIRECTION[ask('0D3F') & 0xFF]) * LONG[2]) & 0xFF
        else:
            ds[here + 9] = (facing(r) * SHORT[0]) & 0xFF
            drawn = ask('0D01', SHORT[1])
            ds[here + 8] = (drawn * s8(DIRECTION[ask('0D3F') & 0xFF])) & 0xFF

    value = None
    if name == '0F42':
        weigh(args[3], args[2], args[0])
    elif name == '0D7E':
        value = current_differs(args[0], args[2], args[1], args[3])
    elif name == '0E45':
        value = append(args[0], args[1], args[2], args[3])
    elif name == '0F94':
        side, w8, w6, code = args
        weigh(side, w8, code)
        if append(side, w8, w6, code):
            n = w16(ds, COUNT)
            for i in (n, n - 1, n - 2):
                if i > 0:
                    ask('09BD', MARK[0], MARK[1] - (n - i), i)
            ds[SHOWN[1]:SHOWN[1] + 4] = ds[SHOWN[0]:SHOWN[0] + 4]
    elif name == '4F95':
        set_up()
    elif name == '0207':
        value = scene(args[0], rec)
    elif name == '02D7':
        scene_word(rec)
    elif name == '03BB':
        for i in range(1, PLAYERS + 1):
            r = record(i)
            scene_word(r)
            for k in range(8):
                ds[(at(i) + k) & 0xFFFF] = r[k]
        ds[:] = T286.rule('033E', [], b'', ds, rows, MAP, MAP, table2, {})[3]
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), ds
