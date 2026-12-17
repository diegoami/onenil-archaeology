"""T268: the rule of fourteen routines of the match engine's scene actions (`0AB9:43D2`, `406A`, `474B`, `4B4C`, `57E3`, `5902`, `5996`, `59B7`, `5A06`, `5A56`, `5A81`, `5AB6`, `5B21`, `5CC4`)
(a model, checked against the routines' machine code).

`rule(name, args, regions, frame, rets)` returns a dict: `value` (the low byte the routine leaves in AL, None for a procedure), `regions` (the data segment's windows after the call), `calls`: the calls to
the routines that are not part of the batch, `(stub name, arguments...)` in the order made (`b` arguments as their low byte). `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the
list is out). `frame` is `(offset, segment, byte)`: the far pointer and the byte that the nested routines `406A` and `474B` find in their parent's frame.
"""
DS = 0x2864
TABLE = (255, 1)                       # DS:A338, A339: the step of a side (T265)
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
ACTOR, TARGET, TAKEN, STAGE = 0xD09F, 0xD0A0, 0xD0A1, 0xD09E          # bytes
POINT = 0xD0A8                         # the word: the point an action aims at (across, along)
POINTERS = 0xCF46                      # the word: the last point (the same two bytes at CF46, CF47)
FREE = 0xD0B9                          # byte: while it is non-zero the stagings below do nothing
SIDES, SLOTS, FIRST = 0xD0A4, 0xD56, 0xD6E4          # D0A4[side], 0D56[side]: bytes; D6E4[2 side]: the club of a side
SLOT_WORDS = 0xCF5C                    # word table: CF5C + 10 side + 2 k
COUNTERS = 0xD0D2                      # byte table: D0D2 + 10 side + column (T268's counters)
KINDS = 0x9F6                          # 09F6[k]: bytes
LOCAL_COUNTERS = 0xD0D7                # byte table: D0D7 + 10 side (`474B`)
ARGS = {        # the routines outside the batch: the width of each argument in the order pushed (b: a byte pushed from AL, whose high byte is stale; w: a word)
    '0000': 'w', '1455': 'bww', '19A0': '', '1A18': 'b', '1C7E': 'b', '1CBB': 'ww', '1CD6': '', '1D3A': '', '1DB7': 'b', '1E14': 'w', '1ECC': 'ww', '207F': 'www', '20F5': 'www',
    '215D': 'ww', '577F': 'bw', '6B2F': '', 'B6BD': 'bb', '0E7A': 'w', '01E0': 'w',
}
VALUES = ('4B4C', '43D2', '406A', '5CC4')        # the routines that leave a byte in AL


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


