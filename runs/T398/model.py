"""T398: the rule of the bid screen's price path `01EF:0B1F(player)` (a model, checked against the routines' machine code).

`rule(player, regions, tables, rets, effects)` returns a dict: `price` (the club's asking price, the 32-bit word the screen keeps at `[bp - 4 ... bp - 2]`), `bid` (the default bid at `[bp - 8 ... bp - 6]`),
`calls` (the calls to the routines that are not part of the batch, `(stub name, the words it pops in the order pushed)`) and `regions`. `tables` {segment: bytes} are the harness's 8-byte rows, 15-byte rows,
62-byte club rows and record; `rets` the answers of the draw `232A:076D` (the value in AX, taken in turn) and the other stubs.

The rule, for the player `p` (his 8-byte row `r8`, 15-byte row `r15`) and the club `c` := `DS:[DCB9 + the record byte +4]` (the human club):
    place(c) := 0xB1 - (club row byte +0x33) + 0x10 - (the club row byte +0x36, or when it is 0 the byte +5 of the 8-byte row of the club row's word +0)       [265B]
    price0(p)  [485D]  := W[min(0x100, E * S / 16)] * 1000, with E := 0x10 (or max(0x10 - (r8[1] - T), 0) when T < r8[1]), T := DS:[1284 + (r8[7] == 0)],
                          S := max(0, r8[4] + sext(DS:[1274 + sext(the club row's byte -7 of r8[0])])) + (r15 word +2) / 10 when r8[7] != 0 and r8[1] <= r8[2] + 2,  W := the words at DS:9828
    draw(p)    [49D7]  := clamp(r8[4] - random(6) + random(6), 4, 0xFF)   (the first draw is added, the second subtracted)
    price(p, c) [070C] := price0 with r8[4] := draw(min(0xFF, (2 r8[4] - 0x50 - place(c)) & 0xFFFF))
    ask(p, c)          := price(p, c) when r8[4] - 0x50 >= place(c) (signed), else price0 with r8[4] := draw(r8[4])   [01EF:0B5D, jge 0B91]
    price scaled [342F]:= ask * 4 / 3 (signed 32-bit division) when r15 byte +0xD is 0
    default bid        := price0(p) with r8[4] unchanged (485D)
"""
DS = 0x2864
ROWS8_SEG, ROWS15_SEG, CLUBS_SEG, REC_SEG = 0x3A00, 0x3C00, 0x3E00, 0x4000
POPS = {'076D': 1, '95B3': 1, '052F': 4, '101E': 4, '0A12': 5, '099B': 0}      # the routines outside the batch the price path calls: the number of words each pops


class Machine:
    def __init__(self, regions, tables, rets, effects):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.rows8 = bytearray(tables.get(ROWS8_SEG, b''))
        self.rows15 = bytes(tables.get(ROWS15_SEG, b''))
        self.clubs = bytes(tables.get(CLUBS_SEG, b''))
        self.rec = bytes(tables.get(REC_SEG, b''))
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
        self.calls = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def stub(self, name, *words):
        assert len(words) == POPS[name]
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words))
        queue = self.effects.get(name)
        if queue:
            for off, byte in queue.pop(0):
                self.mem[off] = byte

    def answer(self, name):
        """The next scripted answer of a routine (0 when its list is out)."""
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    @staticmethod
    def signed(value, bits):
        return value - (value >> (bits - 1) & 1) * (1 << bits)

    # ---------------------------------------------------------------- the routines

    def place(self, club):
        """`265B(club)`: the club's place as a word."""
        row = 62 * club - 0x3E
        kept = self.clubs[row + 0x36]
        if kept == 0:
            kept = self.rows8[(self.clubs[row] | self.clubs[row + 1] << 8) * 8 + 5]
        return 0xB1 - self.clubs[row + 0x33] + 0x10 - kept & 0xFFFF

    def draw(self, level):
        """`49D7`: the level moved by two draws of 6, kept in 4 ... 0xFF."""
        self.stub('076D', 6)
        first = self.answer('076D')
        self.stub('076D', 6)
        second = self.answer('076D')
        return min(max(level - second + first, 4), 0xFF)

    def price0(self, player):
        """`485D(player)`: the price from the player's row as it stands."""
        def r8(k):
            return self.rows8[8 * player + k]
        low = self.b(0x1284 + (r8(7) == 0))
        wish = min(0x10, max(0x10 - (r8(1) - low), 0))
        row = 62 * r8(0)
        score = max(r8(4) + self.signed(self.b(0x1274 + self.signed(self.clubs[row - 7], 8)), 8), 0)
        if r8(7) != 0 and r8(1) <= r8(2) + 2:
            score += (self.rows15[15 * player + 2] | self.rows15[15 * player + 3] << 8) // 10
        index = min(0x100, wish * score // 16)
        return self.w(0x9828 + 2 * index) * 1000 & 0xFFFFFFFF

    def level(self, player, value):
        """The row's byte +4 set to `value` for the call of `485D` that follows."""
        self.rows8[8 * player + 4] = value

    # ---------------------------------------------------------------- 01EF:0B1F

    def r0B1F(self, player):
        club = self.b(0xDCB9 + self.rec[4])
        mine = self.place(club)
        original = self.rows8[8 * player + 4]
        gap = self.signed(original - 0x50 & 0xFFFF, 16) - self.signed(mine, 16)
        self.level(player, self.draw(min(0xFF, original + max(gap, 0))))      # 070C when the gap is not negative (it raises the level by the gap before the draw), else the draw alone
        price = self.price0(player)
        self.level(player, original)
        if self.rows15[15 * player + 0xD] == 0:
            price = price * 4 // 3                          # the price is below 2^27: the signed 32-bit product and quotient are plain
        bid = self.price0(player)
        self.mem[0x9A2A] = 0
        self.stub('95B3', player)
        for text in (0x145E, 0x1862, 0x1746):
            self.stub('052F', DS, text, DS, 0xDD5C)
        self.mem[0xDD64], self.mem[0xDD65] = 0x70, 0
        self.stub('101E', bid >> 16, bid & 0xFFFF, 0xC, 0x4C)
        self.stub('0A12', self.w(0xDD5E), self.w(0xDD5C), self.w(0xDD5A), self.w(0xDD58), 0xFA0)
        self.stub('099B')
        return price, bid


def rule(player, regions, tables, rets, effects):
    m = Machine(regions, tables, rets, effects)
    price, bid = m.r0B1F(player)
    return {'price': price, 'bid': bid, 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
