"""T271: the rule of the match engine's kick set-up `0AB9:2625` and its callers `2BC6`, `2C3D`, `2C84`, `2E53` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, script)`: `args` the words the routine takes besides the far pointer (`2625(rec, mode, point)`: [point, mode] in the order pushed; `2C3D(rec, slot)`: [slot]), `rec` the bytes of
the record the far pointer names, `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at, `script` {stub: [answers]} for what the routines call and the model does not compute:
`24BC:0D01(n)` (the library's `random(n)`: the answer is the draw), `24BC:0D1C(n)` and `24BC:0D3F()` (the draws `random(n) = 1`, F187), `1B55:4F89(row)`, `0AB9:1AE2(rec, w)`, `1A4C(rec, w)`, `293A(rec, w)`,
`1DB7(id)`, `6DC0()` and `1998:0134(a, b)`. It returns (the calls made in order, rec, ds); the routines return no value (the high byte of AX is stale).

The routines of F262 (`1BD6`, `2DB4`, `3B21`), F265 (`24EB`, `2505`) and F260 are called through their own models (`runs/T267/model.py`, `runs/T270/model.py`) with the state at hand.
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


T267 = _load('t271_t267_model', HERE.parent / 'T267/model.py')
T270 = _load('t271_t270_model', HERE.parent / 'T270/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
RATING_ARG = (24, 17, 19, 21, 22, 13, 11, 12, 1, 9, 4, 19)          # DS:0A15 + mode: the argument `1AE2` and `1BD6` are asked with
KICK_FLAG = (5, 4)                           # DS:0A26, 0A27: the id `2BC6` announces, by the flag D0A0 == 0
BEHIND_MODE = (6, 8)                         # DS:0A28, 0A29: the mode `2C3D` asks, by `1F33`
SEARCH_ID = (15, 16)                         # DS:0A30, 0A31: the id `2E53` announces
KEEPERS = (1, 12)
GLOBALS = {'x': 0xCF46, 'y': 0xCF47, 'flag': 0xCF53, 'step_x': 0xCF4D, 'step_y': 0xCF4F, 'length': 0xCF51, 'mode': 0xD0BB, 'aim_x': 0xD0A6, 'aim_y': 0xD0A7, 'mark': 0xD0A0, 'wild': 0xD0B6, 'kick': 0xCF54, 'chosen': 0xD0A1}
NEAR_LENGTH = 0x14                           # mode 6: a length above this makes the mode 7
FLOOR = 2                                    # the length divided by the step is at least 2
SLOT_SHIFT = 5                               # `2E53`: the point is moved by 5 along the sign of the byte +0
LONG_KICK = 0x1E                             # `2BC6`: the draw is at least 30
MODES_RATED = (1, 4)                         # the modes 1 ... 4 take the length from the rating
ALONG, ACROSS = 25, 5                        # `20F5` (F260): the box
SOUND = (1, 10)                              # the arguments of `1998:0134`


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


def s16(v):
    v &= 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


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
        return value, extra

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def facing(r):
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def draw(n):                              # `232A:076D(n)` is `24BC:0D01(n)`
        return ask('0D01', n & 0xFFFF)

    def get(key):
        return ds[GLOBALS[key]]

    def get16(key):
        return w16(ds, GLOBALS[key])

    def set16(key, v):
        put16(ds, GLOBALS[key], v)

    def two_way(index):                       # DS:A338[index] as a word: -1 or 1
        return s8(DIRECTION[index]) & 0xFFFF

    def setup(mode, point):                   # `2625(rec, mode, point)`
        rec[0x10] = 5
        ds[GLOBALS['flag']] = 1
        ds[ACTOR] = rec[7]
        dx = s8(point - get('x'))
        dy = s8((point >> 8) - get('y'))
        set16('step_x', 0)
        set16('step_y', 0)
        if abs(dx) > abs(dy):
            set16('step_x', two_way(1 if dx > 0 else 0))
            set16('length', abs(dx))
            if abs(dy) >= abs(dx) // 2:
                set16('step_y', two_way(1 if dy > 0 else 0))
                set16('length', get16('length') + abs(dy))
        else:
            set16('step_y', two_way(1 if dy > 0 else 0))
            set16('length', abs(dy))
            if abs(dx) > 0 and abs(dx) >= abs(dy) // 2:
                set16('step_x', two_way(1 if dx > 0 else 0))
                set16('length', get16('length') + abs(dx))
                set16('step_y', get16('step_y') << 1)
        if mode == 6:
            if get16('length') > NEAR_LENGTH:
                mode = 7
            elif rec[7] in KEEPERS and s8(w16(ds, GLOBALS['x']) >> 8) * facing(rec) <= -ALONG and abs(s8(w16(ds, GLOBALS['x']))) <= ACROSS:       # `20F5(rec, DS:CF46)` (F260)
                mode = 8
        ds[GLOBALS['mode']] = mode & 0xFF
        if MODES_RATED[0] <= mode <= MODES_RATED[1]:
            set16('length', max((get16('length') + 5) & 0xFFFF, ask('1AE2', 'rec', RATING_ARG[mode]) // 3))
        elif mode != 8 and get16('length') > 1 and ds[ACTOR] != get('mark') and not sub(T267, '1BD6', [RATING_ARG[mode]], rec, bytes(16), ds, rows, queue)[0]:
            ds[GLOBALS['mark']] = 0
            if rec[7] in KEEPERS:
                pass
            elif mode == 5:
                set16('length', get16('length') + draw(get16('length') >> 1))
            elif ask('0D3F') & 0xFF or get('wild'):
                set16('length', get16('length') - draw(get16('length') >> 1))
            elif get16('step_x') == 0:
                set16('step_x', two_way(s8(ask('0D3F') & 0xFF)))
                set16('step_y', get16('step_y') + two_way(1 if s16(get16('step_y')) > 0 else 0))
            elif abs(s16(get16('step_y'))) == 1:
                set16('step_y', 0)
            else:
                set16('step_y', two_way(s8(ask('0D3F') & 0xFF)))
        ds[GLOBALS['wild']] = 0
        length = max(FLOOR, get16('length') // (abs(s16(get16('step_y'))) + abs(s16(get16('step_x')))))
        set16('length', length)
        set16('aim_x', get16('x'))
        ds[GLOBALS['aim_y']] = (ds[GLOBALS['aim_y']] + s16(get16('step_y')) * length) & 0xFF
        ds[GLOBALS['aim_x']] = (ds[GLOBALS['aim_x']] + s16(get16('step_x')) * length) & 0xFF
        ask('0134', *SOUND)
        sub(T270, '2505', rec, bytes(18), ds, queue)

    def long_kick():                          # `2BC6(rec)`
        point = get16('x')
        kick = max(LONG_KICK, s16(draw(ask('1AE2', 'rec', 4) >> 2)))
        point = (point + ((facing(rec) * kick) & 0xFF) * 256) & 0xFFFF
        ds[GLOBALS['mark']] = 0xFF
        setup(10, point)
        ds[GLOBALS['kick']] = 1
        ask('1DB7', KICK_FLAG[1 if get('mark') == 0 else 0])
        ds[GLOBALS['mark']] = 0

    if name == '2625':
        setup(args[1], args[0])
    elif name == '2BC6':
        long_kick()
    elif name == '2C3D':
        ds[GLOBALS['mark']] = args[0] & 0xFF
        point = w16(ds, ACTORS + STRIDE * args[0])
        setup(BEHIND_MODE[1 if facing(rec) * s8(rec[1]) < 0 else 0], point)
        ask('1DB7', 3)
        ds[GLOBALS['kick']] = ask('0D3F') & 0xFF
        sub(T267, '3B21', [], rec, bytes(16), ds, rows, queue)
    elif name == '2C84':
        if get('chosen'):
            ask('6DC0')
        elif ask('0D3F') & 0xFF:
            long_kick()
        else:
            sub(T270, '24EB', rec, bytes(18), ds, queue)
    elif name == '2E53':
        local = w16(sub(T267, '2DB4', [rec[7]], rec, bytes(16), ds, rows, queue)[1], 0)
        if local:
            local = (local & 0xFF00) | ((local + SLOT_SHIFT if s8(rec[0]) < 0 else local - SLOT_SHIFT) & 0xFF)
            ds[GLOBALS['mark']] = 0xFF
            setup(5, local)
            ask('1DB7', SEARCH_ID[1 if get('mark') == 0 else 0])
            ds[GLOBALS['mark']] = 0
            ds[GLOBALS['kick']] = 1 if ask('0D1C', 8) & 0xFF == 0 else 0
            sub(T267, '3B21', [], rec, bytes(16), ds, rows, queue)
    else:
        raise ValueError(name)
    return None, calls, bytes(rec), b'', ds
