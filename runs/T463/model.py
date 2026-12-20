"""T463: the rule of the matchday's random events (`0AB9:973E`, `97E6`, `9804`, `9840`) and of the swap of a starter (`9A67`) in plain Python (no machine code).

The state is the bytes the machine code reads: `ds` ({address: bytes}: the level starts `0BEF`, the club list `D7D5`, the group table `D076`), `clubs` (62-byte records), `p8`, `p15` ({player: record}), `calendar` (174 bytes a club,
3 a week), `game` (the week is its byte 0) and the caller's frame words `frame` ({offset: value}). Reads outside an array return 0 (the machine's memory is zero there); offsets wrap at 16 bits as the code's `add di` does.
"""

class Ctx:
    def __init__(self, state, values):
        self.bases = state['bases']                  # each array's offset in its segment (the harness's)
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.clubs = bytearray(state['clubs'])
        self.calendar = bytes(state['calendar'])
        self.game = bytes(state['game'])
        self.p8 = bytearray(state['p8'])
        self.p15 = bytearray(state['p15'])
        self.frame = dict(state['frame'])
        self.v = {k: list(x) for k, x in values.items()}
        self.events = []

    def ask(self, name, *words):
        self.events.append((name, tuple(w & 0xFFFF for w in words)))
        return self.v[name].pop(0) & 0xFFFF

    def get(self, arr, name, off):
        i = ((self.bases[name] + off) & 0xFFFF) - self.bases[name]
        return arr[i] if 0 <= i < len(arr) else 0

    def put(self, arr, name, off, v):
        i = ((self.bases[name] + off) & 0xFFFF) - self.bases[name]
        if 0 <= i < len(arr):
            arr[i] = v & 0xFF

    def word(self, arr, name, off):
        return self.get(arr, name, off) | self.get(arr, name, off + 1) << 8

    def put_word(self, arr, name, off, v):
        self.put(arr, name, off, v)
        self.put(arr, name, off + 1, v >> 8)

    def fw(self, off):
        return self.frame[off]


def victim(x, frame):
    """973E: the club `DS:0BEF[level] + random(16)` of the list `DS:D7D5`, not the human's, whose opponent of the week is not the human's; then the squad word `random(10) + 1` of its record."""
    x.frame[frame - 6] = 0
    level = x.fw(frame - 2)
    r = x.ask('random', 16)
    club = x.ds[(0x0BEF + level) & 0xFFFF] + r & 0xFFFF
    club = x.ds[(0xD7D5 + club) & 0xFFFF]
    if not x.ask('human', club) & 0xFF:
        week = x.get(x.game, 'game', 0)
        opp = x.get(x.calendar, 'calendar', (club * 0xAE + week * 3 - 0xB0) & 0xFFFF)
        if not x.ask('opponent', opp, club) & 0xFF:
            r = x.ask('random', 10)
            x.frame[frame - 6] = x.word(x.clubs, 'clubs', (club * 62 + 2 * (r + 1) - 0x40) & 0xFFFF)
    return int(x.frame[frame - 6] != 0)


def injury(x, frame):
    """97E6"""
    if victim(x, frame):
        x.ask('injury', x.frame[frame - 6])


def card(x, frame, n):
    """9804(n)"""
    if victim(x, frame):
        v = x.frame[frame - 6]
        at = (v * 15 + 0xB) & 0xFFFF
        x.put(x.p15, 'p15', at, x.get(x.p15, 'p15', at) | (1 << ((n - 1) & 15)))
        x.ask('card', v)


def round_of_events(x, frame):
    """9840: for each of the five levels, four rounds: a booking; in the first an injury roll; in the first two a sending-off."""
    for level in range(1, 6):
        for j in range(1, 5):
            x.frame[frame - 2] = level
            card(x, frame, 5)
            if j == 1:
                injury(x, frame)
            if j < 3:
                card(x, frame, 6)


def swap(x, frame, i):
    """9A67(frame, i): `r = [frame - 2]` is the reserve's slot, `i` the starter's: the reserve's group entry `DS:D076` is cleared, the two squad words swap, the new starter plays the old starter's position, the old starter plays his own group
    again and is registered as a reserve (`0AB9:99C4(frame, r)`)."""
    club = x.fw(frame + 4)
    base = club * 62 - 62
    r = x.fw(frame - 2)

    def slot(k):
        return base + 2 * k - 2
    word_r = x.word(x.clubs, 'clubs', slot(r))
    group = x.get(x.p8, 'p8', 8 * word_r + 7)
    x.ds[(0xD076 + group) & 0xFFFF] = 0
    a, b = x.word(x.clubs, 'clubs', slot(r)), x.word(x.clubs, 'clubs', slot(i))
    x.put_word(x.clubs, 'clubs', slot(r), b)
    x.put_word(x.clubs, 'clubs', slot(i), a)
    old_starter, new_starter = b, a
    pos = x.get(x.p8, 'p8', 8 * old_starter + 6)
    x.put(x.p8, 'p8', 8 * new_starter + 6, pos)
    x.put(x.p8, 'p8', 8 * old_starter + 6, x.get(x.p8, 'p8', 8 * old_starter + 7))
    x.events.append(('best', (frame, r)))


def run(kind, state, values, args=()):
    x = Ctx(state, values)
    frame = 0x2000
    if kind == 'victim':
        ret = victim(x, frame)
    elif kind == 'injury':
        injury(x, frame)
        ret = None
    elif kind == 'card':
        card(x, frame, args[0])
        ret = None
    elif kind == 'round':
        round_of_events(x, frame)
        ret = None
    else:
        swap(x, frame, args[0])
        ret = None
    return ret, x
