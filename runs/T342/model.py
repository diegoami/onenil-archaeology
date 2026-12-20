"""T342: the rule of the best-rated player picker `0AB9:B42E` (a model, checked against the routine's machine code).

`rule(regions, rows8, clubs, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call) and `calls`: the calls to the routines that are not part of the batch,
`(stub name, the words it pops in the order pushed)`. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out). `rows8` / `clubs` are the tables `DS:D7BA` / `D7C2`
point at (the 8-byte rows, the 62-byte club rows). The routine takes no argument.
"""
POPS = {'0E7A': 'w'}          # the routines outside the batch: the kind of each word they pop in the order pushed (w a word)


class Machine:
    def __init__(self, regions, rows8, clubs, rets):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows8, self.clubs = bytes(rows8), bytes(clubs)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    # ---------------------------------------------------------------- the routine

    def rB42E(self):
        best = 0x3C
        for side in range(2):
            for slot in range(1, 0x15):
                at = 0xD146 + 0x28 * side + 2 * slot
                if above(self.w(at), 0x1388):
                    self.setw(at, self.w(at) - 0x2710)
                if above(self.w(at), best):
                    self.setw(0xD142, self.club_word(self.w(0xD6E4 + 2 * side), slot))
                    best = self.w(at)
        if self.w(0xD142) != 0:
            row = self.w(0xD142) << 3 & 0xFFFF
            if self.stub('0E7A', self.rows8[row]) & 0xFF != 0 and self.rows8[row + 1] > 0x11:
                self.setw(0xD142 + 2 * (1 + (self.rows8[row] != self.b(0xDCBA))), self.w(0xD142))

    def club_word(self, club, slot):
        """The word of the club row `club` at slot `slot` (the table `DS:D7C2` points at: 62 bytes a row, the slots from byte 2 - 0x40 ...)."""
        at = 62 * club + 2 * slot - 0x40 & 0xFFFF
        return self.clubs[at] | self.clubs[at + 1] << 8


def above(v, limit):
    """The signed compare `v > limit` of a word against a limit that is not negative: a word with its top bit set is negative, so never above."""
    return v & 0x8000 == 0 and v > limit


def rule(regions, rows8, clubs, rets):
    m = Machine(regions, rows8, clubs, rets)
    m.rB42E()
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
