"""T346: the rule of the screen-header routine `0AB9:BBE2` (a model, checked against the routine's machine code).

`rule(args, regions, frame, rows8, tab, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call, unchanged) and `calls`: the calls to the routines that are not part of the
batch, `(stub name, the words it pops in the order pushed)` in the order made. `args[0]` is the parent's frame pointer; `frame` the bytes of the parent's frame from the pointer - 0x10 up. `rets` holds each
stub's answers (the value in AX, taken in turn; 0 when the list is out; `483C.dx` the value it leaves in DX).
"""
DS = 0x2864
SS = 0x9000
CS = 0x0AB9
LOCAL = 0xFEEA              # the routine's own 0x100-byte buffer: the harness's frame pointer 0xFFEA (the stack's top 0xFFF0, the argument, the return, the saved BP), minus 0x100
SCREEN = 0xDD5C             # DS:DD5C, the far pointer to the screen's buffer (words at DD5C, DD5E)
POPS = {        # the routines outside the batch: the kind of each word they pop in the order pushed (w a word, b a byte pushed from AL)
    '052F': 'wwww', '0C6F': 'b', '041B': 'wwwwwww', '44DC': 'w', '039D': 'wwwwww', 'BB79': 'w', '483C': 'w', '07C9': 'ww', 'BBA8': 'w', '034B': 'wwww',
}


class Machine:
    def __init__(self, args, regions, frame, rows8, tab, rets):
        self.frame_pointer = args[0]
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.frame = bytes(frame)
        self.rows8, self.tab = bytes(rows8), bytes(tab)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def f(self, off):
        """The byte of the parent's frame at `off` from its pointer."""
        return self.frame[off + 0x10]

    def fw(self, off):
        return self.f(off) | self.f(off + 1) << 8

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        return self.take(name)

    def take(self, name):
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    # ---------------------------------------------------------------- the routine

    def rBBE2(self):
        fp = self.frame_pointer
        kind = self.f(-0xD)
        self.stub('052F', DS, 0x14A0, DS, SCREEN)
        self.stub('052F', DS, 0x145E, DS, SCREEN)
        if kind == 5:
            self.stub('052F', DS, 0x1600, DS, SCREEN)
        who = self.fw(0xA)
        row = self.rows8[(who << 3) + 7]
        self.stub('0C6F', self.tab[who])
        self.stub('041B', self.b(0x8708 + row), SS, LOCAL, 4, 0x3B, DS, SCREEN)
        self.stub('44DC', who)
        self.stub('039D', SS, LOCAL, 4, 0x3D, DS, SCREEN)
        self.stub('BB79', fp)
        low = self.stub('483C', self.f(-0xF))
        self.stub('07C9', self.take('483C.dx'), low)
        self.stub('041B', self.b(0xCB2 + (kind == 2)), SS, LOCAL, 0xA, 0x3B, DS, SCREEN)
        self.stub('BBA8', fp)
        self.stub('07C9', self.fw(-6), self.fw(-8))
        self.stub('041B', self.b(0xCB2 + (kind == 4)), SS, LOCAL, 0x10, 0x3B, DS, SCREEN)
        shade = self.b(0xCB5 + kind)
        self.stub('034B', self.w(SCREEN + 2), self.w(SCREEN) + shade * 0xA0 - 0x2E, 0xE, 0x16)
        self.stub('041B', 0xE, CS, 0xBBE0, shade, 0x38, DS, SCREEN)


def rule(args, regions, frame, rows8, tab, rets):
    m = Machine(args, regions, frame, rows8, tab, rets)
    m.rBBE2()
    return {"value": None, "calls": m.calls, "regions": {lo: bytes(m.mem[lo + i] for i in range(len(raw))) for lo, raw in regions.items()}}
