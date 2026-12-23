"""T487: the rule of the season's six-entry list routines `06E8:1BB4`, `1BEE`, `1C24`, `1C86` and the week count `2593` in plain Python (no machine code).

The state: `game` (the game record from its offset in the harness's segment; the six entries are bytes 9 ... 14, the targets bytes 0x13 ... 0x18), `recs` (62-byte club records, club `c` at `62 (c - 1)`; byte 0x37 is the level), `calendar`, `ds` ({address: bytes}: the list `DS:D7D5 + position`),
`frame` ({absolute stack offset: bytes}: the saved entries `frame - 10 ... frame - 5` that `1BEE` and `1C24` read) and `fill` (the stack's leftover byte).
"""


class Run:
    def __init__(self, state):
        self.game = bytearray(state['game'])
        self.recs = state['recs']
        self.cal = state['calendar']
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.stack = {}
        for a, raw in state.get('frame', {}).items():
            for k, b in enumerate(raw):
                self.stack[a + k] = b
        self.fill = state['fill']

    def sb(self, off):
        return self.stack.get(off, self.fill)

    def level(self, club):
        return self.recs[62 * club - 7] if club else 0


def any_left(r):
    """1BB4: is one of the six entries (bytes 9 ... 14) non-zero"""
    return int(any(r.game[8 + i] for i in range(1, 7)))


def among(r, frame, value):
    """1BEE(frame, value): is `value` one of the six bytes `frame - 10 ... frame - 5` (a byte against a word)"""
    return int(any(r.sb(frame + i - 0xB) == value for i in range(1, 7)))


def targets(r, frame):
    """1C24: each non-zero entry i gets, in turn, the position `t` counted down from 16 whose club is not among the saved entries; the target is stored at byte 0x12 + i"""
    t = 0x10
    for i in range(1, 7):
        if r.game[8 + i]:
            while among(r, frame, r.ds[0xD7D5 + t]):
                t -= 1
            r.game[0x12 + i] = t & 0xFF
            t -= 1


def moves(r, frame):
    """1C86: the six entries are saved at `frame - 10`; the six target bytes are cleared; an entry whose club's level (record byte +0x37) is 0 is dropped; for the odd places 1, 3, 5 an empty entry exchanges with the next one; then, if an entry is left, `1C24`"""
    for i in range(6):
        r.game[0x13 + i] = 0
    for i in range(6):
        r.stack[frame - 0xA + i] = r.game[9 + i]
    for i in range(1, 7):
        if r.level(r.game[8 + i]) == 0:
            r.game[8 + i] = 0
    for i in (1, 3, 5):
        if r.game[8 + i] == 0:
            r.game[8 + i], r.game[9 + i] = r.game[9 + i], r.game[8 + i]
    if any_left(r):
        targets(r, frame)


def weeks(r, club, kind):
    """2593(club, kind): the number of weeks 1 ... 0x3A in which the club's calendar entry has this kind and a non-zero opponent"""
    n = 0
    for w in range(1, 0x3B):
        at = club * 0xAE + w * 3 - 0xB1
        if r.cal[at] == kind & 0xFF and r.cal[at + 1] != 0:
            n += 1
    return n
