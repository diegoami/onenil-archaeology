"""T287: the rule of three routines of the match engine: the tick `0AB9:7A02`, one player's action `72BB` and the action of kind 0xB `60CA` (a model, checked against the routines' machine code).

`rule(name, args, regions, rows15, bank, rets, effects)` returns a dict: `value` (always None: none of the three leaves a value), `rows15` (the 15-byte rows `DS:D7BE` points at), `regions` (the
data segment's windows after the call), `calls`: the calls to the routines that are not part of the batch, `(stub name, arguments...)` in the order made. `rets` holds each stub's answers (the value in
AX, taken in turn; 0 when the list is out); `effects` the bytes a stub writes at its successive calls. `args` of `72BB` and `60CA` are the actor's offset (its segment is the data segment's).
"""
DS = 0x2864
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
RECORD_SIZE = 25
STEP = (255, 1)                        # DS:A338, A339: the step of a side (T265)
ACTOR = 0xD09F                         # the byte: the index of the player with the ball
BP_STANDALONE = {'7A02': 0xFFEC, '72BB': 0xFFE6, '60CA': 0xFFE6}      # the frame the harness gives each entry: the stack's top 0xFFF0, minus the arguments, the return and the saved BP
ARGS = {        # the routines outside the batch: the kind of each argument in the order pushed (w a word)
    '1ECC': 'ww', '7423': 'ww', '21D7': '', '1CD6': '', '1FB6': 'ww', '207F': 'www', '46D4': '', '4DFF': 'ww', '1CA1': 'ww', '79ED': '', '78B7': '', '0A16': 'ww',
    '448C': 'ww', '4613': 'ww', '561E': 'ww', '56EE': 'ww', '5728': 'ww', '4EAA': 'ww', '5BC2': 'ww', '5DA3': 'ww', '5CA1': 'ww', '5EB3': 'ww', '70D5': 'w', '1DE2': 'w',
    '6F6E': 'ww', '6E28': 'ww', '5FAB': 'w', '1E4E': 'ww', '1E9F': 'ww', '1F99': 'ww', '3977': 'ww', '0D3F': '',
}
KINDS = {5: '448C', 0xD: '4613', 1: '561E', 2: '56EE', 3: '5728', 6: '4EAA', 7: '5BC2', 8: '5DA3', 9: '5CA1', 0xA: '5EB3'}       # the byte +13 of the player's record: the routine that moves it
FRAME_72BB = 6 + 10                    # the locals of 72BB and the arguments, return and saved BP of a far call: the frame of a callee below it
FRAME_7A02 = 8 + 10


