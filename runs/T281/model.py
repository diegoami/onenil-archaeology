"""T281: the rule of six routines of the match engine's penalty shoot-out and its screens (`0AB9:7E73`, `7EBE`, `88DA`, `8256`, `8354`, `95D1`) (a model, checked against the routines' machine code).

`rule(name, regions, frame, rows15, rets, effects)` returns a dict: `frame` (the 0x90 bytes of the parent's frame the nested routines `8256` and `8354` read and write), `rows15` (the 15-byte rows
`DS:D7BE` points at, as far as `95D1` was given them), `regions` (the data segment's windows after the call), `calls`: the calls to the routines that are not part of the batch, `(stub name,
arguments...)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out); `effects` the bytes of the data segment a stub writes at each call (taken
in turn): the keys of `95D1`, the flags the waiting loops of `8354` end on.
"""
from itertools import combinations

DS = 0x2864
SS = 0x9000                            # the harness's stack segment and the parent's frame pointer (the nested routines pass their addresses on)
FRAME = 0xB000
FRAME_LOW = 0x80                       # the frame bytes the harness gives: FRAME - 0x80 ...
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
SLOTS = 0xD56                          # 0D56[side]: a side's first slot (bytes)


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, frame, rows15, rets, effects):
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.fr = bytearray(frame)
        self.rows15 = bytearray(rows15)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(w) for w in v] for k, v in effects.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) + 256 * self.b(a + 1)

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def fb(self, d):
        """The byte at the displacement `d` (negative) from the parent's frame pointer."""
        return self.fr[FRAME_LOW + d]

    def stub(self, name, *args):
        self.calls.append((name,) + tuple(a & 0xFFFF for a in args))
        for off, value in (self.effects[name].pop(0) if self.effects.get(name) else ()):
            self.setb(off, value)
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def wait_until(self, name, done):
        """`name()` called again and again until `done()`; a script that never ends the wait fails."""
        while True:
            self.stub(name)
            if done():
                return
            if not self.effects.get(name):
                raise RuntimeError('the wait never ended')

    # ---------------------------------------------------------------- the routines

    def start(self, other):
        self.setb(0xD0BA, 1)
        if self.b(0xD1CB) != 0:
            self.stub('D5D6', 1)
        self.setb(0xD09F, self.b(SLOTS + other) + 10)
        self.stub('7C3F')

    def r7E73(self):
        self.setb(0xD0AE, 0x1F)
        self.setb(0xD0AF, 0)
        self.setb(0xD0B2, 0x59)
        self.setb(0xD0B3, 0)
        self.setb(0xD0B9, 0)
        self.setb(0xD0AC, 0xF)
        self.setb(0xD0B0, 0)
        self.setb(0xD0B1, 0)
        self.stub('1E14', 0x3E)
        self.start(s8(self.b(0xD0AD)))

    def r7EBE(self):
        self.start(1 if self.b(0xD0AD) == 0 else 0)

    def r88DA(self):
        first, second = self.w(0xD6E4), self.w(0xD6E6)
        self.setb(0xD0C9, self.b(0xDA93 + 3 * second))
        self.setb(0xD0CB, self.b(0xDA95 + 3 * second))
        self.setb(0xD0C8, self.b(0xDA93 + 3 * first))
        self.setb(0xD0CA, self.b(0xDA95 + 3 * first))
        if self.b(0xD0C9) == self.b(0xD0C8):
            self.setb(0xD0C8, self.b(0xDA94 + 3 * first))
        elif self.b(0xD0C9) == self.b(0xD0CA):
            self.setb(0xD0CA, self.b(0xDA94 + 3 * first))
        if self.b(0xD0C8) == self.b(0xD0CB):
            self.setb(0xD0CB, self.b(0xDA94 + 3 * second))

    def side(self):
        """The signed byte at `[parent - 0x1F]`: the routines read it again at every use (the parent's table can overlap it)."""
        return s8(self.fb(-0x1F))

    def r8256(self):
        for k in range(1, 12):
            self.fr[FRAME_LOW + 12 * self.side() + k - 0x1A] = (self.b(SLOTS + self.side()) + k) & 0xFF
        for i, j in combinations(range(1, 12), 2):
            first = self.stub('1AE2', 0x15, DS, RECORDS + RECORD_SIZE * self.fb(12 * self.side() + i - 0x1A))
            second = self.stub('1AE2', 0x15, DS, RECORDS + RECORD_SIZE * self.fb(12 * self.side() + j - 0x1A))
            if second & 0xFFFF > first & 0xFFFF:
                a, b = FRAME_LOW + 12 * self.side() + j - 0x1A, FRAME_LOW + 12 * self.side() + i - 0x1A
                self.fr[a], self.fr[b] = self.fr[b], self.fr[a]

    def r8354(self):
        side = s8(self.fb(-0x1F))
        self.stub('00D6', self.fr[FRAME_LOW - 2] + 256 * self.fr[FRAME_LOW - 1], self.b(0xD0C8 + side))
        self.setb(0xD0AC, -self.fb(-0x1F))
        pos = self.fb(side - 0x1E)
        self.stub('57E3', self.fb(12 * side + pos - 0x1A), 0xA)
        while True:
            self.stub('048C', SS, FRAME + side - 0x1E, 1, 0xB, 1)
            pos = self.fb(side - 0x1E)
            if self.stub('1CA1', DS, RECORDS + RECORD_SIZE * self.fb(12 * side + pos - 0x1A)) & 0xFF == 0:
                break
        self.setb(0xD0B7, True)
        self.setb(0xD0B8, 0)
        self.wait_until('7A02', lambda: self.b(0xD0B7) == 0)
        self.stub('1C7E', 0)
        self.wait_until('7A02', lambda: self.w(0xCF51) == 0)

    def r95D1(self):
        club = self.w(0xD684)
        self.stub('052F', DS, 0x145E, DS, 0xDD5C)
        while True:
            self.stub('95B3', club)
            self.stub('052F', DS, 0x2EF0, DS, 0xDD5C)
            slot = self.b(0xBE9 + self.b(0xBE8))
            self.stub('034B', self.w(0xDD5E), (self.w(0xDD5C) + 2 * slot + 0x27E), 0x70, 1)
            self.stub('0F8B', DS, 0xBE8, 4)
            if self.b(0xDE88) == 0xD:
                self.setb(0x9A2A, 1 if self.b(0x9A2A) == 0 else 0)
            if self.b(0xDE88) == 2:
                break
            if not self.effects.get('0F8B'):
                raise RuntimeError('the key loop never ended')
        self.rows15[(15 * club & 0xFFFF) + 0xC] = self.b(0xBE8)


def rule(name, regions, frame, rows15, rets, effects):
    m = Machine(regions, frame, rows15, rets, effects)
    getattr(m, 'r' + name)()
    return {'frame': bytes(m.fr), 'rows15': bytes(m.rows15), 'regions': {lo: bytes(m.mem[lo + i] for i in range(size)) for lo, size in m.sizes.items()}, 'calls': m.calls}
