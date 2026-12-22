"""T479: the rule of the domestic cups' round draw `06E8:0AD1`, the second-leg week `102E`, the table lookup `106A` and the survivors' collection `1081` in plain Python (no machine code).

The callees that are stubs in the machine-code run are events `(name, words)` (the words, top of the stack first) with their scripted answers. The state: `ds` ({address: bytes}; the stub `screen` also reports `DS:02D6`), `game` and `calendar` (the arrays, from the harness's offsets `bases`),
`fill` (the byte the stack holds before a routine writes it), `frame` ({offset from `FRAME`: bytes}, `1081`'s caller's frame words).
"""
BP_ROUND = 0xFFE6        # 0AD1's bp in the harness (far call, two words)
FRAME = 0x2000


class Run:
    def __init__(self, state, values):
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.game = bytearray(state['game'])
        self.cal = state['calendar']
        self.base = state['bases']
        self.fill = state['fill']
        self.frame = {}
        for a, raw in state.get('frame', {}).items():
            for k, b in enumerate(raw):
                self.frame[a + k] = b
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []

    def call(self, name, *words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        fx = self.v[name].pop(0) if self.v.get(name) else {}
        return fx.get('ax')

    def fw(self, off):
        return self.frame.get(off, self.fill) | self.frame.get(off + 1, self.fill) << 8

    def cal_byte(self, club, week, k):
        i = club * 0xAE + week * 3 - 0xB1 + k
        return self.cal[i] if i >= 0 else 0


def second_leg(week, fill):
    """102E"""
    return {0x14: 0x16, 0x1B: 0x21, 0x27: 0x2B, 0x30: 0x35}.get(week, fill | fill << 8)


def table(r, key):
    """106A"""
    return r.ds[(key + 0x2FC) & 0xFFFF]


def survivors(r, count, week, second):
    """1081(count, week, second): the clubs whose row of the week names a match of the frame's kind and an opponent, and which `1B55:1ADA` accepts, are listed at `DS:D4FB + n`; then each listed club (up to the *given* count) is paid
    through `1B55:4B1C(club, 4)`, and for a count of 2 the first two listed clubs are copied into the game record."""
    kind = r.fw(FRAME + 6) & 0xFF
    r.frame[FRAME - 2], r.frame[FRAME - 1] = count & 0xFF, count >> 8
    n = 0
    for i in range(1, 0xB1):
        club = r.ds[0xD7D5 + i]
        if r.cal_byte(club, week, 1) != 0 and r.cal_byte(club, week, 0) == kind:
            if r.call('f1ada', second, week, club) & 0xFF:
                n += 1
                r.ds[0xD4FB + n] = club
    for k in range(1, r.fw(FRAME - 2) + 1):
        r.call('f4b1c', 4, r.ds[0xD4FB + k])
    if r.fw(FRAME - 2) == 2:
        at = 0xB if kind == 7 else 0xD
        r.game[at] = r.ds[0xD4FC]
        r.game[at + 1] = r.ds[0xD4FD]


def draw_round(r, rw, kind):
    """0AD1(rw, kind): the pairing of the round (`0926` for the first round of a cup, else `0A44(…)` with the previous round's week and the club count), the draw `08A3`, then for the later rounds the screens and the human managers' pages"""
    bp = BP_ROUND
    if kind == 3:
        steps = {8: ('round',), 0xE: ('pair', 8, 0x20), 0x12: ('pair', 0xE, 0x10), 0x19: ('pair', 0x12, 8), 0x1F: ('pair', 0x19, 4), 0x25: ('pair', 0x1F, 2)}
    elif kind == 4:
        steps = {0x17: ('round',), 0x1D: ('pair', 0x17, 0x20), 0x23: ('pair', 0x1D, 0x10), 0x29: ('pair', 0x23, 8), 0x2E: ('pair', 0x29, 4), 0x33: ('pair', 0x2E, 2)}
    else:
        steps = {}
    if rw in steps:
        s = steps[rw]
        if s[0] == 'round':
            r.call('round', bp)
        else:
            r.call('pair', bp, s[1], s[2])
    r.call('draw', 1, kind, rw, r.fill | r.fill << 8)
    if rw in (8, 0x17):
        return
    r.ds[0x2D6] = 1
    r.call('screen', 1, kind, r.ds[0x2D6])
    r.ds[0x2D6] = 0
    if rw in (0xE, 0x12, 0x19, 0x1D, 0x23, 0x29):
        r.call('f3d6d', rw)
    n = r.game[3]
    for i in range(1, n + 1):
        r.call('f34b1', kind, rw, i)
