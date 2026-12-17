"""T267: the rule of ten decision and set-up helpers of the match engine (`0AB9:1A38`, `1BD6`, `1CEC`, `2DB4`, `3098`, `32DA`, `3399`, `3B21`, `3B5A`, `3D37`) (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, out, ds, rows, script)`: `rec` the bytes of the record the far pointer names, `out` the 16 bytes `2DB4` writes, `ds` the 64 KiB data segment (the model changes a copy), `rows` the rows
`DS:D7BA` points at (8 bytes: byte +6 is the role), `script` {stub: [answers]} for what the routines call and the model does not compute (`24BC:0D01` the library's `random(n)` [the answer is the draw], `24BC:0D1C`
the draw `random(n) = 1`, `1B55:4E0C(row)`, `1B55:4F89(row)`, `0AB9:1AE2(rec, w)` the rating, `0AB9:1A4C(rec, 4)`). It returns (value, the calls made in order, rec, out, ds): the value is the low byte of a predicate
(the high byte of AX is stale) and None for a procedure.
"""
ACTORS, STRIDE = 0xCCEF, 25                  # DS:CCEF + 25 i: the records of the 22 players (i = 1 ... 22; the actor `DS:D09F` is one of them)
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
CALLED, CYCLE, CYCLE_TABLE = 0xD1C9, 0xD072, 0xCF71
SIDE_SPLIT = 12                              # the scene indexes 0 ... 11 are the first side
DIRECTION = (255, 1)                         # DS:A338, A339 (-1, +1)
SLOT = (11, 0)                               # DS:0D56, 0D57
POSITION = (0, 5, 7, 5, 5, 14, 16, 15, 15, 17, 18, 18, 19, 14)         # DS:0A5A ...: the table `3399` indexes with a role byte (the roles 0 ... 13)
KEEPERS = (1, 12)                            # `0000(index)`: the scene indexes of the two goalkeepers
LINES = 0xCF2F                               # DS:CF2F + 7 side: the signed bytes `3098` compares the actor's byte +1 with
LINE_STRIDE = 7
BOX = (25, 5)                                # `2129` (T265): along at least, across at most
STATE_KEEPER = 0xD                           # byte +0x13 = 13
WAIT, WAIT_KEEPER = 4, 10                    # `3B21`: the byte +0x11 = the cycle byte + 4, + 10 for a keeper
HIGH_WORD = 0xD12A                           # DS:D12A + 2 side: the word `1BD6` draws below
CYCLE_WRAP = 0xFF


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


class Window:
    """The record at `base` of the data segment (the routines read it through a far pointer): a byte is read when asked for."""

    def __init__(self, ds, base):
        self.ds, self.base = ds, base

    def __getitem__(self, index):
        return self.ds[(self.base + index) & 0xFFFF]


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def put16(b, offset, v):
    b[offset & 0xFFFF] = v & 0xFF
    b[(offset + 1) & 0xFFFF] = (v >> 8) & 0xFF


