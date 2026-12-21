"""T402: the rules of two routines of segment 0AB9 (models, checked against the machine code): `3155` and `21D7`, both with no argument.

`rule(name, regions, rows8, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call) and `calls`: the calls to the routines that are not part of the batch,
`(stub name, the words it pops in the order pushed)` in the order made. `rows8` is the table `DS:D7BA` points at, `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out).
"""
DS = 0x2864
POPS = {'1CA1': 'ww', '1ECC': 'ww'}      # the routines outside the batch: the kind of each word they pop in the order pushed


class Machine:
    def __init__(self, regions, rows8, rets):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows8 = bytes(rows8)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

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
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def cell(self, number):
        """The address of the cell `number` (cells of 0x19 bytes at DS:CCEF)."""
        return 0xCCEF + 0x19 * number

    # ---------------------------------------------------------------- 3155

    def r3155(self):
        for side in range(2):
            low = self.b(0xD56 + side)
            previous = None
            for i in range(low + 1, low + 0xC):
                at = self.cell(i)
                self.setw(at + 0xA, self.w(0xA3A + 2 * self.rows8[8 * self.w(at + 0xE) + 6]))
                if i > low + 1 and self.w(at + 0xA) == self.w(self.cell(previous) + 0xA):
                    byte = self.b(at + 0xA)
                    if abs(byte - (byte >> 7) * 0x100) > 4:
                        self.setb(at + 0xA, self.b(at + 0xA) - 3 * self.signed(self.b(0xA338 + (byte < 0x80))))        # a byte above 4 in absolute value is positive when below 0x80
                        self.setb(self.cell(previous) + 0xB, self.b(self.cell(previous) + 0xB) - 3)
                    else:
                        self.setb(at + 0xA, self.b(at + 0xA) + 3)
                        self.setb(self.cell(previous) + 0xA, self.b(self.cell(previous) + 0xA) - 3)
                previous = i

    @staticmethod
    def signed(byte):
        """A byte as a signed number (`cbw`)."""
        return byte - (byte >> 7) * 0x100

    # ---------------------------------------------------------------- 21D7

    def r21D7(self):
        for side in range(2):
            low = self.b(0xD56 + side)
            self.setb(0xD0A4 + side, low + 1)
            self.setb(0xD0A2 + side, 0)
            best, second = 0x64, 0x64
            for i in range(2, 0xC):
                at = self.cell(low + i)
                if self.stub('1CA1', DS, at) & 0xFF != 0 or self.b(0xD09F) == self.b(at + 7) or self.b(at + 0x13) == 0xD:
                    continue
                score = abs(self.signed(self.b(at)) - self.signed(self.b(0xCF46))) + abs(self.signed(self.b(at + 1)) - self.signed(self.b(0xCF47))) & 0xFFFF
                if score < best:
                    self.setb(0xD0A4 + side, self.b(at + 7))
                    best = score
                first = self.signed(self.stub('1ECC', DS, at) & 0xFF) * self.signed(self.b(0xCF47)) & 0xFFFF
                other = self.signed(self.stub('1ECC', DS, at) & 0xFF) * self.signed(self.b(at + 1)) & 0xFFFF
                if other ^ 0x8000 < first ^ 0x8000 and score < second:
                    self.setb(0xD0A2 + side, self.b(at + 7))
                    second = score


def rule(name, regions, rows8, rets):
    m = Machine(regions, rows8, rets)
    getattr(m, 'r' + name)()
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
