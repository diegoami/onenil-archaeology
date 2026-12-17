"""T275: the rule of ten routines of the match engine's action loop (`0AB9:4180`, `4218`, `4416`, `4613`, `4665`, `46D4`, `4794`, `4B6B`, `4E5C`, `537C`) (a model, checked against the routines'
machine code).

`rule(name, args, regions, record, rets)` returns a dict: `value` (the low byte the routine leaves in AL, None for a procedure), `record` (the 32 bytes of the scene record the routine reaches through
its parent's frame or its far pointer), `flag` (the byte the nested routine `4665` sets in its parent's frame), `regions` (the data segment's windows after the call), `calls`: the calls to the routines
that are not part of the batch, `(stub name, arguments...)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out).
"""
DS = 0x2864
PTR = (0x3100, 0x0020)                 # the far pointer to the record, as the harness passes it (segment, offset): the routines pass it on unchanged
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
TABLE = (255, 1)                       # DS:A338, A339: the step of a side (T265)
ACTOR, FREE, POINT_KIND = 0xD09F, 0xD0B9, 0xCF54      # bytes
POINTERS = 0xCF46                      # the word: the last point (the same two bytes at CF46, CF47)
SLOTS = 0xD56                          # 0D56[side]: a side's first slot (bytes)
ARGS = {        # the routines outside the batch: the width of each argument in the order pushed (b: a byte pushed from AL, whose high byte is stale; w: a word; x: not read)
    '0000': 'w', '1E4E': 'ww', '20F5': 'www', '2129': 'www', '1A4C': 'www', '1AE2': 'www', '1F33': 'ww', '40C3': 'x', '3B5A': 'ww', '6CCE': 'w', '6F6E': 'ww', '474B': 'wx',
    '3B21': 'ww', '2FAA': 'www', '4B14': 'ww', '4AB1': 'ww', '4B4C': 'x', '1DB7': 'b', '6B2F': '', '1CD6': '', '1D3A': '', '1C7E': 'w', '6D83': '', '6DC0': '', '5A81': 'bw',
    '04C0': 'wwww', '0D1C': 'w', '0D3F': '', '076D': 'w',
}
VALUES = ('4180', '4218', '4416', '46D4')        # the routines that leave a byte in AL


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


