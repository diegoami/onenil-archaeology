"""T338: the rule of the menu screen `0AB9:B271` (a model, checked against the routine's machine code).

`rule(args, regions, rows8, rows15, clubs, rets, effects)` returns a dict: `value` (None), `rows15` (the 15-byte rows `DS:D7BE` points at), `regions` (the data segment's windows after the call),
`calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order made. `rets` holds each stub's answers (the value in AX, taken in
turn; 0 when the list is out), `effects` the bytes of the data segment a stub writes at its successive calls (`(offset, byte)`: the menu call leaves the selection and the key). `args[0]` is the
player's index (`[bp + 6]`).
"""
DS = 0x2864
ROWS15_SEG = 0x3C00                    # the harness's segment of the 15-byte rows
BP = 0xFFE8                            # the frame the harness gives the routine: the stack's top 0xFFF0, minus the two arguments, the return and the saved BP
POPS = {        # the routines outside the batch: the kind of each word they pop in the order pushed (w a word)
    '052F': 'wwww', '95B3': 'w', '0203': 'www', '0F8B': 'www', 'B0F5': 'ww', '4F89': 'w', '0259': 'ww', '011D': 'wwww',
}


class Machine:
    def __init__(self, regions, rows8, rows15, clubs, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows8, self.clubs = bytes(rows8), bytes(clubs)
        self.rows15 = bytearray(rows15)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        value = script.pop(0) & 0xFFFF if script else 0
        queue = self.effects.get(name)
        if queue:
            for off, byte in queue.pop(0):
                self.setb(off, byte)
        return value

    def bit(self, at, n, op):
        """The library's bit routine on the byte at `at` of the 15-byte rows: bit n - 1 set (`232A:00D5`) or cleared (`00F8`); the selections are 1 ... 5, so n is 1 ... 8."""
        if op:
            self.rows15[at] = self.rows15[at] & ~(1 << n - 1) & 0xFF
        else:
            self.rows15[at] |= 1 << n - 1

    # ---------------------------------------------------------------- the routine

    def rB271(self, args):
        who = args[0]
        at = 15 * who + 0xA
        self.setb(0x9A2A, 0)
        self.stub('052F', DS, 0x176C, DS, 0xDD5C)
        self.stub('052F', DS, 0x145E, DS, 0xDD5C)
        free = 0
        if self.b(0x0D91) != 0 and self.rows8[(who << 3) + 6] > 1 and self.b(0x037E) < 0xC and self.stub('4F89', who) & 0xFF == 0:
            free = 1
        if self.b(0x0C74) == 5 and free == 0:
            self.setb(0x0C74, 1)
        while True:
            self.stub('95B3', who)
            self.stub('0203', self.b(0x0C74) + 0xD, 2, 0x23)
            self.stub('0F8B', DS, 0x0C74, free + 4)
            if self.b(0xDE88) == 2:
                line = self.b(0x0C74)
                if line == 5:
                    self.stub('B0F5', who, BP)
                elif self.stub('0259', line + 4, self.rows15[at]) & 0xFF == 0:
                    self.bit(at, line + 4, False)
                    self.bit(at, line, True)
                elif self.stub('0259', line, self.rows15[at]) & 0xFF == 0:
                    self.bit(at, line, False)
                else:
                    self.bit(at, line + 4, True)
                    mark = self.stub('0259', line, self.clubs[62 * self.rows8[who << 3] - 5 & 0xFFFF])
                    self.stub('011D', line, ROWS15_SEG, at & 0xFFFF, mark)
            if self.b(0xDE88) in (1, 0xD):
                break
        if self.b(0xDE88) == 0xD:
            self.setb(0x9A2A, 1)                                  # the routine's toggle of the byte it cleared at its entry (no callee writes it here)


def rule(args, regions, rows8, rows15, clubs, rets, effects):
    m = Machine(regions, rows8, rows15, clubs, rets, effects)
    m.rB271(args)
    return {'value': None, 'rows15': bytes(m.rows15), 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
