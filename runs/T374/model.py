"""T374: the rule of the routine `0AB9:B570` (a model, checked against the routine's machine code).

`rule(regions, clubs, rows8, rows15, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call, unchanged), `rows15` (the 15-byte rows `DS:D7BE` points at, after the
call) and `calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order made. `clubs` / `rows8` are the tables `DS:D7C2` / `D7BA`
point at, `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out).
"""
BP = 0xFFEC                  # the frame pointer the routine gives its nested callee: the stack's top 0xFFF0, the return, the saved BP
POPS = {'B52C': 'ww', '0DAE': 'w'}      # the routines outside the batch: the kind of each word they pop in the order pushed


class Machine:
    def __init__(self, regions, clubs, rows8, rows15, rets):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.clubs, self.rows8 = bytes(clubs), bytes(rows8)
        self.rows15 = bytearray(rows15)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def player(self, side, slot):
        """The word `slot` (1 ... 0x14) of the side's club row (the table `DS:D7C2` points at: 62 bytes a row)."""
        at = 62 * self.w(0xD6E4 + 2 * side) + 2 * slot - 0x40 & 0xFFFF
        return self.clubs[at] | self.clubs[at + 1] << 8

    # ---------------------------------------------------------------- the routine

    def rB570(self):
        for side in range(2):
            for slot in range(1, 0x15):
                if self.player(side, slot) != 0:
                    self.rows15[15 * self.player(side, slot) + 6] = self.b(0xD197 + 0x14 * side + slot)
        for side in range(2):
            for slot in range(1, 0xC):
                who = self.player(side, slot)
                if who != 0 and self.rows8[8 * who + 6] == 0xD and (self.w(0xD146 + 0x28 * side + 2 * slot) & 0x8000 or self.w(0xD146 + 0x28 * side + 2 * slot) < 0x1388):
                    if self.stub('B52C', who, BP) & 0xFF != 0:
                        byte = self.rows15[15 * who + 6]
                        self.rows15[15 * who + 6] = self.stub('0DAE', byte - (byte >> 7) * 0x100 - 3) & 0xFF


def rule(regions, clubs, rows8, rows15, rets):
    m = Machine(regions, clubs, rows8, rows15, rets)
    m.rB570()
    return {'value': None, 'calls': m.calls, 'rows15': bytes(m.rows15), 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