class Machine:
    def __init__(self, regions, record, rets):
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.rec = bytearray(record)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []
        self.flag = 0

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) + 256 * self.b(a + 1)

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def rw(self, k):
        return self.rec[k] + 256 * self.rec[k + 1]

    def stub(self, name, *args):
        kinds = ARGS[name]      # an argument the callee does not read (`x`) is logged as 0 and need not be given
        self.calls.append((name,) + tuple(0 if kind == 'x' else args[i] & 0xFF if kind == 'b' else args[i] & 0xFFFF for i, kind in enumerate(kinds)))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def actor_record(self):
        return (RECORDS + RECORD_SIZE * self.b(ACTOR)) & 0xFFFF

    # ---------------------------------------------------------------- the routines

    def r4613(self, args):
        if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0 and self.w(0xCF51) == 0:
            self.rec[0x13] = 5
        elif self.rec[0x11] > 0:
            self.rec[0x11] -= 1
        else:
            self.rec[0x13] = 5
        self.rec[8:10] = self.rec[0:2]

    def r4665(self, args):
        if self.stub('0D1C', self.b(0xA98 + s8(self.b(0xD0B7)))) & 0xFF != 0:
            if self.b(0xD0BB) == 5:
                return
            if args[0] & 0xFF == 0x1B and self.stub('0D3F') & 0xFF != 0:
                return
            self.setw(0xCF4F, -self.w(0xCF4F))
            self.setw(0xCF4D, -self.w(0xCF4D))
            self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))
            self.stub('1DB7', args[0])
            self.flag = 1
            self.setb(0xD0B7, 0)

    def r46D4(self, args):
        if self.b(0xD0B8) != 0 or self.b(0xD0B7) != 0:
            if self.stub('0000', self.b(ACTOR)) & 0xFF == 0 and self.w(0xCF51) != 0:
                if abs(s8(self.b(0xCF47))) == 0x25 and abs(s8(self.b(0xCF46))) <= 1:
                    if abs(s8(self.b(0xCF46))) == 0 or self.stub('0D1C', 4) & 0xFF != 0:
                        kind = 1
                    else:
                        kind = 0
                    self.r4665([self.b(0xA96 + kind)])
        return self.flag

    def r4180(self, args):
        first = self.stub('076D', self.stub('1AE2', self.b(0xA92 + s8(self.b(POINT_KIND))), DS, self.actor_record()))
        if self.b(POINT_KIND) == 0 and self.stub('1F33', *PTR) & 0xFF != 0:
            kind = 0
        else:
            kind = 1
        second = self.stub('076D', self.stub('1AE2', self.b(0xA90 + s8(self.b(POINT_KIND))), *PTR) * self.b(0xA94 + kind))
        if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:
            self.stub('40C3')
            return 1
        return 0

    def r4218(self, args):
        if self.stub('3B5A', *PTR) & 0xFF != 0:
            if self.stub('0D3F') & 0xFF != 0:
                self.stub('6CCE', self.rec[7])
            else:
                self.stub('40C3')
            return 1
        return 0

    def r4416(self, args):
        if self.stub('0000', self.rec[7]) & 0xFF != 0 or self.stub('1E4E', *PTR) & 0xFF != 0:
            return 0
        if self.stub('20F5', self.w(POINTERS), *PTR) & 0xFF == 0:
            return 0
        return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 or self.stub('1A4C', 6, *PTR) & 0xFF == 0 else 0

    def r4794(self, args):
        if self.b(FREE) != 0:
            self.setw(0xCF51, 0)
        else:
            self.stub('6F6E', *PTR)
        self.stub('474B', 0x1D)
        if self.stub('20F5', self.rw(0), *PTR) & 0xFF != 0:
            self.stub('3B21', *PTR)
        else:
            self.stub('2FAA', 9, *PTR)

    def r4B6B(self, args):
        kind = self.b(POINT_KIND)
        near = self.stub('1E4E', *PTR)
        if kind != 0 and self.stub('4B4C') & 0xFF == 0:
            self.stub('4B14', *PTR)
            return
        self.stub('4AB1', *PTR)
        if kind != 0:
            self.stub('1DB7', 0x20)
        else:
            self.stub('1DB7', self.b(0xAA2 + s8(near)))
        self.setb(POINT_KIND, self.stub('0D3F'))

    def r4E5C(self, args):
        self.setb(0xD0B8, 0)
        self.stub('6B2F')
        if self.b(0xD1CA) != 0:
            self.setb(ACTOR, self.b(SLOTS + s8(self.stub('1CD6'))) + 10)
        else:
            self.setb(ACTOR, self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1)) + 10)
        self.setb(0xD1CA, 0)
        self.stub('1D3A')
        self.stub('1C7E', 1)

    def r537C(self, args):
        self.setb(0xCF47, TABLE[1 if s8(self.b(0xCF47)) > 0 else 0] * 0x27)
        self.stub('1DB7', 0x28 if self.b(POINTERS) == 0 else 0x29)
        self.setw(0xD0BE, 0x14)
        if self.b(0xD0A1) == 0 or self.stub('6D83') & 0xFF != 0:
            self.stub('5A81', 0 if self.stub('1CD6') & 0xFF != 0 else 1, 0)
        else:
            self.stub('6DC0')


def rule(name, args, regions, record, rets):
    m = Machine(regions, record, rets)
    value = getattr(m, 'r' + name)(list(args))
    return {'value': value if name in VALUES else None, 'record': bytes(m.rec), 'flag': m.flag if name == '4665' else 0, 'regions': {lo: bytes(m.mem[lo + i] for i in range(size)) for lo, size in m.sizes.items()}, 'calls': m.calls}
