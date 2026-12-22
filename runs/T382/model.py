"""T382: the rule of the release pay-off `0AB9:A0A4(list, index)` (a model, checked against the routine's machine code).

`rule(args, regions, tables, rets)` returns a dict: `value` (None), `regions` (the data segment's windows, unchanged), `clubs` / `pending` (the first 0x1000 bytes of the club rows and of the pending
contracts after the call) and `calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)` in the order made; the register routine `0A2A` is
logged as `(name, AX, BX, CX, DX)`. `args` are the words pushed in order (`[segment, offset, index]` of the list of players, then the index), `tables` {segment: bytes} the harness's memory, `rets` holds
each stub's answers (the value in AX, taken in turn; 0 when the list is out; `<name>.dx` the value left in DX).
"""
SS = 0x9000
CS = 0x0AB9
TEXT = 0xFDDC               # [bp - 0x20a]: the harness's frame pointer 0xFFE6 (the stack's top 0xFFF0, three arguments, the return, the saved BP) minus 0x20A
NAME = 0xFEDC               # [bp - 0x10a]
LIST_SEG, ROWS15_SEG, ROWS8_SEG, REC_SEG, CLUBS_SEG, PENDING_SEG = 0x3A00, 0x3C00, 0x3E00, 0x4000, 0x4200, 0x4400
POPS = {'0098': 'www', '0B53': 'ww', '44DC': 'w', '0BD2': 'ww', '06E5': 'ww', '483C': 'w', '0A2A': 'R', '07C9': 'ww', '3875': 'www', '6447': 'wwwww', '67BD': 'www'}      # the number of words each pops


class Machine:
    def __init__(self, args, regions, tables, rets):
        self.args = args
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.tables = {seg: bytearray(raw) for seg, raw in tables.items()}
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def word(self, seg, at):
        table = self.tables[seg]
        return table[at] | table[at + 1] << 8

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def take(self, name):
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    # ---------------------------------------------------------------- the routine

    def rA0A4(self):
        segment, offset, index = self.args
        who = self.word(LIST_SEG, offset + 2 * index - 2)
        row, rows15 = 15 * who, self.tables[ROWS15_SEG]
        word = row & 0xFF00 | (rows15[row + 0xD] == 3)              # AH stays the high byte of 15 * who (the product)
        if self.stub('0098', word, CS, 0xA068) & 0xFF != 0:
            return
        self.stub('0B53', CS, 0xA081)
        self.stub('44DC', who)
        self.stub('0BD2', SS, NAME)
        if self.stub('06E5', SS, TEXT) & 0xFF == 0:
            return
        kind = 0                  # [bp - 6]: the frame's word, as the harness leaves it (0) when the amount is not asked
        if rows15[row + 0xC] > 0:
            low = self.stub('483C', rows15[row + 9])
            high = self.take('483C.dx')
            self.calls.append(('0A2A', rows15[row + 0xC], high, low, 0))
            low, high = self.take('0A2A'), self.take('0A2A.dx')
            kind = 1 + (self.tables[ROWS8_SEG][8 * who] != self.b(0xDCBA))
            self.stub('0B53', CS, 0xA08D)
            self.stub('07C9', high, low)
            self.stub('0BD2', SS, NAME)
            self.stub('0BD2', CS, 0xA09F)
            if self.stub('06E5', SS, TEXT) & 0xFF == 0 or self.stub('3875', kind, high, low) & 0xFF != 0:
                return
            at = 0x5E * kind - 0x24
            total = self.word(PENDING_SEG, at) + low
            pending = self.tables[PENDING_SEG]
            pending[at], pending[at + 1] = total & 0xFF, total >> 8 & 0xFF
            total = self.word(PENDING_SEG, at + 2) + high + (total >> 16)
            pending[at + 2], pending[at + 3] = total & 0xFF, total >> 8 & 0xFF
        club = self.b(0xDCB9 + self.tables[REC_SEG][4])
        self.stub('6447', who, club, 0, kind, 0)
        self.stub('67BD', segment, offset, index)
        clubs = self.tables[CLUBS_SEG]
        clubs[0x3E * club - 0xC] = clubs[0x3E * club - 0xC] - 1 & 0xFF


def rule(args, regions, tables, rets):
    m = Machine(args, regions, tables, rets)
    m.rA0A4()
    return {'value': None, 'calls': m.calls, 'clubs': bytes(m.tables[CLUBS_SEG][:0x1000]), 'pending': bytes(m.tables[PENDING_SEG][:0x1000]),
            'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
