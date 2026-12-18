"""T278: the rule of seven routines of the match engine's action loop and its set-up (`0AB9:47F1`, `4DFF`, `54E2`, `55EF`, `5FAB`, `79ED`, `7CD4`) (a model, checked against the routines' machine code).

`rule(name, regions, record, rows, bank, rets)` returns a dict: `record` (the 32 bytes of the scene record the routine is given a far pointer to, or reaches through its parent's frame), `rows` (the
8-byte rows `DS:D7BA` points at, as far as the routine was given them), `regions` (the data segment's windows after the call), `calls`: the calls to the routines that are not part of the batch,
`(stub name, arguments...)` in the order made. `rets` holds each stub's answers (the value in AX, taken in turn; 0 when the list is out); `bank` is what `DS:D7D2` points at.
"""
DS = 0x2864
PTR = (0x3100, 0x0020)                 # the far pointer to the record, as the harness passes it (segment, offset): the routines pass it on unchanged
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
TABLE = (255, 1)                       # DS:A338, A339: the step of a side (T265)
ACTOR, FREE, TARGET, KIND = 0xD09F, 0xD0B9, 0xD0A0, 0xCF54      # bytes
POINTERS = 0xCF46                      # the word: the last point (the same two bytes at CF46, CF47)
SLOTS, CLUBS, SIDE_BYTES = 0xD56, 0xD6E4, 0xD0C4      # 0D56[side]: a side's first slot; D6E4[2 side]: the club of a side (words); D0C4[side]: bytes
ARGS = {        # the routines outside the batch: the width of each argument in the order pushed (b: a byte pushed from AL, whose high byte is stale; w: a word; x: not read)
    '1E4E': 'ww', '1E28': 'bww', '20F5': 'www', '1AE2': 'www', '076D': 'w', '4794': 'x', '3B5A': 'ww', '0D3F': '', '6CCE': 'w', '3B21': 'ww', '1DB7': 'b', '6F6E': 'ww', '0B3F': 'ww',
    '04C0': 'wwww', '474B': 'wx', '2CB4': 'b', '1CD6': '', '0D1C': 'w', '0273': 'ww', '022B': 'w', '17F9': 'wwwxx', '537C': 'x', '53D7': 'x', '0000': 'w', '5A06': '', '1F99': 'ww',
    '215D': 'ww', '2CCD': 'wwww', '24EB': 'ww', '1C7E': 'w', '00D6': 'w', '57E3': 'ww', '4F95': '', '1C1E': 'w', '7A02': '', '022E': '', '1FB6': 'ww', '4BE5': 'x',
}


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, record, rows, bank, rets):
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.rec = bytearray(record)
        self.rows, self.bank = bytearray(rows), bank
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

    def rw(self, k):
        return self.rec[k] + 256 * self.rec[k + 1]

    def stub(self, name, *args):
        kinds = ARGS[name]      # an argument the callee does not read (`x`) is logged as 0 and need not be given
        self.calls.append((name,) + tuple(0 if kind == 'x' else args[i] & 0xFF if kind == 'b' else args[i] & 0xFFFF for i, kind in enumerate(kinds)))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def actor_record(self):
        return (RECORDS + RECORD_SIZE * self.b(ACTOR)) & 0xFFFF

    def leave_flip(self):
        """`CF4F` and `CF4D` negated, `CF51` := `04C0(0, 1, 0, CF51 >> 2)`."""
        self.setw(0xCF4F, -self.w(0xCF4F))
        self.setw(0xCF4D, -self.w(0xCF4D))
        self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))

    # ---------------------------------------------------------------- the routines

    def r47F1(self):
        if self.b(0xD0B8) == 0 and self.b(0xD0B7) == 0:
            return
        if self.stub('1E4E', *PTR) & 0xFF != 0:
            if self.b(FREE) == 0:
                self.stub('6F6E', *PTR)
                self.stub('1DB7', 0x1C)
            return
        if self.b(0xCF53) == 0:
            if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:
                code = 0xB
            else:
                code = 0x41 if self.b(KIND) != 0 else 0xD
            self.stub('1E28', code, *PTR)
            if self.b(KIND) != 0:
                first = self.stub('076D', self.stub('1AE2', 0xA, DS, self.actor_record()))
                second = self.stub('076D', self.stub('1AE2', 3, *PTR) * 2)
                if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:
                    self.stub('4794')
                    return
            else:
                first = self.stub('076D', self.stub('1AE2', 0xE, DS, self.actor_record()))
                second = self.stub('076D', self.stub('1AE2', 2, *PTR) + (0 if code == 0xB else 1))
                if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:
                    self.stub('4794')
                    return
            if self.stub('3B5A', *PTR) & 0xFF != 0:
                if self.stub('0D3F') & 0xFF != 0:
                    self.stub('6CCE', self.rec[7])
                else:
                    self.stub('4794')
            else:
                if self.b(KIND) == 0:
                    self.stub('1DB7', 0xC)
                self.stub('3B21', *PTR)
            return
        if self.b(0xD0B7) != 0:
            reach = 5
        else:
            reach = self.b(0xA9A + (1 if 5 <= self.b(0xD0BB) <= 7 else 0))
        if self.b(0xD0B7) == 0:
            base = 0
        elif self.b(0xD0BB) == 4:
            base = self.stub('1AE2', 0x16, DS, self.actor_record()) >> 1
        else:
            if self.stub('0D1C', 3) & 0xFF == 0:
                return
            base = self.stub('1AE2', 0x15, DS, self.actor_record()) >> 1
        if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:
            return
        if self.w(0xCF51) != 0:
            noise = self.stub('076D', self.stub('0B3F', DS, POINTERS) << 2)
            noise = noise if noise < 0x8000 else noise | 0xFFFF0000
            bound = base + noise
            roll = self.stub('076D', self.stub('1AE2', reach, *PTR))
            roll = roll if roll < 0x8000 else roll | 0xFFFF0000
            if (roll & 0xFFFFFFFF) ^ 0x80000000 <= (bound & 0xFFFFFFFF) ^ 0x80000000:
                return
        if self.b(FREE) == 0 and 1 <= self.b(0xD0BB) <= 4:
            self.stub('2CB4', self.stub('1CD6'))
        draw = self.stub('076D', 4)
        if draw == 1:
            self.leave_flip()
            self.stub('474B', 0x1E)
        elif draw == 2:
            self.setw(0xCF4D, s8(TABLE[s8(self.stub('0D3F'))]))
            self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))
            self.stub('474B', 0x1F)
        else:
            self.stub('4794')

    def r4DFF(self):
        if self.b(0xD074) == 0 and self.rec[0x13] != 0xD and self.stub('1FB6', *PTR) & 0xFF != 0:
            if self.stub('0000', self.rec[7]) & 0xFF != 0:
                self.r47F1()
            elif self.b(FREE) == 0 and self.b(TARGET) == 0 and self.b(ACTOR) != self.rec[7]:
                self.stub('4BE5')

    def r54E2(self):
        if self.b(0xD0BB) > 4:
            go = True
        else:
            go = self.b(SIDE_BYTES + s8(self.stub('1CD6'))) == 0xF and self.b(FREE) == 0
        if not go and self.stub('0273', self.w(0xD6E6), self.bank[0]) & 0xFF != 0:
            club = self.w(CLUBS + 2 * s8(self.stub('1CD6')))
            moved = self.stub('022B', self.bank[0])
            first = self.stub('17F9', club, moved, self.bank[0]) & 0xFF
            go = self.b(SIDE_BYTES + s8(self.stub('1CD6'))) + first == 0xF and self.b(FREE) == 0
        if go:
            self.stub('537C')
        elif self.b(0xD1CA) != 0 or self.b(0xD1C9) != 0:
            self.stub('53D7')
        elif self.b(0xD0BB) >= 3:       # D0BB is 4 at most here (above 4 `go` is set)
            first = self.stub('076D', 0x20)
            second = self.stub('076D', self.stub('1AE2', self.b(0xAA4 + self.b(0xD0BB)), DS, self.actor_record()))
            self.stub('537C' if (second & 0xFFFF) ^ 0x8000 <= (first & 0xFFFF) ^ 0x8000 else '53D7')
        else:
            self.stub('537C')
        self.setb(0xD0B7, 0)
        self.setb(0xD1C9, 0)

    def r55EF(self):
        if self.stub('0000', self.b(ACTOR)) & 0xFF != 0 or self.stub('0D1C', 3) & 0xFF == 0:
            self.stub('5A06')
        else:
            self.setb(0xD0BB, 0)
            self.setb(0xD1CA, 1)
            self.r54E2()

    def r5FAB(self):
        if self.stub('1F99', *PTR) & 0xFF == 0:
            return
        if self.b(0xD0B6) == 0:
            if self.rec[0x11] > 0:
                self.rec[0x11] -= 1
            else:
                self.setb(0xCF53, 0)
                self.stub('1DB7', 0x30)
                self.setb(0xD0B6, 1)
            return
        other = self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1)) + 1
        if abs(s8(self.b(RECORDS + 1 + RECORD_SIZE * other))) != 0x25:
            return
        # the listing sets the row's byte +6 (the row of word +0E in `DS:D7BA`) to 1 around the next two calls and puts it back: no stub sees it, the rows are the same after
        if self.stub('0D3F') & 0xFF != 0 and self.stub('215D', *PTR) & 0xFF != 0:
            self.stub('2CCD', 0x11, 4, *PTR)
        else:
            self.stub('24EB', *PTR)
        self.stub('1C7E', 5)

    def r79ED(self):
        self.stub('00D6', self.bank[2])

    def r7CD4(self):
        chance = self.stub('076D', 10) + 1
        self.stub('57E3', self.b(SLOTS + (1 if self.b(0xD0C5) > self.b(0xD0C4) else 0)) + chance, 3)
        self.setb(0xD0B8, 1)
        for i in range(1, 0x17):
            if self.stub('1E4E', DS, RECORDS + RECORD_SIZE * i) & 0xFF != 0:
                self.setb(RECORDS + RECORD_SIZE * i + 0x13, 6)
        self.stub('4F95')
        if self.b(0xD074) == 0:
            while True:
                self.stub('7A02')
                if not self.rets.get('1C1E'):
                    raise RuntimeError('the wait for a key never ended')       # the script is out of answers
                if self.stub('1C1E', 1) & 0xFF != 0:
                    break
        self.stub('022E')


def rule(name, regions, record, rows, bank, rets):
    m = Machine(regions, record, rows, bank, rets)
    getattr(m, 'r' + name)()
    return {'record': bytes(m.rec), 'rows': bytes(m.rows), 'regions': {lo: bytes(m.mem[lo + i] for i in range(size)) for lo, size in m.sizes.items()}, 'calls': m.calls}
