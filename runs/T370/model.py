"""T370: the rules of three small routines of segment 0AB9 (models, checked against the machine code): `8663(word, record)` a record's set-up, `9FD0(list)` the eleven + three + six lines of a list,
`A8A0(parent)` a pass over a list of words in the parent's frame.

`rule(name, args, regions, frame, record, words, rows8, rets)` returns a dict: `value` (the routine's AX: not compared for the far routines, which leave it as it is), `regions` (the data segment's windows
after the call), `record` (the first 0x40 bytes of the record's memory after the call) and `calls`: the calls to the routines that are not part of the batch, `(stub name, the words it pops in the
order pushed)` in the order made. `args` are the words pushed in order, `frame` the parent's frame bytes `A8A0` reads (from its pointer), `record` / `words` / `rows8` the memory the far pointers reach,
`rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out).
"""
DS = 0x2864
POPS = {'8599': 'www', '0000': 'w', '1CBB': 'ww', '052F': 'wwww', '1FF1': 'www', '0B76': '', '4F89': 'w'}      # the routines outside the batch: the kind of each word they pop in the order pushed


class Machine:
    def __init__(self, args, regions, frame, record, words, rows8, rets):
        self.args = args
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.frame, self.words, self.rows8 = bytes(frame), bytes(words), bytes(rows8)
        self.record = bytearray(record)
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

    def table_word(self, at):
        return self.words[at] | self.words[at + 1] << 8

    # ---------------------------------------------------------------- 8663(word, segment, offset)

    def r8663(self):
        who, segment, at = self.args
        rec = self.record
        self.stub('8599', who, segment, at)
        rec[at], rec[at + 1] = self.b(0xD32), self.b(0xD33)
        rec[at + 2], rec[at + 3] = rec[at], rec[at + 1]
        pick = self.stub('0000', rec[at + 7]) & 0xFF != 0
        line = self.stub('1CBB', segment, at) & 0xFF
        line -= line >> 7 << 8                          # `cwde` after the low byte: a signed number
        rec[at + 5] = self.b(0xD0C8 + 2 * pick + line)
        rec[at + 0xC], rec[at + 0xD] = self.b(0xD2C), self.b(0xD2D)
        rec[at + 0x14] = rec[at + 0x15] = 0
        rec[at + 0x11] = 0
        rec[at + 0x17] = rec[at + 0x18] = 0
        rec[at + 6] = 0
        rec[at + 0x10] = 5

    # ---------------------------------------------------------------- 9FD0(segment, offset)

    def r9FD0(self):
        segment, at = self.args
        self.stub('052F', DS, 0x3D72, DS, 0xDD5C)
        for i in range(1, 0x15):
            shift = 1 if i <= 0xB else 2 if i <= 0xE else 3          # the number sent: i + 1 for the first eleven, i + 2 for the next three, i + 3 for the last six
            self.stub('1FF1', self.table_word(at + 2 * i - 2), i + shift, 0x3C)

    # ---------------------------------------------------------------- A8A0(parent frame)

    def rA8A0(self):
        side = self.frame[6]
        count = self.stub('0B76')
        if 0xC > count:
            return
        pointer = self.frame[0xA] | self.frame[0xB] << 8               # the offset of the list of words (its segment, the frame's next word, is the harness's)
        i = 0xC
        while True:
            cell = self.w(0xCCFD + 0x19 * (self.frame[8] | self.frame[9] << 8) - 0x19 * self.b(0xD56 + side))
            entry = self.table_word(pointer + 2 * i - 2)
            if entry != cell and self.stub('4F89', entry) & 0xFF == 0:
                self.setb(0xD076 + self.rows8[(entry << 3) + 7], i)
            if i == count:
                break
            i += 1


def rule(name, args, regions, frame, record, words, rows8, rets):
    m = Machine(args, regions, frame, record, words, rows8, rets)
    getattr(m, 'r' + name)()
    return {'value': None, 'calls': m.calls, 'record': bytes(m.record), 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
