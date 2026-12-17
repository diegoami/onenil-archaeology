"""T272: the rule of eleven per-record routines of the match engine (`0AB9:561E`, `56EE`, `5728`, `5B52`, `5BC2`, `5C48`, `5CA1`, `5D1F`, `5DA3`, `5E09`, `5EB3`) (a model, checked against the
routines' machine code).

`rule(name, regions, record, rows, bank, rets)` returns a dict: `record` (the 32 bytes of the scene record the routine is given a far pointer to), `regions` (the data segment's windows after the call),
`calls`: the calls to the routines that are not part of the batch, `(stub name, arguments...)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is
out); `rows` is what `DS:D7BA` points at (8-byte rows), `bank` what `DS:D7D2` points at.
"""
DS = 0x2864
PTR = (0x3100, 0x0020)                 # the far pointer to the record, as the harness passes it (segment, offset): the routines pass it on unchanged
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
ACTOR, TARGET, FLAG, FREE = 0xD09F, 0xD0A0, 0xD0B6, 0xD0B9      # bytes
POINT = 0xD0A8                         # the word: the point an action aims at
POINTERS = 0xCF46                      # the word: the last point (the same two bytes at CF46, CF47)
SIDES, SLOTS = 0xD0A4, 0xD56           # D0A4[side], 0D56[side]: bytes


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


