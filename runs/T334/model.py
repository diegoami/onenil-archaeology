"""T334: the rule of the goal scheduler `0AB9:DD02` (a model, checked against the routine's machine code).

`rule(args, regions, rows15, clubs, bank, rets, effects)` returns a dict: `value` (None), `rows15` (the 15-byte rows `DS:D7BE` points at), `regions` (the data segment's windows after the call), `calls`:
the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn). The routine's own frame holds the goal counters (`[bp-2]`, `[bp-1]`), the flag (`[bp-0x26]`) and the 22 bytes of the minutes (`[bp + 11 side + j - 0x26]`), zero when it is entered.
"""
DS = 0x2864
SS = 0x9000
BP = 0xFFEC                            # the frame the harness gives the routine: the stack's top 0xFFF0, minus the return and the saved BP
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
CLUBS = 0xD6E4                         # the club of side s: the word at D6E4 + 2 s
CLUBS_SEG, PASS_SEG = 0x3E00, 0x3F80   # the harness's segments of the club rows and of the table `DS:D7CE` points at
POPS = {        # the routines outside the batch: the kind of each word they pop in the order pushed (w a word)
    '0A12': 'wwwww', '0222': 'wwww', '50EB': 'www', 'D983': 'w', '076D': 'w', '4F89': 'w', '5C6E': 'www', '5083': 'www', '01C5': 'www', '00D6': 'ww', '02DF': 'ww', '1CA1': 'ww', '093F': 'ww',
    'DBC6': 'w', '6B2F': '', '045C': 'ww', '52B6': '', '78B7': '',
}


def s8(v):
    return ((v + 128) & 0xFF) - 128


def swap(v):
    return (v & 0xFF) << 8 | v >> 8


class Machine:
    def __init__(self, regions, rows15, clubs, bank, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows15, self.clubs, self.bank = bytearray(rows15), bytes(clubs), bytes(bank)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
        self.calls = []
        self.frame = {}                 # the routine's own frame, {offset from BP: byte}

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

    def f(self, off):
        return self.frame.get(off, 0)

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        value = script.pop(0) & 0xFFFF if script else None          # the answers that are used (the draws, `4F89`, `5C6E`, `1CA1`) are scripted
        queue = self.effects.get(name)
        if queue:
            for kind, off, byte in queue.pop(0):
                if kind == 'bp':
                    self.frame[off] = byte & 0xFF
                else:
                    self.setb(off, byte)
        return value

    def far(self, a):
        """The far pointer variable at `a`: (segment, offset) as `les di, [a]` pushes them."""
        return self.w(a + 2), self.w(a)

    # ---------------------------------------------------------------- the routine

    def rDD02(self):
        self.stub('0A12', *self.far(0xDD58), *self.far(0xDD60), 0xFA0)
        self.setb(0xD0B8, 1)
        self.frame[-0x26] = 0
        self.setw(0xD0B0, 0)
        counters = swap(self.w(0xD0C4))                      # the two goal counters, the home side's in the low byte of the swapped word
        self.stub('0222', SS, BP - 0x1A, 0x16, 0)
        self.frame[-2], self.frame[-1] = counters & 0xFF, counters >> 8
        self.setw(0xD086, 0)
        self.stub('50EB', self.w(0xD6E6), 0, self.b(0x0D29))
        self.stub('50EB', self.w(0xD6E4), 1, 0)
        spread = 1 if self.b(0xD0AC) == 0xF else 0
        self.stub('D983', self.b(0x0CFE + spread))
        for side in (1, 2):
            if self.b(0xD085 + side) > self.f(-3 + side):
                self.setb(0xD085 + side, self.b(0xD085 + side) - self.f(-3 + side))
                for k in (1, 2):
                    for j in range(1, self.b(0xD085 + k) + 1):
                        self.frame[11 * k + j - 0x26] = self.stub('076D', self.b(0x0D00 + spread))
                for k in (1, 2):
                    other = 1 if k == 1 else 0
                    for j in range(1, self.b(0xD085 + k) + 1):
                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) != self.w(0xD0B2) or self.f(-3 + k) >= 0xF:
                            continue
                        club = self.w(CLUBS + 2 * other)
                        while True:
                            who = self.b(0x0CDF + self.stub('076D', 0x1E))
                            at = 62 * club + 2 * who - 0x40 & 0xFFFF
                            player = self.clubs[at] + 256 * self.clubs[at + 1]
                            if self.stub('4F89', player) & 0xFF == 0:
                                break
                        self.frame[-3 + k] = self.f(-3 + k) + 1 & 0xFF
                        sent = self.stub('5C6E', player, CLUBS_SEG, 62 * club - 62 & 0xFFFF)
                        total = self.b(0x0D56 + other) + sent
                        self.setb(0xD09F, total)
                        self.stub('5083', (total & 0xFF00) | other, self.b(0xD09F), self.f(11 * k + j - 0x26))
                        self.frame[-0x26] = 1
                        side = 2
            if side == 2:
                break
        self.setw(0xD086, self.f(-2) + 256 * self.f(-1))
        self.setw(0xD0C4, swap(self.w(0xD086)))
        self.stub('01C5', self.w(0xD086), PASS_SEG, self.bank[0] + 0x3A * self.w(0xD6E6) - 0x3B & 0xFFFF)
        self.stub('00D6', self.w(0xD0AE), 3)
        self.stub('02DF', DS, 0xDD58)
        for i in range(1, 0x17):
            rec = RECORDS + 0x19 * i
            if self.stub('1CA1', DS, rec) & 0xFF != 0:
                self.stub('093F', DS, rec)
            elif self.w(0xD0AE) % 5 == 0:
                row = 15 * self.w(rec + 0xE)
                if s8(self.rows15[row + 8]) > 1:
                    self.rows15[row + 8] = (self.rows15[row + 8] - 1) & 0xFF
        if self.b(0xD6DD) != 0 and self.f(-0x26) == 0:
            self.stub('DBC6', BP)
        if self.f(-0x26) == 0:
            self.stub('6B2F')
        else:
            self.stub('045C', 0, 1)
            self.stub('52B6')
        self.stub('78B7')


def rule(args, regions, rows15, clubs, bank, rets, effects):
    m = Machine(regions, rows15, clubs, bank, rets, effects)
    m.rDD02()
    return {'value': None, 'rows15': bytes(m.rows15), 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
