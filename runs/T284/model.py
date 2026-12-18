"""T284: the rule of eight routines of the match engine that findings mention without reading (`0AB9:69B8`, `6DC0`, `7B7B`, `7D53`, `7DD3`, `A3D6`, `A464`, `A837`) (a model, checked against the routines'
machine code).

`rule(name, args, regions, rows8, rows15, clubs, bank, rets)` returns a dict: `value` (the low byte `7B7B` leaves in AL, None for the others), `rows15` (the 15-byte rows `DS:D7BE` points at), `clubs`
(the 62-byte club rows `DS:D7C2` points at), `regions` (the data segment's windows after the call), `calls`: the calls to the routines that are not part of the batch, `(stub name, arguments...)` in
the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out); `rows8` is what `DS:D7BA` points at, `bank` what `DS:D7D2` points at.
"""
DS = 0x2864
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
TABLE = (255, 1)                       # DS:A338, A339: the step of a side (T265)
CLUBS = 0xD6E4                         # the club of side s: the word at D6E4 + 2 s
ACTOR, TARGET, MATE = 0xD09F, 0xD0A0, 0xD0A1      # bytes
ARGS = {        # the routines outside the batch: the kind of each argument in the order pushed (w a word, b a byte pushed from AL whose high byte is stale, x not read)
    '1C7E': 'w', '7A02': '', '1C1E': 'w', '022E': '', '7C3F': '', 'D5D6': 'w', '045C': 'ww', '0A12': 'wwwww', '00D6': 'ww', '1E14': 'w', '01E0': 'w', 'F00D6': 'w', '6D83': '',
    '1DE2': 'w', '1ECC': 'ww', '1A18': 'b', '6935': 'w', '21D7': '', '5B21': '', 'A5BE': 'x', 'A613': 'wx', 'A741': 'x', 'A7BB': 'x', '164F': '', '19A0': '', '0259': 'ww',
    '6589': 'ww', '63E3': 'ww', '6849': 'ww', '0D1C': 'w', '4E0C': 'w', '0C23': 'wb', '076D': 'w',
}
VALUES = ('7B7B',)                     # the routines that leave a byte in AL


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, rows8, rows15, clubs, bank, rets):
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.rows8, self.bank = bytes(rows8), bytes(bank)
        self.rows15 = bytearray(rows15)
        self.clubs = bytearray(clubs)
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
        self.calls.append((name,) + tuple(0 if kind == 'x' else args[i] & 0xFF if kind == 'b' else args[i] & 0xFFFF for i, kind in enumerate(kinds)))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def record(self, i):
        return (RECORDS + RECORD_SIZE * i) & 0xFFFF

    def row15(self, i):
        """The offset in the 15-byte rows of the row the record `i` names (its word +0E)."""
        return 15 * self.w(self.record(i) + 0xE) & 0xFFFF

    # ---------------------------------------------------------------- the routines

    def r7D53(self, args):
        self.setb(0xD0B8, 0)
        if self.b(0xD074) == 0:
            self.stub('1C7E', 3)
        self.setb(0xCF53, 0)
        if self.b(0xD074) == 0:
            while True:
                self.stub('7A02')
                if self.stub('1C1E', 4) & 0xFF != 0:
                    break
                if not self.rets.get('1C1E'):
                    raise RuntimeError('the wait never ended')
        self.stub('022E')

    def r7DD3(self, args):
        for i in range(1, 23):
            at = self.row15(i) + 8
            if 1 <= self.rows15[at] <= 0x1E:
                self.rows15[at] += 2
        self.setb(0xD0BA, 1)
        first, second = (self.w(0xDD5A), self.w(0xDD58)), (self.w(0xDD62), self.w(0xDD60))
        self.stub('0A12', *first, *second, 0xFA0)
        self.stub('045C', 1, 0)
        self.stub('0A12', *second, *first, 0xFA0)
        if self.b(0xD1CB) != 0:
            self.stub('D5D6', 0)
        self.setb(ACTOR, self.b(0xD56 + (1 if self.b(0xD0AD) == 0 else 0)) + 0xA)
        self.setw(0xD0BE, 0x50)
        self.stub('7C3F')

    def r7B7B(self, args):
        if self.b(0xD0B8) == 0:
            return 0
        if self.w(0xD0B0) > 0:
            self.setw(0xD0B0, self.w(0xD0B0) - 1)
            return 0
        self.setb(0xD0B9, 1 if (self.w(0xD0AE) + self.w(0xD0B4)) & 0xFFFF == 0 else 0)
        if self.b(0xD0B9) == 0:
            if self.w(0xD0AE) > 0:
                self.setw(0xD0AE, self.w(0xD0AE) - 1)
            else:
                self.setw(0xD0B4, self.w(0xD0B4) - 1)
            if self.w(0xD0B2) < 0x80:
                self.setw(0xD0B2, self.w(0xD0B2) + 1)
        self.stub('00D6', self.w(0xD0AE), 3)
        self.setw(0xD0B0, self.b(0xD28))
        if self.w(0xD0AE) != s8(self.b(0xD0AC)) & 0xFFFFFFFF and self.b(0xD0B9) == 0:
            return 0
        self.stub('1E14', 0x3F if self.b(0xD0B9) != 0 else 0x40)
        self.setw(0xCF51, 0)
        self.stub('01E0', 3)
        self.stub('F00D6', self.bank[2])
        self.stub('01E0', 6)
        return 1

    def r6DC0(self, args):
        if self.stub('6D83') & 0xFF != 0:
            return
        self.setb(TARGET, self.b(MATE))
        self.stub('1DE2', 0x36)
        self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.record(self.b(TARGET)))) < 0 else 0)
        self.stub('6935', 0)
        self.setw(0xCF46, self.w(0xD0AA))
        self.setb(ACTOR, TABLE[1 if self.b(TARGET) < 0xC else 0] * 0xB + self.b(TARGET))
        self.stub('21D7')
        self.stub('5B21')

    def r69B8(self, args):
        rec = self.record(self.b(TARGET))
        count = self.stub('19A0') & 0xFFFF
        if count < 4 or count >= 0x8000:
            if self.stub('0259', 5, self.rows15[self.row15(self.b(TARGET)) + 0xB]) & 0xFF != 0:
                self.stub('6589', DS, rec)
            else:
                self.stub('63E3', DS, rec)
        elif self.stub('0D1C', 0x20) & 0xFF != 0:
            self.stub('6589', DS, rec)
        if self.stub('19A0') == 1:
            first = self.stub('4E0C', self.w(self.record(self.b(TARGET)) + 0xE))
            second = self.stub('4E0C', self.w(self.record(self.b(ACTOR)) + 0xE))
            self.stub('6849', DS, self.record(self.b(TARGET) if second & 0xFF > first & 0xFF else self.b(ACTOR)))

    def bits(self, args, flags, op):
        """`A3D6` (op False) sets, `A464` (op True) clears the bits `232A:00D5` / `00F8` name in the byte +0x39 of the club's row; `flags` is the byte table the routine keeps."""
        side = s8(args[0])
        club = self.w(CLUBS + 2 * side)
        at = (62 * club - 62 & 0xFFFF) + 0x39
        if self.b(flags + side) != 0:
            return
        for n in [self.stub('076D', 5) for _ in range(5)] + [6]:
            self.bit(at, n, op)
        self.stub('0C23', club, self.clubs[at])
        self.setb(flags + side, 1)

    def bit(self, at, n, op):
        """The library's bit routine: bit n - 1 of the byte (n from 1 to 8; any other n leaves the byte as it is)."""
        if 1 <= n <= 8:
            self.clubs[at] = self.clubs[at] & ~(1 << n - 1) & 0xFF if op else self.clubs[at] | 1 << n - 1

    def rA3D6(self, args):
        self.bits(args, 0xD0CC, False)

    def rA464(self, args):
        self.bits(args, 0xD0CE, True)

    def rA837(self, args):
        kind = self.rows8[(self.w(self.record(args[2]) + 0xE) << 3 & 0xFFFF) + 6]
        if kind == 0:
            self.stub('A5BE')
        elif kind in (1, 2):
            self.stub('A613', kind)
        elif kind in (3, 4):
            self.stub('A741')
        elif kind in (0xD, 0xC):
            self.stub('A7BB')
        self.stub('164F')


def rule(name, args, regions, rows8, rows15, clubs, bank, rets):
    m = Machine(regions, rows8, rows15, clubs, bank, rets)
    value = getattr(m, 'r' + name)(list(args))
    return {'value': value if name in VALUES else None, 'rows15': bytes(m.rows15), 'clubs': bytes(m.clubs), 'regions': {lo: bytes(m.mem[lo + i] for i in range(size)) for lo, size in m.sizes.items()}, 'calls': m.calls}
