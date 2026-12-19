"""T290: the rule of the screen routine `0AB9:D5D6` (a model, checked against the routine's machine code).

`rule(args, regions, table, bank, rets, effects)` returns a dict: `value` (None), `regions` (the data segment's windows after the call), `calls`: the calls to the routines outside the batch,
`(stub name, the words they pop in the order pushed, the registers logged...)` in the order made. A Pascal-runtime routine that pops fewer words than were pushed leaves the others on the stack for
the next call, as the listing's `retf n` does: the model keeps that stack of words (`push`, `call`). `rets` holds each stub's answers (the value in AX, `name.dx` DX; 0 when the list is out),
`effects` the bytes a stub writes at its successive calls (a data-segment offset, or `('bp', offset)` in the routine's own frame).
"""
DS = 0x2864
SS = 0x9000
CS = 0x0AB9
BP = 0xFFEA                            # the frame the harness gives the routine: the stack's top 0xFFF0, minus the argument, the return and the saved BP
POPS = {        # the routines outside the batch: the words each pops (`retf n`), the kind of each in the order pushed (w a word, b a byte pushed from AL whose high byte is stale), the registers logged
    '164F': ('', ()), '0A12': ('wwwww', ()), '0E1F': ('', ('AX', 'DX')), '0D94': ('w', ()), '0DAA': ('b', ()), '052F': ('wwww', ()), '0EE3': ('www', ()), '142B': ('ww', ()),
    '041B': ('wwwwwww', ()), '4759': ('b', ()), '07C9': ('ww', ()), '0283': ('wwwwww', ()), '0E7A': ('w', ()), '034B': ('wwww', ()), '0203': ('www', ()), '0F8B': ('www', ()),
    '3108': ('', ()), '1986': ('b', ()), '966F': ('w', ()), '9702': ('ww', ()), 'D1DD': ('w', ()), 'D29E': ('w', ()), '045C': ('ww', ()),
}


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Spin(Exception):
    pass


