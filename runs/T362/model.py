"""T362: the rule of the menu `0AB9:B6BD(club, mode)` (a model, checked against the routine's machine code).

`rule(args, regions, record, clubs, rets, effects)` returns a dict: `value` (the routine's AX), `regions` (the data segment's windows after the call) and `calls`: the calls to the routines that are not
part of the batch, `(stub name, the words it pops in the order pushed)` in the order made. `args` are the words pushed (`[club, mode]`: the club is the first, at `[bp + 6]`), `record` / `clubs` the tables
`DS:D7D2` / `D7C2` point at, `rets` each stub's answers (the value in AX, taken in turn; 0 when the list is out), `effects` the bytes a stub writes at its successive calls (`(space, offset, byte)`:
the key reader leaves the key in `DS:DE88`, the menu the selection at `SS:bp - 4`).
"""
DS = 0x2864
SS = 0x9000
CS = 0x0AB9
SELECTION = 0xFFE4          # [bp - 4]: the harness's frame pointer 0xFFE8 (the stack's top 0xFFF0, two arguments, the return, the saved BP) minus 4
SCREEN = 0xDD5C             # DS:DD5C, the far pointer to the screen's buffer
POPS = {        # the routines outside the batch: the kind of each word they pop in the order pushed (w a word, b a byte pushed from AL: its low byte)
    '0A12': 'wwwww', '13B8': 'b', '1455': 'bww', '4F89': 'w', '577F': 'bw', '052F': 'wwww', '0EE3': 'www', '1FF1': 'www', '95B3': 'w', '0203': 'www', '041B': 'wwwwwww', '039D': 'wwwwww',
    '19A6': 'w', '0C58': '', '099B': '', '1986': 'b', '0EC4': 'www',
}


class Machine:
    def __init__(self, args, regions, record, clubs, rets, effects):
        self.club, self.mode = args[0] & 0xFF, args[1] & 0xFF
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.record, self.clubs = bytes(record), bytes(clubs)
        self.rets = {k: list(v) for k, v in rets.items()}
        self.effects = {k: [list(e) for e in v] for k, v in effects.items()}
        self.calls = []
        self.flags = []

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def stub(self, name, *words):
        assert len(words) == len(POPS[name])
        self.flags.append(self.b(0x9A2A))               # the byte DS:9A2A the callee would see
        self.calls.append((name,) + tuple(x & 0xFF if k == 'b' else x & 0xFFFF for x, k in zip(words, POPS[name])))
        script = self.rets.get(name)
        value = script.pop(0) if script else 0
        queue = self.effects.get(name)
        if queue:
            for space, off, byte in queue.pop(0):
                if space == 'ss':
                    assert off == SELECTION
                    self.selection = byte
                else:
                    self.setb(off, byte)
        return value

    def team_word(self, i):
        """The word `i` (1 ...) of the club's row (the table `DS:D7C2` points at: 62 bytes a row)."""
        at = 62 * self.w(0xD6E4 + 2 * self.club) + 2 * i - 0x40 & 0xFFFF
        return self.clubs[at] | self.clubs[at + 1] << 8

    def cell(self):
        return self.w(0xCF5C + 10 * self.club + 2 * self.mode)

    def refresh(self):
        """The two ways the routine fills the word `DS:CF5E + 10 club` or the cell (mode 1: 13B8, else 1455)."""
        if self.mode == 1:
            self.setw(0xCF5E + 10 * self.club, self.stub('13B8', self.club))
        else:
            self.stub('1455', self.club, self.b(0x9F6 + self.mode), self.mode)

    def screen_pointers(self, first, second):
        self.stub('0A12', self.w(first + 2), self.w(first), self.w(second + 2), self.w(second), 0xFA0)

    # ---------------------------------------------------------------- the routine

    def rB6BD(self):
        if self.record[0xF6] != 0:
            self.refresh()
            return self.cell()
        self.screen_pointers(0xDD58, 0xDD60)
        saved = self.b(0x9A2A)
        self.setb(0x9A2A, self.mode != 1)
        if self.mode == 1 and (self.stub('4F89', self.cell()) & 0xFF != 0 or self.stub('577F', self.club, 1) > 0xB):
            self.setw(0xCF5E + 10 * self.club, self.stub('13B8', self.club))
        if self.stub('4F89', self.cell()) & 0xFF != 0 or self.stub('577F', self.club, self.mode) > 0xB:
            self.stub('1455', self.club, self.b(0x9F6 + self.mode), self.mode)
        self.selection = 0
        for i in range(1, 0xC):
            if self.cell() == self.team_word(i) and self.stub('4F89', self.team_word(i)) & 0xFF == 0:
                self.selection = i
        if self.selection != 0:
            target = self.team_word(self.selection)
        else:
            target = 0
            self.selection = 1
        while True:
            self.setb(0xDE88, 0)
            for text in (0x22BE, 0x6370, 0x25B2) + (0x23A4,) * (self.mode != 1):
                self.stub('052F', DS, text, DS, SCREEN)
            self.stub('0EE3', self.w(0xD6E4 + 2 * self.club), 0x17, 0x3C)
            for i in range(1, 0xC):
                self.stub('1FF1', self.team_word(i), i + 1, 0x3C)
            self.stub('95B3', self.team_word(self.selection))
            self.stub('0203', self.selection + 1, 0x3B, 0xE)
            self.stub('041B', 3, DS, self.mode * 0xB + 0xC6B, 0x19, 0xB, DS, SCREEN)
            if self.mode == 1:
                self.stub('039D', CS, 0xB6B5, 0x19, 0x13, DS, SCREEN)
            self.stub('039D', DS, self.mode * 0xB + 0xC6B, 0x14, 0x3E, DS, SCREEN)
            self.screen_pointers(SCREEN, 0xDD58)
            self.stub('19A6', 0xA)
            if self.stub('0C58') & 0xFF == 0:
                done = True
            else:
                self.stub('099B')
                done = self.b(0xDE88) in (1, 2)
            if self.b(0xDE88) == 0xD:
                self.setb(0x9A2A, self.b(0x9A2A) == 0)
            elif self.b(0xDE88) == 0x20 and self.mode != 1:
                self.screen_pointers(0xDD60, 0xDD58)
                self.stub('052F', DS, 0x4EDA, DS, 0xDD58)
                self.stub('099B')
            elif self.stub('1986', self.b(0xDE88)) & 0xFF == 0x43:
                self.refresh()
                target = self.cell()
                done = True
            elif self.b(0xDE88) == 2 and self.stub('4F89', self.team_word(self.selection)) & 0xFF == 0:
                target = self.team_word(self.selection)
                done = True
            self.stub('0EC4', SS, SELECTION, 0xB)
            if done:
                break
        self.screen_pointers(0xDD60, 0xDD58)
        self.setb(0x9A2A, saved)
        return target


def rule(args, regions, record, clubs, rets, effects):
    m = Machine(args, regions, record, clubs, rets, effects)
    value = m.rB6BD()
    return {'value': value, 'calls': m.calls, 'flags': m.flags, 'regions': {lo: bytes(m.mem[lo + i] for i in range(n)) for lo, n in m.sizes.items()}}