def rule(name, args, rec, out, ds, rows, script):
    rec, out, ds = bytearray(rec), bytearray(out), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def draw(n):                              # `232A:076D(n)` is `24BC:0D01(n)`
        return ask('0D01', n & 0xFFFF)

    def below(r):                             # `1CBB`
        return 1 if r[7] < SIDE_SPLIT else 0

    def actor_side():                         # `1CD6`
        return 1 if ds[ACTOR] < SIDE_SPLIT else 0

    def facing(r):                            # `1ECC`: the direction (255 or 1) of the record's side, turned when the word `D0AE` is above the signed byte `D0AC`
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def other_keeper_base():                  # `1CEC`, `3D37`: the slot base of the side the actor is not on, plus 1: the first player of that side
        return SLOT[0 if actor_side() else 1] + 1

    def record(i):
        return ACTORS + STRIDE * i

    def fetch(i):                             # the actor record i (the routines read through a far pointer into the data segment)
        return Window(ds, record(i))

    value = None
    if name == '1A38':
        calls.append(('093F', ('ds', 0xCF56)))
        ds[0xD0BC] = 0
    elif name == '1BD6':
        side = below(rec)
        r = draw(w16(ds, HIGH_WORD + 2 * side))
        rating = ask('1AE2', 'rec', args[0])
        value = 1 if r >= 0x8000 or rating > r else 0
    elif name == '1CEC':
        k = abs(s8(ds[(record(other_keeper_base()) + 1) & 0xFFFF]))
        a = abs(s8(ds[(record(ds[ACTOR]) + 1) & 0xFFFF]))
        value = 1 if a >= k else 0
        ds[CALLED] = value
    elif name == '3D37':
        value = 1 if ds[(record(other_keeper_base()) + 0x13) & 0xFFFF] == STATE_KEEPER else 0
    elif name == '3098':
        r = fetch(ds[ACTOR])
        line = abs(s8(ds[(LINES + LINE_STRIDE * (0 if actor_side() else 1)) & 0xFFFF]))
        along = facing(r) * s8(r[1])             # `1F33`: behind when negative; a record behind is 0
        value = 1 if line < along < 0x23 else 0
    elif name == '32DA':
        role = rows[8 * w16(rec, 0xE) + 6]
        if role == 0:
            rec[0xC] = 0
        elif role == 0xD:
            rec[0xC] = (draw(5) - 3) & 0xFF if rec[0x13] == 9 else (draw(15) - 8) & 0xFF
        else:
            rec[0xC] = (draw(5) - 3) & 0xFF
        if s8(rec[0xD]) < 2:
            rec[0xC] = (rec[0xC] - int(s8(rec[0xA]) / 2)) & 0xFF
        rec[9] = (s8(rec[0xD]) + s8(rec[0xB])) & 0xFF
        rec[8] = (s8(rec[0xC]) + s8(rec[0xA])) & 0xFF
        d = facing(rec)
        rec[8], rec[9] = (s8(rec[8]) * d) & 0xFF, (s8(rec[9]) * d) & 0xFF
    elif name == '3399':
        across, along = s8(args[0]), s8(args[0] >> 8)
        ahead = (rec[0xB] + POSITION[rows[8 * w16(rec, 0xE) + 6]]) & 0xFF
        value = 1 if abs(across - s8(rec[0xA])) < 4 and abs(along - s8(ahead) * facing(rec)) < 9 else 0
    elif name == '3B21':
        rec[0x13] = STATE_KEEPER
        rec[8], rec[9] = rec[0], rec[1]
        cycle = w16(ds, CYCLE)
        taken = ds[(CYCLE_TABLE + cycle) & 0xFFFF]
        put16(ds, CYCLE, 1 if cycle == CYCLE_WRAP else cycle + 1)
        rec[0x11] = (taken + WAIT) & 0xFF
        if rec[7] in KEEPERS:
            rec[0x11] = (rec[0x11] + WAIT_KEEPER) & 0xFF
    elif name == '3B5A':
        quick = ask('0D1C', (0x12 - (ask('4E0C', w16(rec, 0xE)) & 0xFF)) & 0xFFFF) & 0xFF
        if quick or ask('1A4C', 'rec', 4) & 0xFF:
            first = draw(ask('4E0C', w16(ds, record(ds[ACTOR]) + 0xE)) & 0xFF)
            second = draw(ask('4E0C', w16(rec, 0xE)) & 0xFF)
            value = 1 if second ^ 0x8000 > first ^ 0x8000 else 0      # a signed compare of two words
        else:
            value = 0
    elif name == '2DB4':
        base = SLOT[actor_side()]
        for i in range(base + 2, base + 0xC):
            r = fetch(i)
            if r[7] == args[0] & 0xFFFF:
                continue
            if ask('4F89', w16(r, 0xE)) & 0xFF:
                continue
            point = w16(r, 0)
            along = s8(point >> 8) * facing(r)
            if not (along >= BOX[0] and abs(s8(point)) <= BOX[1]):
                continue
            out[0], out[1] = r[0], r[1]
            if rows[8 * w16(r, 0xE) + 6] in (2, 0xC):
                break
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), bytes(out), ds
