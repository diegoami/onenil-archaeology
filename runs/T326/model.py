"""T326: the rule of three routines of the match engine that draw from the random stream and that no finding reads: `0AB9:19CA`, `A34D` and `86E9` (a model, checked against the routines' machine code).

`rule(name, args, regions, clubs, bank, rets)` returns a dict: `value` (None), `clubs` (the 62-byte club rows `DS:D7C2` points at), `store` (the 16 bytes `DS:DE84` points at: the word `19CA` stores),
`regions` (the data segment's windows after the call), `calls`: the calls to the routines that are not part of the batch, `(stub name, arguments...)` in the order made. `rets` holds each stub's
answers (the value in AX, taken in turn; 0 when the list is out).
"""
DS = 0x2864
RECORDS = 0xCCEF                       # DS:CCEF + 25 i: the scene's records (T265)
CLUBS = 0xD6E4                         # the club of side s: the word at D6E4 + 2 s
ARGS = {        # the routines outside the batch: the kind of each argument in the order pushed (w a word, b a byte pushed from AL whose high byte is stale)
    '076D': 'w', '0222': 'wwww', '0D3F': '', '09E9': 'ww', '0987': 'ww', '8663': 'www', '0E7A': 'w', '164F': '', 'A23C': 'b', '0C23': 'wb',
}


def s8(v):
    return ((v + 128) & 0xFF) - 128


class Machine:
    def __init__(self, regions, clubs, bank, rets):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.clubs, self.bank = bytearray(clubs), bytes(bank)
        self.store = bytearray(b'\0\0')                   # the word 19CA stores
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
        kinds = ARGS[name]
        self.calls.append((name,) + tuple(args[i] & 0xFF if kind == 'b' else args[i] & 0xFFFF for i, kind in enumerate(kinds)))
        script = self.rets.get(name)
        return (script.pop(0) if script else 0) & 0xFFFF

    # ---------------------------------------------------------------- the routines

    def r19CA(self):
        """The bank's two bytes make a word, stored; 255 draws of 0 ... 15, less 1, fill the bytes DS:CF72 ... D070; D072 := D6E6."""
        word = self.bank[0] + self.bank[1] * 0x3A                    # at most 0x39E8 + 0xFF: it fits 16 bits
        self.store[0], self.store[1] = word & 0xFF, word >> 8 & 0xFF
        for i in range(1, 0x100):
            self.setb(0xCF71 + i, self.stub('076D', 0x10) - 1)
        self.setw(0xD072, self.w(0xD6E6))

    def bit(self, at, n, op):
        """The library's bit routine: bit n - 1 of the byte (the draws are 0 ... 5: a draw of 0 leaves the byte as it is)."""
        if n >= 1:
            self.clubs[at] = self.clubs[at] & ~(1 << n - 1) & 0xFF if op else self.clubs[at] | 1 << n - 1

    def rA34D(self, args):
        """The club of the side `args[1]`: three draws of 0 ... 5 set (`args[0]` non-zero) or clear the bits they name of the byte +0x39 of its row; the byte goes to `1998:0C23`."""
        side = s8(args[1])
        club = self.w(CLUBS + 2 * side)
        at = (62 * club - 62 & 0xFFFF) + 0x39
        self.stub('A23C', args[1])
        for _ in range(3):
            self.bit(at, self.stub('076D', 6), args[0] & 0xFF == 0)
        self.stub('0C23', club, self.clubs[at])

    def r86E9(self):
        """The match's state at its start."""
        self.setw(0xD0C0, self.w(0xDCC0) + 0x17)
        self.setw(0xD0C2, self.w(0xDCC2))
        self.setw(0x0380, 0)
        for target, size, fill in ((0xA530, 0x27D8, 0xFF), (0xD0D2, 0x14, 0), (0xD0E6, 0x42, 0), (0xD1C0, 4, 0), (0xD1C4, 4, 0)):
            self.stub('0222', DS, target, size, fill)
        self.setb(0xD0AD, self.stub('0D3F'))
        for a in (0xD0A0, 0xD0A1, 0xD1C8, 0xD1CA):
            self.setb(a, 0)
        self.stub('09E9', DS, 0xCF46)
        self.stub('0987', DS, 0xCF3C)
        self.stub('0987', DS, 0xCF56)
        for i in range(1, 0x17):
            self.stub('8663', i, DS, RECORDS + 0x19 * i)
        self.setb(0x0D18, 0)
        self.setb(0xD0B9, 0)
        self.setb(0xD0BA, 1)
        self.setb(0xDD56, 0)
        self.setw(0xD0AE, 0x5B)
        self.setb(0xD0AC, 0x2D)
        for k in (0, 1):
            self.setb(0xD128 + k, 0)
            self.stub('0987', DS, 0xCF2E + 7 * k)
            self.setb(0xD6E0 + k, self.b(0x0D58 + s8(self.b(0xD6DD))))
            self.setb(0xD6DE + k, 0)
            own = self.w(CLUBS + 2 * k)
            if self.stub('0E7A', own) & 0xFF != 0 or self.clubs[62 * own - 7] != 0:
                value = 1
            elif self.stub('0E7A', own) & 0xFF != 0:
                value = 0
            else:
                value = 0 if self.stub('0E7A', self.w(CLUBS + 2 * (1 if k == 0 else 0))) & 0xFF != 0 else 1
            self.setb(0xD1CE + k, value)
        self.stub('164F')
        self.setb(0xD6E2, 0)
        for a in (0xD0B0, 0xD0B2, 0xD0B4):
            self.setw(a, 0)
        for a in (0xD0B8, 0xD0B7, 0xD0BB, 0xD0BC):
            self.setb(a, 0)
        self.setw(0xD0BE, 0x64)
        self.setb(0xD1CB, 1 if self.stub('0E7A', self.w(0xD6E6)) & 0xFF != 0 or self.stub('0E7A', self.w(0xD6E4)) & 0xFF != 0 else 0)


def rule(name, args, regions, clubs, bank, rets):
    m = Machine(regions, clubs, bank, rets)
    {'19CA': lambda: m.r19CA(), 'A34D': lambda: m.rA34D(args), '86E9': lambda: m.r86E9()}[name]()
    return {'value': None, 'clubs': bytes(m.clubs), 'store': bytes(m.store), 'calls': m.calls, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
