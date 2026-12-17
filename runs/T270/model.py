"""T270: the rule of three routines of the match engine (`0AB9:2327`, `24EB`, `2505`) (a model, checked against the routines' machine code).

A routine is `rule(name, rec, frame, ds, script)`: `rec` the bytes of the record the far pointer names, `frame` the parent's frame window of the nested `2505` (18 bytes; the far pointer to the record is at `bp + 6`),
`ds` the 64 KiB data segment (changed on a copy), `script` {stub: [answers]} for what the routines call and the model does not compute: `24BC:0D3F()` (the draw `random(2) = 1`, F187), `1B55:4F89(row)`,
`0AB9:1A4C(rec, w)` and `0AB9:293A(rec, w)`. It returns (value, the calls made in order, rec, frame, ds); the value is the low byte of a predicate and the whole word for `2327` and `24EB`, None for `2505`.
"""
ACTORS, STRIDE = 0xCCEF, 25
ACTOR, TURN_BYTE, TURN_WORD = 0xD09F, 0xD0AC, 0xD0AE
SIDE_SPLIT = 12
DIRECTION = (255, 1)                         # DS:A338, A339
SLOT = (11, 0)                               # DS:0D56, 0D57: the slot base of a side
COST_START = (2, 24)                         # DS:0A14, 0A15: the cost `2327` starts from, by its flag
CYCLE, CYCLE_TABLE, CYCLE_WRAP = 0xD072, 0xCF71, 0xFF
KEEPERS = (1, 12)
FORWARD = {1: True, -1: False}                # the direction `1ECC` gives, as 'towards the positive y'
STATE_KEEPER = 0xD                           # byte +0x13 = 13
LINES = 0xCF2F                               # DS:CF2F + 7 side
LINE_STRIDE = 7
FIRST, LAST = 2, 0xB                         # the players' numbers `2327` goes through (2304 turns them into slots)
REACH_FAR = 10                               # `2327`: the reach asked of 1FD3
BLOCKED = (1, 4)                             # `2505`: DS:D0BB inside this range stops the search
GLOBALS = {'chosen': 0xD0A1, 'excluded': 0xD09E, 'mode': 0xD0BB, 'spot': 0xD0AA, 'cleared': 0xD0BD, 'first': 0xD0B8}


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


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


def rule(name, rec, frame, ds, script):
    rec, frame, ds = bytearray(rec), bytearray(frame), bytearray(ds)
    queue = {k: list(v) for k, v in script.items()}
    calls = []

    def ask(stub, *call_args):
        calls.append((stub, *call_args))
        answers = queue.get(stub, [])
        return answers.pop(0) if answers else 0

    def below(r):
        return 1 if r[7] < SIDE_SPLIT else 0

    def actor_side():
        return ds[ACTOR] < SIDE_SPLIT

    def facing(r):
        turned = 1 if w16(ds, TURN_WORD) > s8(ds[TURN_BYTE]) else 0
        return s8(DIRECTION[below(r) ^ turned])

    def slot_of(r, number):                   # `2304(r, number)`
        return SLOT[below(r)] + number

    def window(i):
        return Window(ds, ACTORS + STRIDE * i)

    def reach(r, w):                          # `1FD3(r, w)`
        return s8(w16(ds, 0xCF46) >> 8) * facing(r) > w + facing(r) * s8(r[1])

    def behind_reach(r, w):                   # `2029(r, w)`
        return w + s8(w16(ds, 0xCF46) >> 8) * facing(r) < facing(r) * s8(r[1])

    def rejected(i):                          # `1CA1`: the answer of `4F89` for the slot's row number
        return ask('4F89', w16(window(i), 0xE)) & 0xFF

    value = None
    if name in ('2327', '24EB'):
        far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0
        cycle = w16(ds, CYCLE)                                    # `19A0`: the next byte of the table at DS:CF71, the word cycling 1 ... 255
        taken = ds[(CYCLE_TABLE + cycle) & 0xFFFF]
        put16(ds, CYCLE, 1 if cycle == CYCLE_WRAP else cycle + 1)
        cost = COST_START[far] + taken
        best = rec[7]
        low, high = slot_of(rec, FIRST), slot_of(rec, LAST)
        for i in range(high, low - 1, -1):                        # from the last slot down to the first
            mate = window(i)
            if rec[7] == i or rejected(i) or reach(mate, REACH_FAR) or mate[0x13] == STATE_KEEPER:
                continue
            before = cost
            cost = abs(s8(mate[0]) - s8(rec[0])) + abs(s8(mate[1]) - s8(rec[1]))
            if (1 if cost > before else 0) == far and (rec[7] == best or ask('0D3F') & 0xFF):
                best = mate[7]
            else:
                cost = before
        if rec[7] == best:
            for i in range(low, high + 1):                        # then the last slot that is not rejected
                if rec[7] != i and not rejected(i):
                    best = window(i)[7]
        value = best
        if name == '24EB':
            value = ask('293A', 'rec', best)
    elif name == '2505':
        if not ds[GLOBALS['first']]:
            ds[GLOBALS['first']] = 1
        else:
            for i in range(slot_of(rec, 1), slot_of(rec, LAST) + 1):
                mate = window(i)
                if mate[7] == rec[7] or ds[GLOBALS['chosen']] or mate[7] == ds[GLOBALS['excluded']] or not behind_reach(mate, 0):
                    continue
                if BLOCKED[0] <= ds[GLOBALS['mode']] <= BLOCKED[1]:
                    continue
                if abs(s8(mate[1])) <= abs(s8(ds[LINES + LINE_STRIDE * (0 if actor_side() else 1)])):
                    continue
                if (s8(mate[1]) >= 1) != FORWARD[facing(mate)] or mate[0x11]:
                    continue
                ds[GLOBALS['chosen']] = i & 0xFF
                put16(ds, GLOBALS['spot'], w16(mate, 0))
                ds[GLOBALS['cleared']] = 0
                break
    else:
        raise ValueError(name)
    return value, calls, bytes(rec), bytes(frame), ds