class Machine:
    def __init__(self, regions, record, rows, bank, rets):
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.rec = bytearray(record)
        self.rows, self.bank = rows, bank
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) + 256 * self.b(a + 1)

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def rw(self, k):
        return self.rec[k] + 256 * self.rec[k + 1]

    def setrw(self, k, v):
        self.rec[k] = v & 0xFF
        self.rec[k + 1] = (v >> 8) & 0xFF

    def setrb(self, k, v):
        self.rec[k] = v & 0xFF

    def stub(self, name, *args):
        self.calls.append((name,) + tuple(a & 0xFFFF for a in args))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def mine(self, *rest):
        """The call's arguments with the far pointer to the record last."""
        return rest + PTR

    def actor_record(self):
        return (RECORDS + RECORD_SIZE * self.b(ACTOR)) & 0xFFFF

    # ---------------------------------------------------------------- the per-record routines

    def r561E(self):
        self.setrw(8, self.rw(0xA))
        self.rec[0xD] = self.b(0xAAA + self.rows[(self.rw(0xE) << 3 & 0xFFFF) + 6])
        self.setrb(9, self.rec[9] + self.rec[0xD])
        self.setrw(8, self.stub('1F5E', self.rw(8), *PTR))
        if self.rec[7] == self.b(SLOTS + s8(self.stub('1CD6'))) + 0xB:
            self.setrw(8, self.stub('1F5E', self.w(0xABA), *PTR))
        if self.b(ACTOR) == self.rec[7]:
            self.setrw(8, self.stub('1F5E', self.w(0xAB8), *PTR))
        if self.b(FREE) == 0 and self.stub('1F99', *PTR) & 0xFF != 0:
            if self.b(ACTOR) == self.rec[7]:
                self.rec[0x13] = 2
                self.setb(0xCF53, 0)
                self.stub('1DB7', 0x31)
            else:
                self.rec[0x13] = 0

    def r56EE(self):
        if self.stub('1C1E', 0) & 0xFF != 0:
            self.setb(TARGET, 0)
            self.stub('2625', self.stub('1F5E', self.w(0xABC), *PTR), 6, *PTR)
            self.stub('1C7E', 5)
            self.stub('01E0', 2)

    def r5728(self):
        if self.rw(0) == self.w(0xD32) or self.rw(0) == self.w(0xD2E):
            self.setrw(8, self.rw(0))
        else:
            self.setrw(8, self.w(0xD30))
        if self.stub('1F99', *PTR) & 0xFF != 0:
            self.rec[0x13] = 4
            self.setrw(0, self.w(0xD32))
            self.setrw(8, self.rw(0))
            self.stub('6E28', *PTR)

    def r5B52(self):
        if self.stub('1F99', *PTR) & 0xFF != 0:
            if self.b(FLAG) != 0:
                self.stub('2C3D', self.b(SIDES + s8(self.stub('1CBB', *PTR))), *PTR)
                self.stub('1C7E', 5)
            elif self.rec[0x11] > 0:
                self.rec[0x11] -= 1
            else:
                self.setb(0xCF53, 0)
                self.stub('1DB7', 0x2A)
                self.setb(FLAG, 1)
                self.stub('1A38')

    def r5BC2(self):
        if self.rec[7] == self.b(ACTOR):
            self.r5B52()
        elif self.b(SIDES + s8(self.stub('1CBB', *PTR))) == self.rec[7]:
            first = self.stub('0D3F')
            second = self.stub('0D3F')
            self.setrb(8, int(s8(self.b(POINTERS)) / 2) + second - first)
            dx = self.stub('1ECC', *PTR)
            self.setrb(9, s8(self.b(POINTERS + 1)) + self.stub('076D', 4) * dx)
        else:
            self.stub('3977', *PTR)

    def r5C48(self):
        if self.stub('1F99', *PTR) & 0xFF != 0:
            if self.b(FLAG) != 0:
                self.stub('2E53', *PTR)
                self.stub('1C7E', 5)
            elif self.rec[0x11] > 0:
                self.rec[0x11] -= 1
            else:
                self.setb(0xCF53, 0)
                self.stub('1DB7', 0x2C)
                self.setb(FLAG, 1)
                self.stub('1A38')

    def r5CA1(self):
        if self.rec[7] == self.b(ACTOR):
            self.r5C48()
        else:
            self.stub('3977', *PTR)

    def r5D1F(self):
        if self.stub('1F99', *PTR) & 0xFF != 0:
            if self.rw(0) == self.w(POINT):
                if self.b(FLAG) != 0:
                    self.stub('2BC6', *PTR)
                    self.stub('1C7E', 5)
                elif self.stub('5CC4', 0) & 0xFF != 0:
                    self.setrb(9, s8(self.stub('1ECC', *PTR)) * -0x25)
                    self.stub('1DB7', 0x2E)
                    self.setb(FLAG, 1)
            else:
                self.setb(TARGET, self.rec[7])
                self.setrw(8, self.w(POINT))

    def r5DA3(self):
        if self.rec[7] == self.b(ACTOR):
            self.r5D1F()
        elif self.stub('0000', self.rec[7]) & 0xFF != 0:
            self.stub('32DA', *PTR)
        elif self.stub('20F5', self.rw(0), DS, self.actor_record()) & 0xFF != 0:
            self.setrw(8, 0)
        else:
            self.stub('3977', *PTR)

    def r5E09(self):
        if self.stub('1F99', *PTR) & 0xFF != 0:
            if self.rw(0) == self.w(POINT):
                if self.b(FLAG) != 0:
                    self.stub('2CCD', 0x11, 3, *PTR)
                    self.stub('1C7E', 5)
                elif self.stub('1C1E', 0) & 0xFF != 0:
                    self.setrb(9, s8(self.stub('1ECC', *PTR)) * 0x18)
                    self.stub('1DB7', 0x3C if self.b(FREE) != 0 else 0x2F)
                    self.setb(FLAG, 1)
            else:
                self.stub('00D6', self.bank[2] << 2)
                self.setb(TARGET, self.rec[7])
                self.setrw(8, self.w(POINT))

    def r5EB3(self):
        if self.rec[7] == self.b(ACTOR):
            self.r5E09()
        else:
            if self.b(FREE) == 0:
                if self.stub('0000', self.rec[7]) & 0xFF != 0:
                    self.setrw(8, self.stub('1F5E', self.w(0xAE6), *PTR))
                else:
                    kind = (self.stub('1E9F', *PTR) & 0xFF) * 2
                    self.setrw(8, self.w(0xABA + 0x14 * s8(self.stub('1E4E', *PTR)) + kind))
                    self.setrb(9, self.rec[9] * s8(self.stub('1ECC', DS, self.actor_record())))
            elif self.stub('1E4E', *PTR) & 0xFF == 0 and self.stub('0000', self.rec[7]) & 0xFF != 0:
                self.setrw(8, self.stub('1F5E', self.w(0xAE6), *PTR))
            else:
                self.setrw(8, self.w(0xAE6 + 2 * self.rec[7]))
            if self.stub('1F99', *PTR) & 0xFF != 0:
                self.rec[0x13] = 0


def rule(name, regions, record, rows, bank, rets):
    m = Machine(regions, record, rows, bank, rets)
    getattr(m, 'r' + name)()
    return {'record': bytes(m.rec), 'regions': {lo: bytes(m.mem[lo + i] for i in range(size)) for lo, size in m.sizes.items()}, 'calls': m.calls}
