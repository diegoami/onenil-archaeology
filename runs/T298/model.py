"""T298: the rule of the match engine's action loop `0AB9:448C` and reaction `4BE5` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, teams, table2, script)`: `args` none, `rec` the bytes of the record the far pointer (or the parent's frame) names, `ds` the 64 KiB data segment (changed on a copy), `rows` the
rows `DS:D7BA` points at, `teams`, `table2` (not read), `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01(n)` (`random(n)`), `0D1C(n)`, `1AE2`, the nested `43D2`, `3D66`, `406A`,
`4267`, `4416`, `4B4C`, `4B6B` (the answers), and the recorded `3070`, `2EEA`, `2ED4`, `3977`, `3846`, `35F8`, `4DFF`, `0F94`. It returns (the value, the calls made in order, rec, ds); the value is the local byte `4BE5`
leaves in its parent's frame (at -1), None for `448C`.

`1E28` is F284's rule (`runs/T289/model.py`), called with the state at hand.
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


T289 = _load('t298_t289_model', HERE.parent / 'T289/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, SECONDARY, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0A0, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
POINT, POINT_Y, STEP = 0xCF46, 0xCF47, 0xCF51
FLAG53, KICK, WIDE, WIDE2, MODE = 0xCF53, 0xCF54, 0xD0B8, 0xD0B7, 0xD0BB
DRAWS = 0xD12A                               # DS:D12A + 2 side: the bound of the draw of `1BD6`
TAKERS = (0xD0A4, 0xD0A2)                    # DS:D0A4 + side, D0A2 + side: the two players of a side the actor may take
ID_TABLES = (0xAA0, 0xA9E)                   # DS:0AA0 + the side flag: the id of `2ED4`; DS:0A9E + the side flag: the word of `1BD6`
OBLIQUE = (0x14, 3)                          # `448C`: |CF47| above, |CF46| above
KICK_DRAWS = (4, 0x19, 3)                    # `448C`: random(4) + 0x19, then random(3) - random(3)
ROLE_SLOT = 2                                # `448C`: the slot 2 or the role 1 of the row
ROLE = 1
LIMITS = (10, 5)                             # `4BE5`: the weighted distance above 10 (the flag); `1BD6` words 0xA, 0xF, 7
WORDS = (0xA, 0xF, 7)
LIMIT_DRAW = 4                               # `4BE5`: `0D1C(4)`
EVENTS = (0x19, 0x23, 0x22)                  # `4BE5`: the codes of `1E28`
BOX = (25, 5)
REACH = 12
LIMIT = (2, 4, 28)
PLAYERS_ROLE = 6
ROW_BYTES = 8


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


def rule(name, args, rec, ds, rows, teams, table2, script):
    rec, ds = bytearray(rec), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def at(i):
        return (ACTORS + STRIDE * i) & 0xFFFF

    def side_of_actor():
        return 1 if ds[ACTOR] < SIDE_SPLIT else 0

    def side_of(r):                           # `1CBB(record)`
        return 1 if r[7] < SIDE_SPLIT else 0

    def facing(r):                            # `1ECC(record)`: the signed direction
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[side_of(r) ^ turned])

    def goalkeeper(i):                        # `0000(i)`
        return i == 1 or i == 12

    def agree(r):                             # `1E4E(record)`
        return 1 if side_of(r) == side_of_actor() else 0

    def behind(r):                            # `1F33(record)`
        return 1 if s8(r[1]) * facing(r) < 0 else 0

    def reset(r):                             # `6F6E(rec)` (F278)
        ds[ACTOR] = r[7]
        put16(ds, STEP, 0)
        ds[SECONDARY] = 0
        ds[FLAG53] = 0
        ds[KICK] = 0
        ds[MODE] = 0

    def event(code):                          # `1E28(code, rec)`
        out = T289.rule('1E28', [code], rec, ds, rows, teams, {})
        calls.extend(out[1])
        ds[:] = out[3]

    def beaten(w):                            # `1BD6(rec, w)`
        r = ask('0D01', w16(ds, DRAWS + 2 * side_of(rec)))
        rating = ask('1AE2', 'rec', w) & 0xFFFF
        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0

    def in_box(point):                        # `20C5(point)`
        return 1 if abs(s8(point >> 8)) >= BOX[0] and abs(s8(point & 0xFF)) <= BOX[1] else 0

    def toward(point, sign):                  # `20F5` (sign -1: the point behind) and `2129` (sign 1: ahead): in the box
        product = s16(s8(point >> 8) * facing(rec))
        return in_box(point) if (product < 0 if sign < 0 else product > 0) else 0

    def close():                              # `215D(rec)`
        if behind(rec):
            return 0
        reach = rows[ROW_BYTES * w16(rec, 0xE) + PLAYERS_ROLE] + REACH
        if abs(s8(rec[1])) < reach:
            return 0
        limit = LIMIT[1] if abs(s8(rec[1])) > LIMIT[2] else LIMIT[0]
        return 1 if abs(s8(rec[0])) <= limit else 0

    def loop():                               # `448C(rec)`
        for stub in ('43D2', '3D66', '406A', '4267'):
            if ask(stub) & 0xFF:
                return
        if goalkeeper(ds[ACTOR]) and ds[FLAG53] == 0:
            ask('3977', 'rec')
            return
        if not behind(rec) and agree(rec) and abs(s8(ds[POINT_Y])) > OBLIQUE[0] and abs(s8(ds[POINT])) > OBLIQUE[1]:
            across = (facing(rec) & 0xFFFF) * (ask('0D01', KICK_DRAWS[0]) + KICK_DRAWS[1])
            rec[9] = across & 0xFF
            first = ask('0D01', KICK_DRAWS[2])
            second = ask('0D01', KICK_DRAWS[2])
            rec[8] = (second - first) & 0xFF
        elif ds[MODE] == 5 and w16(ds, STEP) > 0:
            put16(rec, 8, w16(ds, POINT))
        else:
            route = None
            if ds[WIDE] == 0:
                route = 'rest'
            else:
                if ds[SECONDARY] != 0:
                    slot = rec[7] - 11 if rec[7] > 11 else rec[7]
                    if slot != ROLE_SLOT and rows[ROW_BYTES * w16(rec, 0xE) + PLAYERS_ROLE] != ROLE:
                        route = 'rest'
                if route is None:
                    if ds[FLAG53] == 0 and agree(rec):
                        route = 'rest'
                    elif ask('4416') & 0xFF:
                        route = 'point'
                    elif ds[(TAKERS[0] + side_of(rec)) & 0xFFFF] == rec[7] or ds[(TAKERS[1] + side_of(rec)) & 0xFFFF] == rec[7]:
                        route = 'point'
                    else:
                        route = 'rest'
            if route == 'point':
                put16(rec, 8, w16(ds, POINT))
            else:
                ask('3846', 'rec')
        ask('35F8', 'rec')
        if ds[FLAG53]:
            ask('4DFF', 'rec')

    local = 0

    def reaction():                           # `4BE5(frame)`
        nonlocal local
        if not agree(rec) and goalkeeper(ds[ACTOR]) and w16(ds, STEP) > 0:
            return
        if ds[WIDE] == 0 and ds[WIDE2] == 0:
            return
        distance = (abs(s16(w16(ds, POINT + 7))) + abs(s16(w16(ds, POINT + 9)))) * w16(ds, POINT + 0xB) & 0xFFFF
        local = 1 if distance > LIMITS[0] else 0
        if ds[KICK] != 0:
            if local == 0 and beaten(WORDS[0]):
                if toward(w16(ds, POINT), -1):
                    ask('3070', 'rec')
                elif toward(w16(ds, POINT), 1):
                    if not ask('4B4C') & 0xFF:
                        ask('2EEA', 'rec')
                else:
                    ask('4B6B')
            return
        if local != 0:
            if beaten(WORDS[2]):
                ask('4B6B')
            return
        if close():
            if (beaten(WORDS[1]) and ask('0D1C', LIMIT_DRAW) & 0xFF) or agree(rec):
                if ask('4B4C') & 0xFF:
                    return
                if agree(rec) and w16(ds, STEP) > 0 and ds[MODE] != 2:
                    ask('2EEA', 'rec')
                else:
                    ask('2ED4', 'rec', ds[ID_TABLES[0] + agree(rec)])
                return
        if w16(ds, STEP) != 0 and not beaten_id():
            return
        if agree(rec):
            event(EVENTS[0] if ds[ACTOR] == rec[7] else EVENTS[1])
        else:
            event(EVENTS[2])
        reset(rec)

    def beaten_id():                          # `1BD6(rec, DS:0A9E[1E4E(rec)])`
        return beaten(ds[ID_TABLES[1] + agree(rec)])

    value = None
    if name == '448C':
        loop()
    elif name == '4BE5':
        reaction()
        value = local
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), ds
