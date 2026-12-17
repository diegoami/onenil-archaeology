"""T269: the rule of five nested decision routines of the match engine (`0AB9:325F`, `340D`, `350C`, `3663`, `3846`) (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, frame, ds, rows, rows15, teams, script)`: `rec` the bytes of the record the far pointer names, `frame` the parent's frame window of the nested routines (18 bytes: 8 below the
parent's `bp`, 10 above; the far pointer to the record is at `bp + 6`), `ds` the 64 KiB data segment (changed on a copy), `rows` the 8-byte rows `DS:D7BA` points at (byte +6 the role), `rows15` the 15-byte rows
`DS:D7BE` points at, `teams` the team records `DS:D7C2` points at, `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D01` (the library's `random(n)`: the answer is the draw),
`24BC:0D1C(n)` and `24BC:0D3F()` (the draws `random(n) = 1`, F187), `1B55:4F89(player)`, `0AB9:1AE2(rec, w)` (the rating) and `0AB9:1A4C(rec, w)`. It returns (value, the calls made in order, rec, frame, ds);
the value is the low byte of a predicate (the high byte of AX is stale), the whole word for `325F`, None for the procedure `3846`.

`3098`, `32DA` and `3399` are T267's rules (`runs/T267/model.py`), called with the state at hand.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location('t269_t267_model', HERE.parent / 'T267/model.py')
T267 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = T267
_spec.loader.exec_module(T267)

ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
SLOT = (11, 0)                               # DS:0D56, 0D57
CATEGORY = (3, 2, 2, 1)                      # DS:0A56 ...: the category of a player by (role above 4, flag)
CATEGORY_NONE = 4                            # `325F`: the role 0
THRESHOLD_STOP = (0, 60, 45, 25, 0, 60, 50, 35, 0, 4, 3, 2, 1, 2, 2, 2)                     # DS:0A77 ...: `340D`'s limit of the byte +0xD by 4 x + category
THRESHOLD_GO = (14, 0, 0, 0, 0, 15, 10, 2, 0, 10, 5, 0, 0, 45, 25, 5, 0, 60, 45, 25, 0, 60, 50, 35, 0, 4, 3, 2, 1, 2, 2, 2)  # DS:0A67 ...: `350C`'s by 8 x + 4 y + category
KEEPERS = (1, 12)
BOX_REACH = 10                               # `3846`, `350C`: the reach asked of 1FD3 / 2029
NEAR = (33, 2)                               # `207F`
TEAM_STRIDE = 0x3E                           # DS:D6E4 + 2 side: the number of the team (a word) times 62 into the records DS:D7C2 points at, less 62
TEAM_WORDS = 0xD6E4
FRAME_LOW = 8                                # the frame window: `bp` is the byte 8 of it
FIRST, LAST = 2, 12                          # the slots `3663` goes through: 2 ... 11 of the side's players
BONUS_SHIFT = 4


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
    kept = bytes(frame)
    if name == '3846':                        # the routine's own frame: its locals start at the stack's fill
        frame[:] = bytes(len(frame))
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def sub(routine, routine_args):          # a routine of T267 with the state at hand: its stub calls are ours
        nonlocal rec, ds
        value, made, new_rec, _, new_ds = T267.rule(routine, routine_args, rec, bytes(16), ds, rows, queue)
        for call in made:
            calls.append(call)
            if queue.get(call[0]):
                queue[call[0]].pop(0)
        rec, ds = bytearray(new_rec), new_ds
        return value

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def actor_side():
        return 1 if ds[ACTOR] < SIDE_SPLIT else 0

    def facing(r):
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def window(i):                            # an actor's record in the data segment
        return T267.Window(ds, ACTORS + STRIDE * i)

    def role_of(r):
        return rows[8 * w16(r, 0xE) + 6]

    def reach(w):                             # `1FD3(rec, w)`
        return 1 if s8(w16(ds, 0xCF46) >> 8) * facing(rec) > w + facing(rec) * s8(rec[1]) else 0

    def behind_reach(w):                      # `2029(rec, w)`
        return 1 if w + s8(w16(ds, 0xCF46) >> 8) * facing(rec) < facing(rec) * s8(rec[1]) else 0

    def near(point):                          # `207F(rec, point)`
        return 1 if s8(point >> 8) * facing(rec) <= -NEAR[0] and abs(s8(point)) <= NEAR[1] else 0

    def category():                           # `325F(rec)`
        role = role_of(rec)
        if role == 0:
            return CATEGORY_NONE
        flag = 1 if role > 0xB else 1 if ask('1A4C', 'rec', 1) & 0xFF and below(rec) == actor_side() else 0
        return CATEGORY[2 * (1 if role > 4 else 0) + flag]

    def search():                             # `3663`: the frame is the parent's
        team = w16(ds, TEAM_WORDS + 2 * actor_side())
        base = TEAM_STRIDE * team - TEAM_STRIDE

        def player(i):
            return w16(teams, base + 2 * i - 2)

        result = 0
        frame[FRAME_LOW - 5] = 1 if w16(rec, 0x14) == 0 else 0
        if w16(rec, 0x14) == 0:
            for i in range(FIRST, LAST):
                if ask('4F89', player(i)) & 0xFF:
                    continue
                if sub('3399', [w16(ds, ACTORS + STRIDE * (SLOT[actor_side()] + i))]):
                    put16(rec, 0x14, player(i))
        if w16(rec, 0x14) == 0:
            return 0
        for i in range(FIRST, LAST):
            if player(i) != w16(rec, 0x14) or ask('4F89', player(i)) & 0xFF:
                continue
            slot = SLOT[actor_side()] + i
            put16(frame, FRAME_LOW - 4, slot)
            put16(frame, FRAME_LOW - 2, w16(ds, ACTORS + STRIDE * slot))
            mate = window(slot)
            if facing(mate) * s8(mate[1]) < 0:
                return 0
            n = 1
            first = ask('1AE2', 'rec', 8)
            if ask('1AE2', ('ds', ACTORS + STRIDE * slot), 0x10) > first:
                first = ask('1AE2', 'rec', 8)
                n += ((ask('1AE2', ('ds', ACTORS + STRIDE * slot), 0x10) - first) & 0xFFFF) >> BONUS_SHIFT
            draw = ask('0D01', n)
            frame[FRAME_LOW - 1] = (frame[FRAME_LOW - 1] - facing(rec) * draw) & 0xFF
            return 1
        put16(rec, 0x14, 0)
        return result

    value = None
    if name == '325F':
        value = category()
    elif name == '340D':
        first = category()
        x = s8(ask('1A4C', 'rec', 7) & 0xFF)
        value = 0
        if s8(rec[0xD]) < THRESHOLD_STOP[4 * x + first]:
            kind = category()
            if kind == 1:
                value = 1 if reach(0) or ask('1A4C', 'rec', 1) & 0xFF or ask('0D3F') & 0xFF else 0
            elif kind == 2:
                value = 1 if reach(0) or ask('1A4C', 'rec', 1) & 0xFF else 0
            elif kind == 3:
                value = 1 if reach(0x1E) or ask('1A4C', 'rec', 7) & 0xFF else 0
    elif name == '350C':
        first = category()
        y = s8(ask('1A4C', 'rec', 6) & 0xFF)
        x = s8(ask('1A4C', 'rec', 5) & 0xFF)
        value = 0
        if s8(rec[0xD]) > THRESHOLD_GO[8 * x + 4 * y + first]:
            kind = category()
            if kind == 1:
                value = behind_reach(0xF)
            elif kind == 2:
                value = behind_reach(0)
            elif kind == 3:
                value = 1 if not reach(BOX_REACH) or (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2 or role_of(rec) == 1 else 0
    elif name == '3663':
        value = search()
    elif name == '3846':
        edge = s8(rows15[15 * w16(rec, 0xE) + 8])
        if below(rec) == actor_side():                                    # `1E4E`
            drawn = ask('0D1C', (0x21 - edge) & 0xFFFF) & 0xFF            # `1E71`
            if drawn or role_of(rec) == 1 and not reach(BOX_REACH):
                sub('32DA', [])
        else:
            sub('32DA', [])
            if rec[7] in KEEPERS:
                if ds[0xD0B8]:
                    spot = w16(ds, 0xCF46)
                    if near(spot) or ask('1A4C', 'rec', 1) & 0xFF and sub('3098', []):
                        put16(rec, 8, spot)
            elif search():
                if ds[0xD0B8] or ds[ACTOR] != w16(frame, FRAME_LOW - 4):
                    if edge & 0xFFFF ^ 0x8000 > ask('0D01', 6) ^ 0x8000:
                        if ask('1A4C', 'rec', 5) & 0xFF or facing(rec) * s8(frame[FRAME_LOW - 1]) < 0:
                            put16(rec, 8, w16(frame, FRAME_LOW - 2))
            if frame[FRAME_LOW - 5]:
                put16(rec, 0x14, 0)
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), kept if name == '3846' else bytes(frame), ds
