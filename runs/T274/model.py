"""T274: the rule of the match engine's action set-ups `0AB9:2CCD`, `2ED4`, `2EEA`, `2EFE`, `2FAA`, `3070` and `3102` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, script)`: `args` the words the routine takes besides the far pointer, in the order pushed (`2CCD(rec, mode, id)`: [id, mode]; `2ED4(rec, id)`: [id]; `2EFE(rec, mode)` and
`2FAA(rec, mode)`: [mode]), `rec` the bytes of the record the far pointer names, `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at, `script` {stub: [answers]} for what the
routines call and the model does not compute: `24BC:0D01(n)` (the library's `random(n)`: the answer is the draw), `24BC:0D1C(n)` and `24BC:0D3F()` (the draws `random(n) = 1`, F187), `1B55:4F89`, `0AB9:1AE2(rec, w)`,
`1A4C`, `293A`, `1DB7(id)` (a byte), `6DC0()`, `4B14(ptr)` and `1998:0134(a, b)`. It returns (the value, the calls made in order, rec, ds); the value is the low byte of `3102`, None for the others.

`2625` is T271's rule (`runs/T271/model.py`), `1BD6` and `1CEC` are T267's (`runs/T267/model.py`), called with the state at hand.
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


T267 = _load('t274_t267_model', HERE.parent / 'T267/model.py')
T271 = _load('t274_t271_model', HERE.parent / 'T271/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
KEEPERS = (1, 12)
RATING_ARG = (18, 20)                        # DS:0A2A, 0A2B: the argument `1BD6` is asked with by `2CCD` (mode 2 takes the second)
LONG = {'rating': (19, 9), 'divisor': (6, 4), 'mode': (11, 10), 'floor': (20, 30)}       # DS:0A32 ..., 0A34 ..., 0A36 ..., 0A38 ...: `2EFE`, by whether its mode is 9
ANNOUNCE = (0x18, 0x17)                      # `2EFE`: the id `1DB7` is given, by whether its mode is 9
LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}             # `2FAA`: the draws and the factors
LOOSE_ID = (0x16, 0x15)                      # `2FAA`: the id by whether its mode is 0xB (0x16) or not (0x15)
BOX = (25, 5)                                # `20F5` (F260): along at least, across at most
SECOND_MODE = 2
WORD_D34 = 0xD34
COUNTERS = 0xD0D5                            # DS:D0D5 + 10 side: a counter `2CCD` raises
GLOBALS = {'x': 0xCF46, 'mark': 0xD0A0, 'chosen': 0xD0A1, 'quiet': 0xD0B7, 'counted': 0xD0B9, 'flag': 0xD1C9, 'kick': 0xCF54}


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def rule(name, args, rec, ds, rows, script):
    rec, ds = bytearray(rec), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def sub(module, routine, *rest):          # a routine of another task's model with the state at hand: its stub calls are ours
        nonlocal rec, ds
        value, made, new_rec, extra, new_ds = module.rule(routine, *rest)
        for call in made:
            calls.append(call)
            if queue.get(call[0]):
                queue[call[0]].pop(0)
        rec, ds = bytearray(new_rec), new_ds
        return value

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def facing(r):
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def draw(n):                              # `232A:076D(n)` is `24BC:0D01(n)`
        return ask('0D01', n & 0xFFFF)

    def sign(v):                              # DS:A338[v > 0], a signed byte
        return s8(DIRECTION[1 if s8(v) > 0 else 0])

    def setup(mode, point):                   # `2625(rec, mode, point)` (F266)
        sub(T271, '2625', [point, mode], rec, ds, rows, queue)

    def moved_by_long_draw(point, rating, divisor, floor):      # the point's high byte plus the low byte of the direction times the larger of `floor` and `random(rating / divisor)`
        kick = max(floor, T267_s16(draw(rating // divisor)))
        return (point + ((facing(rec) * kick) & 0xFF) * 256) & 0xFFFF

    def T267_s16(v):
        return v - 0x10000 if v >= 0x8000 else v

    class Me:                                 # this module's own rule, for the nested calls
        rule = staticmethod(rule)

    def in_box(r):                            # `20F5(r, word +0)`
        point = w16(r, 0)
        return s8(point >> 8) * facing(r) <= -BOX[0] and abs(s8(point)) <= BOX[1]

    def announce(identifier):                 # `1DB7`
        ask('1DB7', identifier)

    value = None
    if name in ('2CCD', '2ED4', '2EEA'):
        identifier, mode = (args[0], args[1]) if name == '2CCD' else (args[0], 1) if name == '2ED4' else (0x14, 2)
        if ds[GLOBALS['chosen']] == rec[7] and ask('0D3F') & 0xFF:
            ask('6DC0')
        else:
            ds[GLOBALS['mark']] = 0
            if mode != SECOND_MODE:
                first = ask('0D3F') & 0xFF
                second = ask('0D3F') & 0xFF
                ds[GLOBALS['x']] = (ds[GLOBALS['x']] + second - first) & 0xFF
            if ds[GLOBALS['quiet']]:
                flag = 0
            else:
                flag = 1 if (sub(T267, '1BD6', [RATING_ARG[1 if mode == SECOND_MODE else 0]], rec, bytes(16), ds, rows, queue) or ask('0D1C', 4) & 0xFF
                             or sub(T267, '1CEC', [], rec, bytes(16), ds, rows, queue)) else 0
            ds[GLOBALS['flag']] = flag
            where = w16(ds, WORD_D34)                                       # `1F5E(rec, DS:0D34)`: both bytes times the direction
            point = (((s8(where >> 8) * facing(rec)) & 0xFF) << 8) | ((s8(where) * facing(rec)) & 0xFF)
            setup(mode, point)
            announce(identifier & 0xFF)
            if not ds[GLOBALS['counted']]:
                ds[COUNTERS + 10 * below(rec)] = (ds[COUNTERS + 10 * below(rec)] + 1) & 0xFF
            if mode == SECOND_MODE:
                ds[GLOBALS['kick']] = 1
            else:
                ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 4) or ask('0D1C', 3) & 0xFF else 0
    elif name == '2EFE':
        mode = args[0]
        ds[GLOBALS['mark']] = 0
        point = w16(ds, GLOBALS['x'])
        k = 1 if mode == 9 else 0
        point = moved_by_long_draw(point, ask('1AE2', 'rec', LONG['rating'][k]), LONG['divisor'][k], LONG['floor'][k])
        setup(LONG['mode'][k], point)
        ds[GLOBALS['kick']] = 1
        announce(ANNOUNCE[k])
    elif name == '2FAA':
        mode = args[0]
        if ask('0D3F') & 0xFF or rec[7] in KEEPERS:
            across = (sign(rec[0]) * LOOSE['near']) & 0xFF
            along = (sign(rec[1]) * draw(LOOSE['draw_keeper'])) & 0xFF
        else:
            across = (sign(rec[0]) * (draw(LOOSE['spread']) + LOOSE['base'])) & 0xFF
            along = (sign(rec[1]) * LOOSE['far']) & 0xFF
        setup(mode, (along << 8) | across)
        ds[GLOBALS['kick']] = 1
        announce(LOOSE_ID[0 if mode == 0xB else 1])
    elif name == '3070':
        if ask('0D3F') & 0xFF:
            sub(Me, '2FAA', [0xB], rec, ds, rows, queue)
        else:
            sub(Me, '2EFE', [0xB], rec, ds, rows, queue)
    elif name == '3102':
        actor_rec = T267.Window(ds, ACTORS + STRIDE * ds[ACTOR])
        value = 0
        if in_box(actor_rec):
            at = (ACTORS + STRIDE * ds[ACTOR]) & 0xFFFF
            outer = rec
            rec = bytearray(actor_rec[i] for i in range(STRIDE)) + bytearray(32 - STRIDE)       # the call is made on the actor's own record in the data segment
            first = len(calls)
            sub(Me, '2FAA', [9], bytes(rec), ds, rows, queue)
            calls[first:] = [tuple(('ds', at) if part == 'rec' else part for part in call) for call in calls[first:]]
            for i in range(STRIDE):
                ds[(at + i) & 0xFFFF] = rec[i]
            rec = outer
            value = 1
        elif ds[GLOBALS['kick']]:
            ask('4B14', ('ds', ACTORS + STRIDE * ds[ACTOR]))
            value = 1
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), b'', ds
