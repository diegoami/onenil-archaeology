"""T491: the rule of the season's end-of-year list moves `06E8:27AA`, `2836`, `28E5`, `2956`, `29E7` and `2A76` in plain Python (no machine code).

The state: `ds` ({address: bytes}: the list `DS:D7D5 + position`, its copy `DS:D4FB + position`, the boundaries `DS:02D7 + j`, the adjustments `DS:0360`, the home country `DS:DCD8`), `game` (the entries are bytes 9 ... 14, the targets 0x13 ... 0x18),
`recs` (club records, byte 0x37 the level) and `tab` (the club's country byte at `club - 1`).
"""


class Stuck(Exception):
    pass


class Run:
    def __init__(self, state):
        self.game = bytearray(state['game'])
        self.recs = state['recs']
        self.tab = state['tab']
        self.ds = {}
        for a, raw in state['ds'].items():
            for k, b in enumerate(raw):
                self.ds[a + k] = b
        self.steps = 0

    def tick(self):
        self.steps += 1
        if self.steps > 3000:
            raise Stuck()

    def home(self, club):
        """1B55:1B8E: the country byte of the club (club 0 reads the zero byte before the table) is the home country"""
        return int((self.tab[club - 1] if club >= 1 else 0) == self.ds[0xDCD8])

    def level(self, club):
        return self.recs[62 * club - 7] if club else 0

    def move(self, dst, src, n):
        """24BC:01C2: a block copy that is right for overlaps"""
        data = [self.ds[src + i] for i in range(n)]
        for i in range(n):
            self.ds[dst + i] = data[i]

    def exchange(self, a, b):
        self.ds[a], self.ds[b] = self.ds[b], self.ds[a]


def pair(r, p8, p6):
    """27AA(frame, p8, p6): positions p6 and p8 of the copy `DS:D4FB` exchange; the first of the six entries equal to one of them takes the adjustment `DS:0360[entry == p8]`"""
    r.exchange(0xD4FB + p6, 0xD4FB + p8)
    for i in range(1, 7):
        e = r.game[8 + i]
        if e == p6 or e == p8:
            r.game[8 + i] = (e + r.ds[0x360 + int(e == p8)]) & 0xFF
            return


def promote(r):
    """2836: each non-zero entry becomes its club's position in the copy; then for each boundary b (`DS:02D8 ...`) and i = 1, 2, 3 `27AA(b + i, b - 3 + i)`"""
    for i in range(1, 7):
        if r.game[8 + i]:
            for p in range(1, 0xB1):
                if r.game[8 + i] == r.ds[0xD4FB + p]:
                    r.game[8 + i] = p
                    break
    for j in range(1, 4):
        for i in range(1, 4):
            pair(r, r.ds[0x2D7 + j] + i, r.ds[0x2D7 + j] - 3 + i)


def tail_first(r):
    """28E5: clubs of other countries among the positions 0x11 ... 0x50 move to the end (position 0x60), the rest shifting down, until none is left there"""
    while True:
        done = True
        for t in range(0x11, 0x51):
            r.tick()
            c = r.ds[0xD7D5 + t]
            if not r.home(c):
                done = False
                r.move(0xD7D5 + t, 0xD7D5 + t + 1, 0x60 - t)
                r.ds[0xD835] = c
                break
        if done:
            return


def head_fill(r):
    """2956: home-country clubs of the top level among the positions t + 1 ... 0x60 go to the front (position 0x11, the others shifting up), t from 0x11 counting up"""
    t = 0x11
    while True:
        done = True
        for u in range(t + 1, 0x61):
            r.tick()
            c = r.ds[0xD7D5 + u]
            if r.level(c) == 0 and r.home(c):
                done = False
                r.move(0xD7E7, 0xD7E6, u - 0x11)
                r.ds[0xD7E6] = c
                t += 1
                break
        if done:
            return


def tail_fill(r):
    """29E7: home-country clubs of the top level among the positions 0x61 ... 0xB0 exchange with position 0x60 and then go to the front (position 0x11, positions 0x11 ... 0x5F shifting up)"""
    while True:
        done = True
        for u in range(0x61, 0xB1):
            r.tick()
            c = r.ds[0xD7D5 + u]
            if r.home(c) and r.level(c) == 0:
                done = False
                r.exchange(0xD835, 0xD7D5 + u)
                c = r.ds[0xD835]
                r.move(0xD7E7, 0xD7E6, 0x4F)
                r.ds[0xD7E6] = c
                break
        if done:
            return


def season(r):
    """2A76: the copy `DS:D4FC` (0xB0 bytes: the list as `2836` permuted it) is copied back over the list `DS:D7D6`, each entry's club exchanges places with the club at its target, then `28E5`, `2956`, `29E7`"""
    r.move(0xD7D6, 0xD4FC, 0xB0)
    for i in range(1, 7):
        e = r.game[8 + i]
        if e:
            r.exchange(0xD7D5 + e, 0xD7D5 + r.game[0x12 + i])
    tail_first(r)
    head_fill(r)
    tail_fill(r)
