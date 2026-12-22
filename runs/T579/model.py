"""T579: plain readings of the weekly finance `06E8:067E` and its steps `0030`, `021A`, `0278`, `0380`, `04DB`, `051B`, `0596`."""

MASK = 0xFFFFFFFF


class World:
    """The data segment and the regions its pointers name (see the oracle), writable; the calls to the statement screen."""

    def __init__(self, ds, regions):
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.calls, self.ax, self.dx = [], None, None

    def byte(self, region, at):
        return self.r[region][at]

    def word(self, region, at):
        return self.r[region][at] | self.r[region][at + 1] << 8

    def put(self, region, at, value):
        self.r[region][at] = value & 0xFF
        self.r[region][at + 1] = (value >> 8) & 0xFF

    def long(self, region, at):
        return self.word(region, at) | self.word(region, at + 2) << 16

    def put_long(self, region, at, value):
        self.put(region, at, value & 0xFFFF)
        self.put(region, at + 2, (value >> 16) & 0xFFFF)

    def random(self, n):
        """`24BC:0CDC`: the seed steps; the answer is 1 .. n"""
        seed = (self.word('seed', 0) * 0x7ABD + 0x1B0F) & 0xFFFF
        self.put('seed', 0, seed)
        return ((seed * (n & 0xFFFF)) >> 16) + 1

    def chance(self, n):
        """`24BC:0D1C`: true when random(n) is 1"""
        return self.random(n) == 1


def signed32(v):
    return v - 0x100000000 if v & 0x80000000 else v


def signed8(v):
    return v - 0x100 if v >= 0x80 else v


def manager(w):
    return w.byte('game', 4)


def club_of(w, m):
    return w.ds[0xDCB9 + m]


def rec(club):
    return 62 * (club - 1) & 0xFFFF


def money(m):
    """the manager's record of 5Eh bytes"""
    return 0x5E * (m - 1)


def fixture(w, club):
    """the three bytes of the club's week in the schedule: (kind, the byte after)"""
    at = (0xAE * club + 3 * w.byte('game', 0) - 0xB1) & 0xFFFF
    return w.byte('schedule', at), w.byte('schedule', at + 1)


def home_match(w, club):
    """whether the club plays at a paying gate this week: a match (the second byte) whose kind is not 1 or 2"""
    kind, played = fixture(w, club)
    return played != 0 and not 1 <= kind <= 2


def wage_483c(w, offered):
    """`483C(v)`: twice the word DS:9828 + 2v"""
    at = (0x9828 + 2 * offered) & 0xFFFF
    return ((w.ds[at] | w.ds[at + 1] << 8) * 2) & 0xFFFF


def won_1735(w, club, week):
    """`1735(club, week)`: the result byte's low nibble above its high one, or the schedule's third byte says 8 in its high nibble"""
    result = w.byte('results', (0x3A * club + week - 0x3B) & 0xFFFF)
    if result & 0x0F > result >> 4:
        return True
    return w.byte('schedule', (0xAE * club + 3 * week - 0xAF) & 0xFFFF) >> 4 == 8


def wages_0030(w):
    """`0030`: the wages of the manager's squad and list, and the win bonus (a fifth of them) into +4Eh"""
    m = manager(w)
    club = club_of(w, m)
    total = 0
    for k in range(20):
        pid = w.word('clubs', rec(club) + 2 * k)
        if pid:
            total = (total + wage_483c(w, w.byte('p15', 15 * pid + 9))) & MASK
        pid = w.word('game', 0x28 * m + 0x30 + 2 * k)
        if pid:
            total = (total + wage_483c(w, w.byte('p15', 15 * pid + 9))) & MASK
    kind, played = fixture(w, club)
    bonus = 0
    if played != 0 and kind not in (1, 2, 9) and won_1735(w, club, w.byte('game', 0)):
        bonus = int(signed32(total) / 5) & MASK
    w.put_long('money', money(m) + 0x4E, bonus)
    return total


def staff_wages_021a(w):
    """`021A`: the four staff words' wages, each the rating times DS:2DC of the staff kind, in 16 bits"""
    club = club_of(w, manager(w))
    total = 0
    for k in range(1, 5):
        index = w.word('clubs', rec(club) + 0x28 + 2 * k)
        rating, kind = w.byte('staff', (4 * index + 2) & 0xFFFF), w.byte('staff', (4 * index + 3) & 0xFFFF)
        total = (total + rating * w.ds[(0x2DC + signed8(kind)) & 0xFFFF]) & 0xFFFF
    return total


def sponsorship_0596(w, m):
    """`0596(m)`: every sixth week, by the club's level and its byte +36h, into +0Eh"""
    at = money(m) + 0x0E
    if w.byte('game', 0) % 6:
        w.put_long('money', at, 0)
        return
    club = club_of(w, manager(w))
    level = signed8(w.byte('clubs', rec(club) + 0x37))
    base = w.ds[(0x2FE + level) & 0xFFFF] * 1000
    extra = ((17 - w.byte('clubs', rec(club) + 0x36)) * 1000) & 0xFFFF
    w.put_long('money', at, (base + extra) & MASK)


