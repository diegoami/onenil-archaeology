"""T295: the rule of the match engine's action chain `0AB9:4AB1`, `40C3`, `4267` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, teams, table2, script)`: `args` the words the routine takes besides the far pointer or the frames (none), `rec` the bytes of the record the far pointer (or the frame's
far pointer) names, `ds` the 64 KiB data segment (changed on a copy), `rows` the rows `DS:D7BA` points at, `teams` the team records (not read), `table2` (not read), `script` {stub: [answers]} for what the routines call and the
model does not compute: `24BC:0D01(n)` (`random(n)`), `0D3F()`, `0AB9:1AE2`, `3102`, `4180`, `4218` (the answers), and the recorded `2625`, `3070`, `3B21`, `47F1`, `6DC0`, `1998:0134`, `0F94`. It returns (the value, the
calls made in order, rec, ds); the value is the byte `4267` returns, None for the others.

`1DB7`, `1E28` are F284's rule (`runs/T289/model.py`), called with the state at hand.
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


T289 = _load('t295_t289_model', HERE.parent / 'T289/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, SECONDARY, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0A0, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
SLOT = (11, 0)                               # DS:0D56, 0D57
SPREAD = 0xA9C                               # DS:0A9C + CF54 (a signed byte): the bound of the draw of `4AB1`
SCORES = 0xD146                              # DS:D146 + 40 side + 2 slot: the words `4267` raises
DRAWS = 0xD12A                               # DS:D12A + 2 side: the bound of the draw of `1BD6`
GLOBALS = {'kick': 0xCF54, 'flag53': 0xCF53, 'x': 0xCF46, 'wide': 0xD0B8, 'chosen': 0xD0A1, 'step_len': 0xCF51, 'mode': 0xD0BB}
AIM_MODE = 6                                 # `4AB1` gives `2625` the mode 6; `40C3` and `4267` give `1BD6` the word 6
GAMBLE = (5, 100)                            # `40C3`: the arguments `1998:0134` gets
RESET_ID, AGAIN_ID, STAGE_ID = 0xE, 0x21, 0xC     # the ids of `1DB7`
KEEPER_ID, FREE_ID = 0x41, 0xB               # `4267`: the codes of `1E28` by the kick flag
RAISE = 10                                   # `4267`: the score added
BOX = (25, 5)                                # `20C5`: |along| at least, |across| at most
REACH = 12                                   # `215D`: the row's role byte plus this
LIMIT = (2, 4, 28)                           # `215D`: DS:0A12 (2, 4) and the threshold of |byte +1|
DRAW_BONUS = 2                               # `4AB1`: random(n) + 2
PLAYERS_ROLE = 6                             # the byte +6 of a row
ROW_BYTES = 8
POINT_WORD = 0xCF46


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

    def sub(result):                          # the calls of a rule called with the rest of the script
        for call in result[1]:
            calls.append(call)
        return result[2], result[3]

    def at(i):
        return (ACTORS + STRIDE * i) & 0xFFFF

    def side_of_actor():
        return 1 if ds[ACTOR] < SIDE_SPLIT else 0

    def facing(r):                            # `1ECC(record)`: the signed direction
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[(1 if r[7] < SIDE_SPLIT else 0) ^ turned])

    def goalkeeper(i):                        # `0000(i)`
        return i == 1 or i == 12

    def agree(r):                             # `1E4E(record)`
        return (1 if r[7] < SIDE_SPLIT else 0) == side_of_actor()

    def reset(r):                             # `6F6E(rec)` (F278)
        ds[ACTOR] = r[7]
        put16(ds, GLOBALS['step_len'], 0)
        ds[SECONDARY] = 0
        ds[GLOBALS['flag53']] = 0
        ds[GLOBALS['kick']] = 0
        ds[GLOBALS['mode']] = 0

    def helper(code):                         # `1DB7(code)`
        out = T289.rule('1DB7', [code], b'', ds, rows, teams, {})
        ds[:] = sub(out)[1]

    def event(code):                          # `1E28(code, rec)`
        out = T289.rule('1E28', [code], rec, ds, rows, teams, {})
        ds[:] = sub(out)[1]

    def beaten(w):                            # `1BD6(rec, w)`
        side = 1 if rec[7] < SIDE_SPLIT else 0
        r = ask('0D01', w16(ds, DRAWS + 2 * side))
        rating = ask('1AE2', 'rec', w) & 0xFFFF
        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0

    def in_box(point):                        # `20C5(point)`
        return 1 if abs(s8(point >> 8)) >= BOX[0] and abs(s8(point & 0xFF)) <= BOX[1] else 0

    def toward(point):                        # `20F5(rec, point)`: the point behind, in the box
        product = s16(s8(point >> 8) * facing(rec))
        return in_box(point) if product < 0 else 0

    def close(r):                             # `215D(rec)`: the near test
        if s8(r[1]) * facing(r) < 0:
            return 0
        reach = rows[ROW_BYTES * w16(r, 0xE) + PLAYERS_ROLE] + REACH
        if abs(s8(r[1])) < reach:
            return 0
        limit = LIMIT[1] if abs(s8(r[1])) > LIMIT[2] else LIMIT[0]
        return 1 if abs(s8(r[0])) <= limit else 0

    def aim():                                # `4AB1(rec)`
        word = w16(rec, 0)
        parts = [word & 0xFF, word >> 8]
        for i in (0, 1):
            draw = ask('0D01', ds[(SPREAD + s8(ds[GLOBALS['kick']])) & 0xFFFF]) + DRAW_BONUS
            step = s8(DIRECTION[ask('0D3F') & 0xFF])
            parts[i] = (parts[i] + draw * step) & 0xFF
        reset(rec)
        ask('2625', 'rec', AIM_MODE, parts[0] + 256 * parts[1])

    def chain():                              # `40C3(frame)`
        if goalkeeper(ds[ACTOR]):
            return
        ask('3B21', ('ds', at(ds[ACTOR])))
        if ds[GLOBALS['kick']] == 0:
            ask('0134', *GAMBLE)
            if beaten(AIM_MODE):
                reset(rec)
                helper(RESET_ID)
                return
        elif toward(w16(ds, POINT_WORD)):
            ask('3070', 'rec')
            return
        aim()
        helper(RESET_ID)
        helper(AGAIN_ID)

    def act():                                # `4267(frame)` (a byte)
        if ds[GLOBALS['wide']] == 0:
            return 0
        if not w16(rec, 0) == w16(ds, POINT_WORD) and w16(ds, at(ds[ACTOR])) != w16(rec, 0):
            return 0
        if agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]) or close(rec):
            return 0
        if s16(s8(rec[1]) * facing(rec)) > 0 and not beaten(AIM_MODE):
            return 0
        if ds[GLOBALS['chosen']] > 0:
            ask('6DC0')
            return 1
        if goalkeeper(rec[7]):
            ask('47F1', 'rec')
            return 1
        event(KEEPER_ID if ds[GLOBALS['kick']] else FREE_ID)
        if ask('4180') & 0xFF or ask('4218') & 0xFF or ask('3102') & 0xFF or goalkeeper(ds[ACTOR]):
            return 1
        ask('3B21', 'rec')
        if ds[GLOBALS['kick']] == 0:
            helper(STAGE_ID)
        else:
            slot = ds[(at(ds[ACTOR]) + 7) & 0xFFFF]
            slot = (slot - 11) & 0xFF if slot > 11 else slot
            spot = (SCORES + 0x28 * side_of_actor() + 2 * slot) & 0xFFFF
            put16(ds, spot, w16(ds, spot) + RAISE)
        return 1

    value = None
    if name == '4AB1':
        aim()
    elif name == '40C3':
        chain()
    elif name == '4267':
        value = act()
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), ds
