"""T354: the rule of the routine `0AB9:DA41` (a model, checked against the routine's machine code).

`rule(regions, first, clubs, rets)` returns a dict: `value` (None), `regions` (the data segment's windows after the call, unchanged) and `calls`: the calls to the routines that are not part of the batch,
`(stub name, the words it pops in the order pushed)` in the order made. The model keeps the stack: a call pops as many words as the callee's `retf n` says, and the words pushed for it above that stay for
the next call (the routine leaves with `leave`). `first` / `clubs` are the tables `DS:D7D2` / `D7CA` point at; `rets` holds each stub's answers (not used by the routine).
"""
DS = 0x2864
SS = 0x9000
SCREEN = 0xDD5C             # DS:DD5C, the far pointer to the screen's buffer
TEXT = 0xFDEA               # [bp - 0x202]: the harness's frame pointer 0xFFEC (the stack's top 0xFFF0, the return, the saved BP) minus 0x202
NAME = 0xFEEA               # [bp - 0x102]
POPS = {'052F': 4, '005A': 2, '041B': 7, '142B': 2, '02DF': 2, '07C9': 2, '030C': 7, '01C2': 5}      # the routines outside the batch: the number of words each pops


class Machine:
    def __init__(self, regions, first, clubs):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.first, self.clubs = bytes(first), bytes(clubs)
        self.stack = []
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def push(self, *words):
        self.stack += [x & 0xFFFF for x in words]

    def call(self, name):
        n = POPS[name]
        assert len(self.stack) >= n, name           # a callee pops only words that were pushed
        self.calls.append((name,) + tuple(self.stack[-n:]))
        del self.stack[-n:]

    def screen(self, name, *words):
        self.push(*words, DS, SCREEN)
        self.call(name)

    # ---------------------------------------------------------------- the routine

    def rDA41(self):
        for text in (0x63E2, 0x66B4, 0x19DE):
            self.push(DS, text, DS, SCREEN)
            self.call('052F')
        for side in range(2):
            self.push(self.b(0xD0C8 + side), SS, NAME, self.w(0xD7B2 + 2), self.w(0xD7B2) + (self.w(0xD6E4 + 2 * side) << 4) - 0x10)
            self.call('005A')
            self.screen('041B', self.b(0xCDE + side), 2)
        product = self.w(0xD6E6) * 0xAE
        star = product >> 8 << 8            # AH stays the high byte of the product in the two bytes pushed below
        self.push(5, SS, TEXT, SS, NAME)
        self.push(star | self.clubs[product + 3 * self.first[0] - 0xB1 & 0xFFFF], star | self.first[0])
        self.call('142B')
        self.call('005A')
        self.screen('041B', 1, 0x2A)
        self.push(DS, SCREEN)
        self.call('02DF')
        self.push(6, SS, NAME, self.w(0xD6EA), self.w(0xD6E8))
        self.call('07C9')
        self.screen('030C', 3, 0x1B)
        self.push(self.w(SCREEN + 2), self.w(SCREEN), self.w(0xD092 + 2), self.w(0xD092), 0xFA0)
        self.call('01C2')


def rule(regions, first, clubs, rets):
    m = Machine(regions, first, clubs)
    m.rDA41()
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(len(raw))) for lo, raw in regions.items()}}
