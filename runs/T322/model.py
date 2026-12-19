"""T322: the rule of the cup tail `0AB9:E87A` and the week step `1B55:73D5` (a model, checked against the routines' machine code).

`rule(name, args, regions, table, bank, rets, week)` returns a dict: `value` (None), `regions` (the data segment's windows after the call), `calls`: the calls to the routine outside the batch
(`72D6`, with the words it pops in the order pushed, the last the frame pointer of the caller `73D5`). `table` is what `DS:D7CA` points at, `bank` what `DS:D7D2` points at, `week` the parent frame's
word `E87A` reads.
"""
BP_E87A = 0xFFEA                       # the frames the harness gives the entries: the stack's top 0xFFF0, minus the arguments, the return and the saved BP
BP_73D5 = 0xFFE6
FRAME_E87A = 8 + 4 + 4 + 2             # the locals of E87A, the two words it pushes, the far return and the saved BP: the frame of 73D5 below E87A's
FINALS = {0x25: (3, 8, 2), 0x33: (4, 7, 2), 0x30: (7, 7, 4), 0x35: (8, 8, 4), 0x39: (6, 6, 6)}      # the bank's byte: the three words 73D5 pushes before the frame pointer for 72D6


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, table, bank):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.table, self.bank = bytes(table), bytes(bank)
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) + 256 * self.b(a + 1)

    def r73D5(self, bp):
        """The week step: the final the bank's byte names is settled by `72D6(three words, the frame)`."""
        if self.bank[0] in FINALS:
            self.calls.append(('72D6',) + FINALS[self.bank[0]] + (bp,))

    def rE87A(self, week):
        """The cup tail: for each club of the list, `73D5` when the table byte the club's row holds names this week."""
        for i in range(1, self.w(0xD686) + 1):
            club = self.b(0xD4FB + i)
            kind = self.table[(0xAE * club + 3 * week - 0xB1) & 0xFFFF]
            if self.b(0x0D0C + s8(kind)) == week:
                self.r73D5(BP_E87A - FRAME_E87A)


def rule(name, args=(), regions=None, table=b'', bank=b'', rets=None, week=0):
    m = Machine(regions or {}, table, bank)
    if name == 'E87A':
        m.rE87A(week)
    else:
        m.r73D5(BP_73D5)
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