def broadcast_0278(w):
    """`0278`: TV (10000) and radio (1000) into +6 and +0Ah, on a match week: certain for a cup or other kind, else by chance"""
    m = manager(w)
    at = money(m)
    w.put_long('money', at + 6, 0)
    w.put_long('money', at + 0x0A, 0)
    club = club_of(w, m)
    if not home_match(w, club):
        return
    kind, _ = fixture(w, club)
    level = signed8(w.byte('clubs', rec(club) + 0x37))
    if kind != 0 or w.chance(w.ds[(0x2E8 + level) & 0xFFFF]):
        w.put_long('money', at + 6, 10000)
    if w.long('money', at + 6) or kind != 0 or w.chance(w.ds[(0x2E2 + level) & 0xFFFF]):
        w.put_long('money', at + 0x0A, 1000)


def ground_04db(w, m):
    """`04DB(m)`: a quarter of a thousand times the club's byte at DS:D9E5 into +46h"""
    w.put_long('money', money(m) + 0x46, w.ds[(0xD9E5 + club_of(w, m)) & 0xFFFF] * 1000 // 4)


def value_35f5(w, club):
    """`35F5`: ((rank + the staff rating of word +30h) / 2) * 10000"""
    staff = w.word('clubs', rec(club) + 0x30)
    weight = w.byte('clubs', rec(club) + 0x36)
    if not weight:
        weight = w.r['p8'][8 * w.word('clubs', rec(club)) + 5]
    rank = (0xB1 - w.byte('clubs', rec(club) + 0x33) + 0x10 - weight) & 0xFFFF
    total = (rank + w.byte('staff', (4 * staff + 2) & 0xFFFF)) & 0xFFFF
    total = total - 0x10000 if total & 0x8000 else total
    return (int(total / 2) * 10000) & MASK


def directors_0380(w, m):
    """`0380(m)`: the sundries (+16h) from a match week, the directors' hand-out (+12h) to a club in debt, and everything above
    99,000,000 of funds taken as sundries"""
    club = club_of(w, m)
    at = money(m)
    w.put_long('money', at + 0x12, 0)
    if home_match(w, club):
        value = (signed32((value_35f5(w, club) * 2) & MASK))
        value = int(value / 120) - 7000
        w.put_long('money', at + 0x16, max(value, 500) & MASK)
    else:
        w.put_long('money', at + 0x16, 0)
    staff = w.word('clubs', rec(club) + 0x30)
    if not staff:
        return
    funds = signed32(w.long('money', at + 0x52))
    if funds < 0:
        rating = w.byte('staff', (4 * staff + 2) & 0xFFFF)
        if w.chance(((0xB0 - rating + 0x20) & 0xFFFF) >> 2):
            w.put_long('money', at + 0x12, int(signed32(value_35f5(w, club)) / 4) & MASK)
            return
    if funds > 0x05E69EC0:
        w.put_long('money', at + 0x16, (w.long('money', at + 0x16) + funds - 0x05E69EC0) & MASK)


def season_end_051b(w, m):
    """`051B(m)`: for a club whose byte +36h is at most 3, DS:2ED[3 level + it] thousand is added to the prize money +22h"""
    club = club_of(w, m)
    place = w.byte('clubs', rec(club) + 0x36)
    if place > 3:
        return
    level = signed8(w.byte('clubs', rec(club) + 0x37))
    amount = w.ds[(0x2ED + 3 * level + place) & 0xFFFF] * 1000
    w.put_long('money', money(m) + 0x22, (w.long('money', money(m) + 0x22) + amount) & MASK)


def weekly_067e(w):
    """`067E`: each human manager's week: wages, staff, sponsorship, broadcasts, ground, directors, the season's prize, the
    totals, the interest, the funds, the pending postings moved to the printed rows, and the statement"""
    for m in range(1, w.byte('game', 3) + 1):
        w.r['game'][4] = m
        if w.ds[0xDCB9 + m]:
            at = money(m)
            wages = wages_0030(w)
            w.put_long('money', at + 0x4A, wages)
            w.put('money', at + 4, staff_wages_021a(w))
            sponsorship_0596(w, w.byte('game', 4))
            broadcast_0278(w)
            ground_04db(w, w.byte('game', 4))
            directors_0380(w, w.byte('game', 4))
            if w.byte('game', 0) == 0x3A:
                season_end_051b(w, w.byte('game', 4))
            get = lambda off: w.long('money', at + off)
            income = sum(get(o) for o in (0x1A, 0x22, 6, 0x0A, 0x0E, 0x2A, 0x12)) & MASK
            w.put_long('money', at + 0x56, income)
            funds = signed32(get(0x52))
            w.put_long('money', at + 0x42, 0 if funds >= -660 else (abs(funds) // 660) & MASK)
            spent = (sum(get(o) for o in (0x42, 0x32, 0x3A, 0x16, 0x46, 0x4A, 0x4E)) + w.word('money', at + 4)) & MASK
            w.put_long('money', at + 0x5A, spent)
            w.put_long('money', at + 0x52, (get(0x52) + income - spent) & MASK)
            for to, source in ((0x1E, 0x1A), (0x26, 0x22), (0x2E, 0x2A), (0x3E, 0x3A), (0x36, 0x32)):
                w.put_long('money', at + to, get(source))
                w.put_long('money', at + source, 0)
        w.calls.append(['38EF', w.byte('game', 4)])
