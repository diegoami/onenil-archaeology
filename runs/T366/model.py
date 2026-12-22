"""T366: the rule of the routine `0AB9:DBC6` (a model, checked against the routine's machine code).

`rule(regions, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call) and `calls`: the calls to the routines that are not part of the batch,
`(stub name, the words it pops in the order pushed)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out). The routine takes no argument it reads
(its `ret 2` pops the word its caller pushed).
"""
DS = 0x2864
POPS = {'076D': 'w', '1CA1': 'ww', '0D3F': '', '1AE2': 'www', '1A4C': 'www', '0D1C': 'w', '4E0C': 'w', '69B8': ''}      # the routines outside the batch: the kind of each word they pop in the order pushed


class Machine:
    def __init__(self, regions, rets):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    # ---------------------------------------------------------------- the routine

    def rDBC6(self):
        draw = self.stub('076D', 10) + 1
        pick = [self.b(0xD00 + draw) + self.b(0xD56), draw + self.b(0xD57)]       # the two cell numbers (words)
        if self.stub('1CA1', DS, self.cell(pick[1])) & 0xFF != 0 or self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0:
            return
        side = self.stub('0D3F') & 0xFF
        there, other = self.cell(pick[side]), self.cell(pick[side == 0])
        first = self.stub('1AE2', 0xE, DS, other)
        if self.stub('1AE2', 6, DS, there) >= first:
            return
        if self.stub('1A4C', 4, DS, there) & 0xFF == 0 and self.stub('0D1C', 0x14) & 0xFF == 0:
            return
        first = self.stub('076D', self.stub('4E0C', self.w(other + 0xE)) & 0xFF)
        if self.stub('076D', self.stub('4E0C', self.w(there + 0xE)) & 0xFF) ^ 0x8000 <= first ^ 0x8000:       # the signed compare of two words
            return
        self.setb(0xD0A0, pick[side])
        self.setb(0xD09F, pick[side == 0])
        self.stub('69B8')

    def cell(self, number):
        """The address of the cell `number` (cells of 0x19 bytes at DS:CCEF)."""
        return 0xCCEF + 0x19 * number


def rule(regions, rets):
    m = Machine(regions, rets)
    m.rDBC6()
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
