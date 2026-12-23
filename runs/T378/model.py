"""T378: the rule of the routine `0AB9:AEB8(side, cell, x)` (a model, checked against the routine's machine code).

`rule(args, regions, clubs, rows8, rows15, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call), `rows15` (the 15-byte rows `DS:D7BE` points at, after the call) and
`calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order made. `args` are the words pushed in order (`[side, cell, x]`: the first
is at `[bp + 8]`, read as a byte), `clubs` / `rows8` the tables `DS:D7C2` / `D7BA` point at, `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out).
"""
DS = 0x2864
ROWS15_SEG = 0x3E00         # the harness's segment of the 15-byte rows
POPS = {        # the routines outside the batch: the kind of each word they pop in the order pushed (w a word, b a byte pushed from AL: its low byte)
    '00D5': 'www', '0E7A': 'w', '022E': '', 'ADD0': 'ww', '0F94': 'bwww', '8663': 'www', '67D0': 'wwww', '53FB': 'w', '186C': 'w', '4F89': 'w', '164F': '',
}


class Machine:
    def __init__(self, args, regions, clubs, rows8, rows15, rets):
        self.side, self.cell, self.x = args[0] & 0xFF, args[1], args[2]
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.clubs, self.rows8 = bytes(clubs), bytes(rows8)
        self.rows15 = bytearray(rows15)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []
        self.seen = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.seen.append((self.w(0xCF5E), self.w(0xCF68)))      # the two words the callee would see
        self.calls.append((name,) + tuple(x & 0xFF if k == 'b' else x & 0xFFFF for x, k in zip(words, POPS[name])))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def club_word(self, club, offset):
        """The word at `offset` of the club's row (the table `DS:D7C2` points at: 62 bytes a row, the words from byte -0x3E ...)."""
        at = 62 * club + offset & 0xFFFF
        return self.clubs[at] | self.clubs[at + 1] << 8

    # ---------------------------------------------------------------- the routine

    def rAEB8(self):
        where = 0xCCEF + 0x19 * self.cell                       # the cell's record
        who = self.w(where + 0xE)
        self.stub('00D5', 3, ROWS15_SEG, 15 * who + 0xB)
        mine = self.w(0xD6E4 + 2 * self.side)
        index = self.cell - self.b(0xD56 + self.side)
        flag = self.stub('0E7A', mine) & 0xFF
        if flag == 0:
            self.stub('022E')
            if self.stub('0E7A', self.w(0xD6E4 + 2 * (self.side == 0))) & 0xFF != 0 and self.b(0xD074) == 0:
                self.stub('ADD0', self.club_word(mine, 2 * index - 0x40), self.w(where + 0xE))
            self.stub('0F94', self.side, index, self.x, 0)
        if self.w(where + 2) == self.w(0xD2E):
            kept = self.w(0xD32)
        else:
            kept = self.w(where + 2)
        self.stub('8663', self.cell, DS, where)
        self.stub('67D0', 1, 1, DS, where)
        if flag == 0:
            self.rows15[15 * self.w(where + 0xE) + 0xA] = 0
            self.stub('53FB', self.w(where + 0xE))
            self.setw(0xD146 + 0x28 * self.side + 2 * index, 0x2747)
        self.stub('186C', self.w(where + 0xE))
        if self.rows8[8 * self.w(where + 0xE) + 7] == 0 and self.b(0xD6DD) != 0 and self.b(0xD6DE + self.side) == 0:
            self.setb(0xD6DE + self.side, 1)
        else:
            self.setb(0xD6E0 + self.side, self.b(0xD6E0 + self.side) - 1)
        self.setw(where + 2, kept)
        marks = [False, False]
        for club in range(2):
            if self.stub('0E7A', self.w(0xD6E4 + 2 * club)) & 0xFF != 0 and self.stub('4F89', self.w(0xCF5E + 10 * club)) & 0xFF != 0:
                marks[club] = True
                self.setw(0xCF5E + 10 * club, self.club_word(self.w(0xD6E4 + 2 * club), -0x3E))
        self.stub('164F')
        for club in range(2):
            if marks[club]:
                self.setw(0xCF5E + 10 * club, 0)


def rule(args, regions, clubs, rows8, rows15, rets):
    m = Machine(args, regions, clubs, rows8, rows15, rets)
    m.rAEB8()
    return {'value': None, 'calls': m.calls, 'seen': m.seen, 'rows15': bytes(m.rows15), 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
