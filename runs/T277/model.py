"""T277: the rule of the match engine's step of a player `0AB9:3977`, `3BCF`, `3D66` and `35F8` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, frame, ds, rows, rows15, teams, script)`: `rec` the bytes of the record the far pointer names (for the nested `3BCF` and `3D66`: the record the parent's frame points at, at `bp + 6`),
`frame` the parent's frame window (18 bytes, the pointer to the record at `bp + 6`), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at (byte +6 the role), `rows15` the
15-byte rows `DS:D7BE` points at, `teams` the team records `DS:D7C2` points at, `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01(n)` (`random(n)`: the answer is the draw),
`24BC:0D1C(n)` and `24BC:0D3F()` (the draws `random = 1`, F187), `1B55:4F89`, `0AB9:1AE2(rec, w)`, `1A4C(rec, w)`, `293A(rec, w)`, `1DB7(id)`, `6DC0()`, `4B14(ptr)` and `1998:0134(a, b)`. It returns (None, the calls
made in order, rec, frame, ds): the routines return no value that is checked (the byte of `3D66` is its own flag, 1 when the record is the actor's).

The routines of F262, F264, F265, F266, F269 are called through their own models with the state at hand (`runs/T267/model.py`, `T269`, `T270`, `T271`, `T274`).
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


T267 = _load('t277_t267_model', HERE.parent / 'T267/model.py')
T269 = _load('t277_t269_model', HERE.parent / 'T269/model.py')
T270 = _load('t277_t270_model', HERE.parent / 'T270/model.py')
T271 = _load('t277_t271_model', HERE.parent / 'T271/model.py')
T274 = _load('t277_t274_model', HERE.parent / 'T274/model.py')

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
KEEPERS = (1, 12)
THRESHOLD_STOP = T269.THRESHOLD_STOP         # DS:0A77 ...: by 4 x + category (F264)
THRESHOLD_GO = T269.THRESHOLD_GO             # DS:0A67 ...: by 8 x + 4 y + category (F264)
CHOICE = (4, 3)                              # DS:0A80, 0A81: the draw `3BCF` asks for a role 12 or 13 (by role == 12)
ROLE_DRAW = (3, 2, 1, 2, 2, 2, 2, 2, 2, 2, 3, 3, 3, 3)             # DS:0A81 + role: the draw `3D66` asks, by the roles 0 ... 13
CYCLE, CYCLE_TABLE, CYCLE_WRAP = 0xD072, 0xCF71, 0xFF
BOX = (25, 5)                                # `2129` (F260): along at least, across at most
LIMIT = (2, 4)                               # DS:0A12, 0A13: the nearness `215D` allows
FAR_LIMIT, ROW_SPAN = 0x1C, 12
KEEPER_ROW = 0x1A                            # `3D66`: the keeper's line, in absolute value
TARGET = {'center': 0x26, 'edge': 0x14}
STATE_WIDE, STATE_FAR = 9, 0xB               # `3977`: the states of the byte +0x13 that take the wide target
REACH_LIMIT = 0x14                           # `3977`: the state 0xB takes the wide target above this
LOW_FLOOR = 0x14                             # `3977`: the least value the limit table gives the byte +0xD
CLAMP_TOP = 0x2A
STEP_ID, STEP_ID_ALT = 0x11, 0x12            # `3D66`: the ids `2ED4` is given
FEET = 0x28                                  # `3977`: the reach asked of `2029`
SPEED_LIMIT = 8                              # `3BCF`: the along-the-direction position below -8 sends the choice to `24EB`
NEAR_Y = -20                                 # `3D66`: the along-the-direction position below which the long ball is tried
KICK_DRAW = 4
WORD_D34 = 0xD34
SHIFT_KEEPER = (9, 0xFFFB)                   # `3D66`: the draw `random(9)` and its offset -5
KEEPER_FACTOR = -0x1A
GLOBALS = {'kick': 0xCF54, 'flag53': 0xCF53, 'spot': 0xCF46, 'spot_y': 0xCF47}


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


def rule(name, args, rec, frame, ds, rows, rows15, teams, script):
    rec, frame, ds = bytearray(rec), bytearray(frame), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def adopt(made, new_rec, new_ds):
        nonlocal rec, ds
        for call in made:
            calls.append(call)
            if queue.get(call[0]):
                queue[call[0]].pop(0)
        rec, ds = bytearray(new_rec), new_ds

    def m267(routine, routine_args=()):
        value, made, new_rec, _, new_ds = T267.rule(routine, list(routine_args), rec, bytes(16), ds, rows, queue)
        adopt(made, new_rec, new_ds)
        return value

    def m269(routine):
        value, made, new_rec, _, new_ds = T269.rule(routine, [], rec, bytes(18), ds, rows, rows15, teams, queue)
        adopt(made, new_rec, new_ds)
        return value

    def m270(routine):
        value, made, new_rec, _, new_ds = T270.rule(routine, rec, bytes(18), ds, queue)
        adopt(made, new_rec, new_ds)
        return value

    def m271(routine):
        value, made, new_rec, _, new_ds = T271.rule(routine, [], rec, ds, rows, queue)
        adopt(made, new_rec, new_ds)
        return value

    def m274(routine, routine_args=()):
        value, made, new_rec, _, new_ds = T274.rule(routine, list(routine_args), rec, ds, rows, queue)
        adopt(made, new_rec, new_ds)
        return value

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def facing(r):
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def same_side():                          # `1E4E(rec)`
        return below(rec) == (1 if ds[ACTOR] < SIDE_SPLIT else 0)

    def role_of():
        return rows[8 * w16(rec, 0xE) + 6]

    def reach(w):                             # `1FD3(rec, w)`
        return s8(w16(ds, GLOBALS['spot']) >> 8) * facing(rec) > w + facing(rec) * s8(rec[1])

    def behind_reach(w):                      # `2029(rec, w)`
        return w + s8(w16(ds, GLOBALS['spot']) >> 8) * facing(rec) < facing(rec) * s8(rec[1])

    def forward():                            # the direction times the byte +1 (`mul` of the two, a signed word)
        return s8(rec[1]) * facing(rec)

    def cycle():                              # `19A0()`: the next byte of the table at DS:CF71, the word cycling 1 ... 255
        index = w16(ds, CYCLE)
        taken = ds[(CYCLE_TABLE + index) & 0xFFFF]
        put16(ds, CYCLE, 1 if index == CYCLE_WRAP else index + 1)
        return taken

    def near_ball():                          # `215D(rec)` (F260)
        if forward() < 0:
            return False
        if abs(s8(rec[1])) < rows[8 * w16(rec, 0xE) + 6] + ROW_SPAN:
            return False
        return abs(s8(rec[0])) <= LIMIT[1 if abs(s8(rec[1])) > FAR_LIMIT else 0]

    def in_box_ahead():                       # `2129(rec, word +0)` (F260)
        point = w16(rec, 0)
        return s8(point >> 8) * facing(rec) >= BOX[0] and abs(s8(point)) <= BOX[1]

    def far_part():                           # `3D66`, 3F8A ...: the long ball, the chooser, the pass
        if forward() < NEAR_Y:
            if ask('0D1C', KICK_DRAW) & 0xFF:
                m274('2EFE', [9])
            else:
                choose()
        elif forward() > cycle() + 0x14 and abs(s8(rec[0])) > 3:
            m271('2E53')
        elif ask('1A4C', 'rec', 2) & 0xFF and ask('0D3F') & 0xFF:
            choose()
        elif ask('0D1C', int(s8(rows15[15 * w16(rec, 0xE) + 8]) / 2) & 0xFFFF) & 0xFF:
            choose()

    def keeper():                             # `0000(scene index)`
        return rec[7] in KEEPERS

    def step():                               # `3846(rec)` (F264)
        m269('3846')

    def limit_tests():                        # `35F8`
        if same_side() and (role_of() > 4 or reach(0)):
            rec[0xD] = (rec[0xD] + m269('340D')) & 0xFF
        else:
            rec[0xD] = (rec[0xD] - m269('350C')) & 0xFF
            if (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2:                   # `1E9F(rec)`
                rec[0xC] = (-s8(rec[0xA])) & 0xFF

    def choose():                             # `3BCF(frame)`
        role = role_of()
        if forward() < -SPEED_LIMIT or cycle() == 1:
            m270('24EB')
        elif role in (3, 4):
            if ask('1A4C', 'rec', 1) & 0xFF:
                ask('293A', 'rec', rec[7])
            else:
                m270('24EB')
        elif role in (7, 8):
            if ask('1A4C', 'rec', 1) & 0xFF and not ask('0D1C', 3) & 0xFF:
                ask('293A', 'rec', rec[7])
            else:
                m270('24EB')
        elif role in (0xA, 0xB):
            ask('293A', 'rec', rec[7])
        elif role in (0xD, 0xC):
            if ask('0D1C', CHOICE[1 if role == 0xC else 0]) & 0xFF:
                m270('24EB')
            else:
                ask('293A', 'rec', rec[7])
        else:
            m270('24EB')

    value = None
    if name == '35F8':
        limit_tests()
    elif name == '3BCF':
        choose()
    elif name == '3977':
        if keeper():
            lo, hi = rec[0xA], rec[0xB]
            put16(rec, 8, (((s8(hi) * facing(rec)) & 0xFF) << 8) | ((s8(lo) * facing(rec)) & 0xFF))
        else:
            wide = rec[0x13] == STATE_WIDE or (rec[0x13] == STATE_FAR and s8(ds[GLOBALS['spot_y']]) * facing(rec) > REACH_LIMIT)
            if wide:
                if same_side():
                    if role_of() == 1 or 3 <= role_of() <= 5:
                        rec[0xD] = (abs(s8(rec[0xB])) + cycle()) & 0xFF
                    else:
                        rec[0xD] = (TARGET['center'] - s8(rec[0xB]) - cycle()) & 0xFF
                else:
                    rec[0xD] = (-TARGET['center'] - s8(rec[0xB]) + cycle()) & 0xFF
            elif same_side():
                category = m269('325F')
                x = s8(ask('1A4C', 'rec', 7) & 0xFF)
                rec[0xD] = max(LOW_FLOOR, THRESHOLD_STOP[4 * x + category]) & 0xFF
                if behind_reach(FEET):
                    rec[0xD] = (-facing(rec)) & 0xFF
            else:
                category = m269('325F')
                y = s8(ask('1A4C', 'rec', 6) & 0xFF)
                x = s8(ask('1A4C', 'rec', 5) & 0xFF)
                top = min(CLAMP_TOP, 2 * abs(s8(ds[GLOBALS['spot_y']])))
                rec[0xD] = min(max(s8(THRESHOLD_GO[8 * x + 4 * y + category]), 0), top) & 0xFF
            step()
    elif name == '3D66':
        if not (ds[ACTOR] == rec[7] and ds[GLOBALS['flag53']] == 0):                 # `1F0C`
            return 0, calls, bytes(rec), bytes(frame), ds
        value = 1
        limit_tests()
        if keeper():
            if abs(s8(rec[1])) == KEEPER_ROW:
                m271('2C84')
            elif abs(s8(rec[9])) != KEEPER_ROW:
                rec[9] = (facing(rec) * KEEPER_FACTOR) & 0xFF
                rec[8] = (ask('0D01', SHIFT_KEEPER[0]) + SHIFT_KEEPER[1]) & 0xFF
        else:
            m267('32DA')
            if m267('3098'):
                where = w16(ds, WORD_D34)                       # `1F5E(rec, DS:0D34)`
                put16(rec, 8, (((s8(where >> 8) * facing(rec)) & 0xFF) << 8) | ((s8(where) * facing(rec)) & 0xFF))
                if m267('3D37', [0]) or (abs(s8(rec[0])) < 2 and forward() > cycle() + 0x14):
                    if ds[GLOBALS['kick']]:
                        m274('2EEA')
                    else:
                        m274('2ED4', [STEP_ID])
                ds[GLOBALS['kick']] = 0
            elif near_ball():                                   # `215D(rec)` (F260)
                if ds[GLOBALS['kick']] or m267('3D37', [0]) or ask('0D1C', ROLE_DRAW[role_of()]) & 0xFF:
                    if ds[GLOBALS['kick']]:
                        if in_box_ahead():                              # `2129(rec, word +0)`
                            m274('2EEA')
                        elif ask('0D1C', ROLE_DRAW[role_of()]) & 0xFF:
                            m274('2ED4', [STEP_ID_ALT])
                    else:
                        m274('2ED4', [STEP_ID])
                    ds[GLOBALS['kick']] = 0
                else:
                    far_part()
            else:
                far_part()
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), bytes(frame), ds
