"""T330: the rule of the goal routine `0AB9:5083` (a model, checked against the routine's machine code).

`rule(args, regions, rows8, rows15, clubs, rets)` returns a dict: `value` (None), `rows15` (the 15-byte rows `DS:D7BE` points at), `regions` (the data segment's windows after the call), `calls`:
the calls to the routines that are not part of the batch, `(stub name, arguments...)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out).
`args` are the words pushed: the side, the actor's index, the byte `[bp + 4]` (the word pushed last).
"""
DS = 0x2864
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
CLUBS = 0xD6E4                         # the club of side s: the word at D6E4 + 2 s
ARGS = {        # the routines outside the batch: the kind of each argument in the order pushed (w a word, b a byte pushed from AL whose high byte is stale)
    '1DB7': 'w', '67D0': 'wwww', '0D3F': '', '1E9F': 'ww', '2CB4': 'b',
}


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, rows8, rows15, clubs, rets):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows8, self.clubs = bytes(rows8), bytes(clubs)
        self.rows15 = bytearray(rows15)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) + 256 * self.b(a + 1)

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def stub(self, name, *args):
        kinds = ARGS[name]
        self.calls.append((name,) + tuple(args[i] & 0xFF if kind == 'b' else args[i] & 0xFFFF for i, kind in enumerate(kinds)))
        script = self.rets.get(name)
        return script.pop(0) & 0xFFFF if script else None          # the routines whose answer is used (the coin, the spot) are scripted

    def count_goal(self, who):
        """The counters of the player whose row is `who`: the word +2 and the byte +5 of the 15-byte row rise by 1."""
        self.rows15[15 * who + 5] = (self.rows15[15 * who + 5] + 1) & 0xFF
        self.rows15[15 * who + 2:15 * who + 4] = ((self.rows15[15 * who + 2] + 256 * self.rows15[15 * who + 3] + 1) & 0xFFFF).to_bytes(2, 'little')

    def r5083(self, args):
        side, actor, extra = args[0], args[1], args[2]
        rec = (RECORDS + 0x19 * actor) & 0xFFFF
        who = self.w(rec + 0xE)
        if self.b(0xD1CA) != 0:
            self.stub('1DB7', 0x27)
        else:
            self.stub('1DB7', 0x26)
            if self.b(0xD6DD) != 0 and self.rows8[(who << 3) + 7] != 0:
                self.count_goal(who)
        if self.b(0xD1CA) != 0:
            self.stub('67D0', -1, 1, DS, rec)
        else:
            self.stub('67D0', s8(self.b(0x0D1A + self.rows8[(who << 3) + 6])), 1, DS, rec)
        other = 1 if side & 0xFF == 0 else 0
        at = 62 * self.w(CLUBS + 2 * other) - 62 & 0xFFFF
        scorer = self.clubs[at] + 256 * self.clubs[at + 1]
        if self.b(0xD6DD) != 0 and self.rows8[(scorer << 3) + 7] == 0:
            self.count_goal(scorer)
        draw = self.stub('0D3F')
        self.stub('67D0', -1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + other) + 1)) & 0xFFFF)
        kept = side
        if self.b(0xD1CA) != 0:
            side = 1 if side & 0xFF == 0 else 0
        place = s8(side)
        if self.b(0xD128 + place) < 0xB:
            self.setb(0xD128 + place, self.b(0xD128 + place) + 1)
        entry = (0xD0E3 + 0x21 * place + 3 * self.b(0xD128 + place)) & 0xFFFF
        spot = self.stub('1E9F', DS, rec) & 0xFF
        at = 62 * self.w(CLUBS + 2 * s8(kept)) + 2 * spot - 0x40 & 0xFFFF
        self.setw(entry, self.clubs[at] + 256 * self.clubs[at + 1])
        self.setb(entry + 2, extra)
        if self.b(0xD0B7) != 0 or self.b(0xD1CA) != 0:
            self.setb(entry + 2, self.b(entry + 2) + 0x80)
        if self.b(0xD1CA) == 0:
            self.stub('2CB4', side)


def rule(args, regions, rows8, rows15, clubs, rets):
    m = Machine(regions, rows8, rows15, clubs, rets)
    m.r5083(args)
    return {'value': None, 'rows15': bytes(m.rows15), 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
