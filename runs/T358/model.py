"""T358: the rule of the routine `0AB9:52B6` (a model, checked against the routine's machine code).

`rule(regions, rets, effects)` returns a dict: `value` (None), `regions` (the data segment's windows after the call) and `calls`: the calls to the routines that are not part of the batch,
`(stub name, the words it pops in the order pushed)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out), `effects` the bytes of the data
segment a stub writes at its successive calls (`(offset, byte)`).
"""
DS = 0x2864
POPS = {'01E0': 'w', '5267': '', 'A4F2': 'w', '1CA1': 'ww', '1E4E': 'ww', '67D0': 'wwww'}      # the routines outside the batch: the kind of each word they pop in the order pushed


class Machine:
    def __init__(self, regions, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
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
        value = script.pop(0) if script else 0
        queue = self.effects.get(name)
        if queue:
            for off, byte in queue.pop(0):
                self.setb(off, byte)
        return value

    # ---------------------------------------------------------------- the routine

    def r52B6(self):
        self.setb(0xD0B8, 1)
        self.stub('01E0', 4)
        for row in range(1, 0x17):
            self.setw(0xCCF7 + 0x19 * row, self.w(0xCCEF + 0x19 * row))
        before = self.b(0xD1CA)
        if self.b(0xD0B9) != 0:
            return
        high = self.stub('5267') >> 8 << 8              # AH of the answer stays above the flag pushed next
        self.stub('A4F2', high | (before == 0))
        for row in range(1, 0x17):
            at = 0xCCEF + 0x19 * row
            if self.stub('1CA1', DS, at) & 0xFF != 0:
                continue
            answer = self.stub('1E4E', DS, at) & 0xFF
            if self.b(0xD1CA) == 0:
                line = answer - (answer >> 7) * 0x100          # the byte as a signed number (`cbw`)
            else:
                line = answer == 0
            value = self.b(0xA338 + line)
            self.stub('67D0', value - (value >> 7) * 0x100, 0, DS, at)


def rule(regions, rets, effects):
    m = Machine(regions, rets, effects)
    m.r52B6()
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