class Machine:
    def __init__(self, regions, frame, rets):
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.frame = frame
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []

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

    def stub(self, name, *args):
        self.calls.append((name,) + tuple(a & 0xFF if kind == 'b' else a & 0xFFFF for a, kind in zip(args, ARGS[name])))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def rec(self, i):
        return (RECORDS + RECORD_SIZE * i) & 0xFFFF

    def step(self, a):
        """`DS:A338[a > 0]` for a signed byte `a`: 1 when it is positive."""
        return TABLE[1 if s8(a) > 0 else 0]

    # ---------------------------------------------------------------- the leaves

    def r4B4C(self, args):
        return 1 if 1 <= self.b(0xD0BB) <= 4 else 0

    def r43D2(self, args):
        if self.b(TAKEN) != 0:
            r = self.stub('1ECC', DS, self.rec(self.b(TAKEN)))
            self.stub('1A18', 1 if s8(r) < 0 else 0)
            if self.b(0xD0BD) == 0:
                self.stub('1E14', 0x43)
            self.setb(0xD0BD, 1)
        return 0

    def r406A(self, args):
        off = self.frame[0]
        if self.b(off + 7) == self.b(TARGET):
            r = self.stub('0000', self.b(off + 7))
            self.setw(off + 8, self.w(POINTERS) if r & 0xFF != 0 or self.w(0xCF51) < 10 else self.w(0xD0A6))
            return 1
        return 0

    def r474B(self, args):
        off, seg, byte = self.frame
        self.setb(ACTOR, self.b(off + 7))
        self.stub('1DB7', args[0])
        if self.b(FREE) == 0:
            side = s8(self.stub('1CBB', seg, off))
            self.setb(LOCAL_COUNTERS + 10 * side, self.b(LOCAL_COUNTERS + 10 * side) + 1)
        else:
            self.setb(ACTOR, byte)
        self.setb(0xD0B7, 0)

    def r5CC4(self, args):
        ok = 1
        for i in range(1, 0x17):
            if self.stub('0000', i) & 0xFF == 0 and self.b(ACTOR) != i:
                if self.stub('20F5', self.w(self.rec(i)), DS, self.rec(self.b(ACTOR))) & 0xFF != 0:
                    ok = 0
        return ok

    # ---------------------------------------------------------------- the action set-up

    def r57E3(self, args):
        code = args[1] & 0xFF
        self.setb(ACTOR, args[0])
        self.stub('1D3A')
        self.setb(TARGET, 0)
        self.setb(0xCF53, 1)
        self.setw(0xCF51, 0)
        self.stub('1C7E', code)
        rec = self.rec(self.b(ACTOR))
        if code == 10:
            self.setb(POINT, 0)
            self.setb(POINT + 1, self.stub('1ECC', DS, rec) * 0x1C)
        elif code == 9:
            self.setb(POINT, self.step(self.b(POINTERS)) << 3)
            self.setb(POINT + 1, self.step(self.b(POINTERS + 1)) * 0x24)
        elif code == 11:
            self.setw(POINT, self.w(POINTERS))
        elif code == 8:
            self.setb(POINT, self.step(self.b(POINTERS)) << 1)
            self.setb(POINT + 1, self.stub('1ECC', DS, rec) * -0x21)
        elif code == 7:
            self.setb(POINT, self.step(self.b(POINTERS)) << 3)
            self.setb(POINT + 1, self.b(POINTERS + 1))
        else:
            self.setw(POINT, self.w(rec))
        point = self.w(POINT)
        self.setw(rec + 8, point)
        self.setw(POINTERS, point)
        near = self.stub('215D', DS, rec)
        self.setb(rec + 0x11, self.stub('19A0') + 10 + near * 10)

    def r5902(self, args):
        side, k, code = args
        if self.stub('0E7A', self.w(FIRST + 2 * s8(side))) & 0xFF != 0:
            self.setw(SLOT_WORDS + 10 * s8(side) + 2 * k, self.stub('B6BD', side, k))
        else:
            self.stub('1455', side, self.b(KINDS + k), k)
        slot = self.stub('577F', side, k) & 0xFFFF
        slot = self.b(SLOTS + s8(side)) + slot if slot < 12 else self.b(SIDES + s8(side))
        self.r57E3([slot, code])

    def r5996(self, args):
        b, a = args
        self.stub('1DB7', a)
        where = COUNTERS + 10 * s8(self.stub('1CD6')) + s8(b)
        self.setb(where, self.b(where) + 1)

    def r59B7(self, args):
        if self.b(FREE) == 0:
            self.setb(TAKEN, 0)
            self.stub('6B2F')
            self.r57E3([self.b(SIDES + (0 if self.stub('1CD6') & 0xFF != 0 else 1)), 7])
            self.stub('1DB7', 0x2B)
            self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.rec(self.b(ACTOR)))) > 0 else 0)

    def r5A06(self, args):
        if self.b(FREE) == 0:
            self.setb(TAKEN, 0)
            self.stub('6B2F')
            self.r5902([0 if self.stub('1CD6') & 0xFF != 0 else 1, 2, 9])
            self.setb(STAGE, self.b(ACTOR))
            self.r5996([0, 0x2D])
            self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.rec(self.b(ACTOR)))) > 0 else 0)

    def r5A56(self, args):
        self.setb(TAKEN, 0)
        self.stub('01E0', 2)
        self.stub('6B2F')
        self.r5902([self.stub('1CD6'), 3, 10])
        self.r5996([2, 0x39])
        self.setb(0xD0B7, 1)

    def r5A81(self, args):
        side, flag = args
        if self.b(FREE) == 0:
            self.setb(TAKEN, 0)
            self.stub('6B2F')
            self.r5902([side, 5, 8])
            if flag & 0xFF:
                self.r5996([1, 0x3A])
            else:
                self.stub('1DB7', 0x38)

    def r5AB6(self, args):
        side = args[0]
        self.setb(TAKEN, 0)
        self.stub('6B2F')
        reach = s8(self.stub('1ECC', DS, self.rec(self.b(SLOTS + s8(side)) + 1))) * s8(self.b(POINTERS + 1))
        if reach >= 0x12 and abs(s8(self.b(POINTERS))) <= 4:
            self.r5902([side, 4, 0xB])
        else:
            self.r57E3([self.b(SIDES + s8(side)), 0xB])
        self.r5996([1, 0x3A])

    def r5B21(self, args):
        if self.stub('207F', self.w(POINTERS), DS, self.rec(self.b(ACTOR))) & 0xFF != 0:
            self.r5A81([self.stub('1CD6'), True])
        else:
            self.r5AB6([self.stub('1CD6')])


def rule(name, args, regions, frame, rets):
    m = Machine(regions, frame, rets)
    value = getattr(m, 'r' + name)(list(args))
    return {'value': value if name in VALUES else None, 'regions': {lo: bytes(m.mem[lo + i] for i in range(size)) for lo, size in m.sizes.items()}, 'calls': m.calls}