class Spin(Exception):
    pass


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, rows15, bank, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows15 = bytearray(rows15)
        self.bank = bytes(bank)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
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
        kinds = ARGS[name]
        self.calls.append((name,) + tuple(args[i] & 0xFFFF for i in range(len(kinds))))
        queue = self.effects.get(name)
        script = self.rets.get(name)
        value = script.pop(0) if script else 0
        if queue:
            for off, byte in queue.pop(0):
                self.setb(off, byte)
        return value & 0xFFFF

    def record(self, i):
        return (RECORDS + RECORD_SIZE * i) & 0xFFFF

    # ---------------------------------------------------------------- the routines

    def r60CA(self, p, bp):
        """The action of kind 0xB of the record at `p` (frame `bp`)."""
        a8, a9 = s8(self.b(0xD0A8)), s8(self.b(0xD0A9))
        actor = self.record(self.b(ACTOR))
        if self.b(p + 7) == self.b(ACTOR):
            self.stub('5FAB', bp)
            return
        run = True
        if self.stub('1E4E', DS, p) & 0xFF == 0:
            speed = s8(self.stub('1ECC', DS, actor) & 0xFF)
            product = a9 * speed                   # two signed bytes: it fits 16 bits, so the unsigned `mul`'s low word has its sign
            if product == abs(product) != 0 and abs(a9) - abs(a8) > 10:      # positive
                reach = self.stub('1E9F', DS, p) & 0xFF
                if 7 <= reach <= 0xB:
                    run = False
        if not run:
            if abs(a9) < 0x1A:
                b4 = 1 if a8 > 0 else -1
                b3 = s8(self.stub('1ECC', DS, actor) & 0xFF) if abs(a8) > 4 else 0
                b2 = int(a8 / 2) - 2 * b4
                b1 = a9 + 5 * s8(self.stub('1ECC', DS, actor) & 0xFF) - 2 * b3
            else:
                b4, b3 = 0, 1
                b2 = a8 + 3 * s8(STEP[1 if a8 < 0 else 0])
                t = -(a9 // abs(a9))                # the step byte A338[a9 < 0]: -1 for a positive a9, +1 for a negative one
                b1 = (int((abs(a9) - 26) / 2) + 0x1C) * t
            self.setb(p + 9, s8(b1) + b3 * ((self.stub('1E9F', DS, p) & 0xFF) - 7))
            self.setb(p + 8, s8(b2) + b4 * ((self.stub('1E9F', DS, p) & 0xFF) - 7))
            if self.stub('1F99', DS, p) & 0xFF != 0:
                self.setb(p + 0x13, 0)
            return
        self.stub('3977', DS, p)
        if self.stub('1E4E', DS, p) & 0xFF != 0:
            return
        while abs(s8(self.b(p + 9))) - abs(a9) < 4:
            add = self.stub('1ECC', DS, actor) & 0xFF
            if add == 0 and not self.rets.get('1ECC'):
                raise Spin()                    # the answers are out: every further one is 0 and the byte never moves
            self.setb(p + 9, self.b(p + 9) + add)
        if self.b(p + 8) == self.b(0xD0A8):
            self.setb(p + 8, self.b(p + 8) + STEP[s8(self.stub('0D3F') & 0xFF)])

    def r72BB(self, p, bp):
        """One player's action: the routine its kind (the byte +13) names, then the counters."""
        row = 15 * self.w(p + 0xE) & 0xFFFF
        kind = self.b(p + 0x13)
        if kind in KINDS:
            self.stub(KINDS[kind], DS, p)
        elif kind == 0xB:
            self.r60CA(p, bp - FRAME_72BB)
        self.stub('70D5', bp)
        self.setw(p + 0x17, self.w(p + 0x17) + (1 if self.b(p + 0x10) < 5 else 0))
        if self.b(0xCF53) != 0 and self.b(p + 7) == self.b(0xD0A0) and self.stub('1FB6', DS, p) & 0xFF != 0 and self.b(p + 0x13) != 0xC:
            saved = self.b(0xCF54)
            if self.b(ACTOR) != self.b(0xD0A0) and self.b(0xCF54) == 0:
                self.stub('1DE2', 0x19)
            self.stub('6F6E', DS, p)
            self.setb(0xCF54, saved)
        self.stub('6E28', DS, p)
        if self.b(0xD0B8) != 0 and 5 * self.b(0x0D28) < self.w(p + 0x17):
            if s8(self.rows15[row + 8]) > 1:
                self.rows15[row + 8] = (self.rows15[row + 8] - 1) & 0xFF
            self.setw(p + 0x17, 0)

    def r7A02(self, bp):
        """The tick: for each of the 22 players in turn (while the play goes on) the move of the one with the ball, then the player the order names."""
        i = 1
        while True:
            if self.b(0xCF53) != 0:
                self.chosen(i, bp)
            self.tail(i, bp)
            if self.b(0xD074) != 0:
                return
            if i == 0x16:
                if self.w(0xD0BE) > 0:
                    self.setw(0xD0BE, self.w(0xD0BE) - 2)
                return
            i += 1

    def chosen(self, i, bp):
        """The step of the loop 7A10 to 7B0E for the player `i`: what is done before the tail."""
        sel = 0
        if self.b(0xCF54) != 0 and not 1 <= self.b(0xD0BB) <= 4:
            sel = 1
        if self.b(0x0B2D + sel * 0x16 + i) > self.w(0xCF51):
            return
        if self.b(0xCF47) != 0:
            first = self.stub('1ECC', DS, 0xCD08) & 0xFF
            same = 1 if STEP[1 if self.b(0xCF47) < 0x80 else 0] == first else 0
            self.setw(0xD1C4 + 2 * same, self.w(0xD1C4 + 2 * same) + 1)
        self.stub('7423', DS, 0xCF46)
        self.stub('21D7')
        slot = 1 if self.stub('1CD6') & 0xFF == 0 else 0
        rec = (RECORDS + 0x19 * (self.b(0x0D56 + slot) + 1)) & 0xFFFF
        if 1 <= self.b(0xD0BB) <= 4 and self.stub('1FB6', DS, rec) & 0xFF == 0:
            if self.b(rec) != self.b(0xCF46) or self.stub('207F', self.w(0xCF46), DS, rec) & 0xFF != 0:
                self.r72BB(rec, bp - FRAME_7A02)
        if self.stub('46D4') & 0xFF != 0:
            return
        for j in range(1, 0x17):
            if self.b(0xCF53) != 0:
                self.stub('4DFF', DS, (RECORDS + 0x19 * j) & 0xFFFF)

    def tail(self, i, bp):
        player = self.b(0x0B17 + i)
        rec = (RECORDS + 0x19 * player) & 0xFFFF
        if self.stub('1CA1', DS, rec) & 0xFF == 0:
            self.r72BB(rec, bp - FRAME_7A02)
        if self.b(0x0B17 + i) == self.b(ACTOR):
            self.stub('21D7')
        self.stub('79ED')
        self.stub('0A16', DS, 0xCF46)
        self.stub('78B7')


def rule(name, args=(), regions=None, rows15=b'', bank=b'', rets=None, effects=None):
    m = Machine(regions or {}, rows15, bank, rets or {}, effects or {})
    try:
        if name == '7A02':
            m.r7A02(BP_STANDALONE['7A02'])
        elif name == '72BB':
            m.r72BB(args[1], BP_STANDALONE['72BB'])
        else:
            m.r60CA(args[1], BP_STANDALONE['60CA'])
    except Spin:
        return {'error': 'spin'}
    return {'value': None, 'rows15': bytes(m.rows15), 'calls': m.calls,
            'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