class Machine:
    def __init__(self, regions, table, bank, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.table, self.bank = bytes(table), bytes(bank)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
        self.calls = []
        self.stack = []                 # the words pushed and not yet popped by a callee
        self.frame = {}                 # the routine's own frame, {offset from BP: byte}: the locals and the set tables the callees fill
        self.ax = self.dx = 0

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) + 256 * self.b(a + 1)

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def local(self, off):
        return self.frame.get(off, 0)

    def push(self, *words):
        self.stack += [x & 0xFFFF for x in words]

    def call(self, name, *regs):
        """A call to a routine outside the batch: it pops its words from the stack, answers in AX (and DX) and writes its bytes."""
        kinds, logged = POPS[name]
        taken = self.stack[len(self.stack) - len(kinds):] if kinds else []
        del self.stack[len(self.stack) - len(kinds):]
        self.calls.append((name,) + tuple(w & 0xFF if k == 'b' else w for w, k in zip(taken, kinds)) + tuple(regs[:len(logged)]))
        script = self.rets.get(name)
        self.ax = (script.pop(0) if script else 0) & 0xFFFF
        dx = self.rets.get(name + '.dx')
        if dx is not None:
            self.dx = (dx.pop(0) if dx else 0) & 0xFFFF
        queue = self.effects.get(name)
        if queue:
            for effect in queue.pop(0):
                if effect[0] == 'bp':
                    self.frame[effect[1]] = effect[2] & 0xFF
                else:
                    self.setb(effect[0], effect[1])
        if len(self.calls) > 4000:
            raise Spin()

    def far(self, a):
        """The far pointer variable at `a`: (segment, offset) as `les di, [a]` pushes them (the segment first)."""
        return self.w(a + 2), self.w(a)

    def member(self, element, buffer):
        """The set test the Pascal runtime makes: `element in [DCBA, DCBB]` through the set tables `0E1F`, `0D94` and `0DAA` build in the frame at `buffer`."""
        self.call('0E1F', 0x100 | element, 0x20)
        ax, dx = self.ax, self.dx
        self.push(dx, ax, SS, BP + buffer, 0)
        self.call('0D94')
        for a in (0xDCBA, 0xDCBB):
            self.push(self.b(a))
            self.call('0DAA')
        del self.stack[-4:]                                               # the four words 0D94 left: popped into DI, ES, AX, DX
        return self.local(buffer + dx) & ax & 0xFF != 0

    def copy(self, source, target):
        self.push(*self.far(source), *self.far(target), 0xFA0)
        self.call('0A12')

    # ---------------------------------------------------------------- the routine

    def rD5D6(self, arg):
        if arg & 0xFF != 0:
            self.copy(0xDD58, 0xDD60)
        self.call('164F')
        self.frame[-5] = 3
        if self.member(self.b(0xD6E6), -0x26):
            self.frame[-2] = 1
        elif self.member(self.b(0xD6E4), -0x46):
            self.frame[-2] = 0
        else:
            self.frame[-2] = 1
        while True:                                                     # D67B
            side = self.local(-2)
            self.frame[-4] = self.b(0xD6E4 + 2 * side)
            self.copy(0xD096 if self.b(0x0D18) != 0 else 0xD092, 0xD08E)
            self.push(self.local(-4), 0)
            self.call('9702')
            for target in (0x132E, 0x25CC):
                self.push(DS, target, DS, 0xDD5C)
                self.call('052F')
            for k in (0, 1):
                self.push(self.w(0xD6E4 + 2 * k), self.b(0x0CDC + k), 3)
                self.call('0EE3')
            self.push(self.local(-4), 1, 1)
            self.call('0EE3')
            high = (self.w(0xD6E6) * 0xAE & 0xFFFF) >> 8                 # the high byte of the product stays in AH under the two bytes that follow
            at = (self.w(0xD6E6) * 0xAE + 3 * self.bank[0] - 0xB1) & 0xFFFF
            self.push(7, SS, BP - 0x106, high << 8 | self.table[at], high << 8 | self.bank[0])
            self.call('142B')
            self.push(3, 2, DS, 0xDD5C)
            self.call('041B')
            self.push(SS, BP - 0x106, self.local(-2))
            self.call('4759')
            self.push(0, self.ax)
            self.call('07C9')
            self.push(0xA, 0x12, DS, 0xDD5C)
            self.call('0283')
            self.push(self.w(0xD6E4 + 2 * (1 if side == 0 else 0)), self.b(0x0CD8), 3)
            self.call('0EE3')
            self.push(self.local(-4))
            self.call('0E7A')
            if self.ax & 0xFF != 0:
                where = (self.w(0xDD5C) + self.b(0x0CDB) * 0xA0 + 0xFF62) & 0xFFFF
                self.push(self.w(0xDD5E), where, 0xC, 0x11)
                self.call('034B')
            if self.b(0xDD56) != 0:
                self.push(0xE, CS, 0xD5CC, 0x11, 3, DS, 0xDD5C)
                self.call('041B')
            self.push(self.b(0x0CD7 + self.local(-5)), 2, 0x11)
            self.call('0203')
            self.push(SS, BP - 5, 4)
            self.call('0F8B')
            key = self.b(0xDE88)
            self.frame[-1] = 1 if key == 1 and self.b(0x0D18) != 0 else 0
            if key == 0xD:
                self.call('3108')
            else:
                self.push(key)
                self.call('1986')
                if self.ax & 0xFF == 0x54 and self.leave_here():
                    pass
                elif key == 0x20:
                    self.push(BP)
                    self.call('D1DD')
                elif key == 2:
                    choice = self.local(-5)
                    if choice == 1:
                        self.frame[-2] = 1 if self.local(-2) == 0 else 0
                    elif choice == 2:
                        self.push(1, 0)
                        self.call('045C')
                    elif choice == 3:
                        self.frame[-1] = 1
                    elif choice == 4:
                        self.leave_here()
            if self.local(-1) == 0:
                continue
            self.push(BP)
            self.call('D29E')
            if self.ax & 0xFF == 0:
                continue
            break
        if self.b(0x0D18) != 0:
            self.copy(0xDD60, 0xDD58)
        self.setb(0x0D18, 1)
        self.call('164F')

    def leave_here(self):
        """`0E7A([bp-4])` and, when it answers, `966F([bp-4])`: whether the routine was called."""
        self.push(self.local(-4))
        self.call('0E7A')
        if self.ax & 0xFF == 0:
            return False
        self.push(self.local(-4))
        self.call('966F')
        return True


def rule(args=(), regions=None, table=b'', bank=b'', rets=None, effects=None):
    m = Machine(regions or {}, table, bank, rets or {}, effects or {})
    try:
        m.rD5D6(args[0] if args else 0)
    except Spin:
        return {'error': 'spin'}
    return {'value': None, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
