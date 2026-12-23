"""T527: the rules of seven routines holding draw sites: `01EF:24E4`, `25FD`, `2B18`, `06E8:3123`, `35FB`, `1B55:54A6`, `5B7E`, in plain Python.

The world is the data segment and the regions its far pointers name (player records of 8 and 15 bytes, the 62-byte club records, the staff list, the clubs' countries); a callee is an event and its scripted answer."""
M16, M32 = 0xFFFF, 0xFFFFFFFF
LIST = 0xD7D5          # the club list's byte for position i is at DS:D7D5 + i (positions 1..176)
HIT = {}


def hit(name):
    HIT[name] = HIT.get(name, 0) + 1


class World:
    def __init__(self, ds, mem, script):
        self.ds = bytearray(ds)
        self.mem = {k: bytearray(v) for k, v in mem.items()}
        self.script = {k: (v if callable(v) else list(v)) for k, v in script.items()}
        self.events = []

    def rd8(self, region, off):
        buf = self.ds if region == 'ds' else self.mem[region]
        return buf[off & M16]

    def rd16(self, region, off):
        return self.rd8(region, off) | self.rd8(region, off + 1) << 8

    def wr8(self, region, off, v):
        buf = self.ds if region == 'ds' else self.mem[region]
        buf[off & M16] = v & 0xFF

    def call(self, name, *words):
        self.events.append((name, tuple(w & M16 for w in words)))
        q = self.script.get(name)
        if callable(q):
            return q(self.events[-1][1])
        return q.pop(0) if q else {}

    def rand(self, n):
        return self.call('rand', n)['ax']


def signed16(v):
    v &= M16
    return v - 0x10000 if v & 0x8000 else v


def club(k):
    """the offset of club k's 62-byte record from the pointer DS:D7C2"""
    return (k - 1) * 0x3E


def ages(w):
    """`01EF:24E4`: every listed club's line (`23B9`), then every club with a staff member (+0x30) gets the member's byte +2 recomputed from two `random(32)`"""
    for k in range(1, 177):
        w.call('f23b9', w.rd8('ds', LIST + k))
    for k in range(1, 177):
        member = w.rd16('clubs', club(k) + 0x30)
        if not member:
            continue
        rec = member * 4 & M16
        old = w.rd8('staff', rec + 2)
        r1 = w.rand(32)
        r2 = w.rand(32)
        total = (old * 3 + 3 + (0xB1 - w.rd8('clubs', club(k) + 0x33))) & M16
        t = signed16(total)
        q = -(-t // 4) if t < 0 else t // 4
        value = signed16((q + r2 - r1) & M16) & M32
        al = w.call('clamp', value & M16, value >> 16, 1, 0)['ax'] & 0xFF
        w.wr8('staff', rec + 2, al)


def add_club(w, c, v):
    """`01EF:25BC`: add v to the byte +0x34 of club c, at most 255 (the machine code runs; T472 read it)"""
    off = club(c) + 0x34
    s = w.rd8('clubs', off) + (v & M16)
    w.wr8('clubs', off, 0xFF if s & M16 > 0xFF else s)


def in_set(w, base, k):
    """the Pascal set of 32 bytes at DS:`base` (`26C9:0E1F`)"""
    return bool(w.rd8('ds', base + (k >> 3)) & (1 << (k & 7)))


def scores(w):
    """`01EF:25FD`: the season end's club scores: an added byte per club at list position k, then `22CE` ranks them and the byte is cleared"""
    for k in range(1, 17):
        c = w.rd8('ds', LIST + k)
        home = w.call('home', c)['ax'] & 0xFF
        t = w.rd8('ds', 0x221 + w.rand(15))
        if home:
            hit('scores: a home club at 1-16, table value halved')
            t >>= 1
        add_club(w, c, (0x81 - k + t) & M16)
    for k in range(17, 81):
        c = w.rd8('ds', LIST + k)
        v = 0x81 - k
        if in_set(w, 0x232, k):
            hit('scores: minus 6')
            v -= 6
        elif in_set(w, 0x252, k):
            hit('scores: plus 6')
            v += 6
        add_club(w, c, v & M16)
    for k in range(81, 177):
        c = w.rd8('ds', LIST + k)
        if k <= 96 and w.call('home', c)['ax'] & 0xFF:
            hit('scores: a home club at 81-96, no draw')
            add_club(w, c, (0x81 - k) & M16)
            continue
        t = w.rd8('ds', 0x221 + w.rand(15))
        f = w.call('weight', w.rd8('country', c - 1))['ax']
        add_club(w, c, (f + t) & M16)
    w.call('rank', *[w.rd8('clubs', club(k) + 0x34) for k in range(1, 177)])
    for k in range(1, 177):
        w.wr8('clubs', club(k) + 0x34, 0)


def place_entries(w):
    """`01EF:2B18`: every club gets three club numbers (+0x3B..+0x3D) drawn from its country's group: the clubs of the home country draw among the other home clubs, a club of another country among that country's clubs"""
    counts = [0] * 256
    group = {}                    # (position in country, country) -> club
    homes = {}                    # position -> club, for the home country
    for k in range(1, 177):
        for i in range(3):
            w.wr8('clubs', club(k) + 0x3B + i, 0)
        g = w.rd8('country', k - 1)
        counts[g] = (counts[g] + 1) & 0xFF
        if w.call('home', k)['ax'] & 0xFF:
            homes[counts[g]] = k
        else:
            group[(counts[g], g)] = k
    for k in range(1, 177):
        home = w.call('home', k)['ax'] & 0xFF
        g = w.rd8('country', k - 1)
        for j in range(1, 4):
            r = w.rand(counts[g])
            pick = homes[r] if home else group[(r, g)]
            w.wr8('clubs', club(k) + 0x3A + j, pick)


def rest(w, p):
    """`1B55:54A6`: the player's fitness-like bytes of the 15-byte record: +7 := random(25 or 32), +8 := +7, +14 := 0: 25 when the age (8-byte +1) is more than the limit (+2) plus 4"""
    r8, r15 = p * 8, p * 15
    age, limit = w.rd8('p8', r8 + 1), w.rd8('p8', r8 + 2) + 4
    if age > limit:
        hit('rest: past the limit, random(25)')
        v = w.rand(25)
    else:
        v = w.rand(32)
    w.wr8('p15', r15 + 7, v)
    w.wr8('p15', r15 + 8, w.rd8('p15', r15 + 7))
    w.wr8('p15', r15 + 14, 0)


def season_squad(w, list_seg, list_off, bp_byte, listing):
    """`06E8:3123` over the 20 player ids of a list (`listing`), with the parent's human flag"""
    for k in range(1, 21):
        p = listing[k - 1]
        if not p:
            continue
        r15, r8 = p * 15, p * 8
        w.wr8('p15', r15 + 4, 0)
        w.wr8('p15', r15 + 5, 0)
        w.wr8('p8', r8 + 1, w.rd8('p8', r8 + 1) + 1)
        w.call('reset', p)
        v = w.rand(32)
        w.wr8('p15', r15 + 6, v)
        age, limit = w.rd8('p8', r8 + 1), w.rd8('p8', r8 + 2)
        if age < limit + 6:
            if not bp_byte:
                hit('squad: young, computer club')
                w.call('penalty', p)
                w.wr8('p15', r15 + 9, w.rd8('p8', r8 + 4))
            elif age == limit + 5:
                hit('squad: a human club, one year short of the end')
                w.call('tell', p, 0x4EDA, 0x2864, 0x4872, 0x2864)
            elif age > 0x11 and w.rd8('p15', r15 + 13) == 1:
                hit('squad: a human club, the contract-like byte')
                w.call('keep', k, list_off, list_seg, p, w.rd8('p8', r8))
        else:
            c = w.rd8('p8', r8)
            if not bp_byte:
                hit('squad: old, computer club refills the slot')
                w.call('refill', w.rd8('p8', r8 + 6), k, c)
                w.call('f678a', p)
            else:
                hit('squad: old, a human club')
                w.call('tell', p, 0x4EDA, 0x2864, 0x2098, 0x2864)
                w.call('f67bd', k, list_off, list_seg)
                w.wr8('clubs', (w.rd8('p8', r8) - 1) * 0x3E + 0x32, w.rd8('clubs', (w.rd8('p8', r8) - 1) * 0x3E + 0x32) - 1)


def offer(w, player, flag, colour, string_seg, string_off, parent_bp):
    """`06E8:35FB` (nested: the parent's id and value): the money line of a transfer: the value from `485D`, for a player without a contract flag times `DS:[0379 + random(3)]` over 10, else `342F`, then the message"""
    w.call('copy', 0xDD5C, 0x2864, string_off, string_seg)
    r = w.call('value', player)
    value = (r['dx'] << 16 | r['ax']) & M32
    if not flag:
        hit('offer: no flag, a random factor')
        n = w.rand(3)
        factor = w.rd8('ds', 0x379 + n)
        product = (value * factor) & M32
        s = product - (1 << 32) if product >> 31 else product
        q = -(-s // 10) if s < 0 else s // 10
        value = q & M32
    else:
        w.call('offer', (parent_bp - 8) & M16, 0x9000, player)
    mark = w.call('mark', w.rd8('p8', player * 8 + 6), player)['ax']
    w.call('name', player)
    w.call('message', 0xDD5C, 0x2864, colour, 0x19)
    return value, mark


def free_slot(w, c):
    """`1B55:5B7E`: the first empty player record among the club's three blocks of 20 (its ids at +0x3B..+0x3D), else a random record from `random(3520) - 1` on, searching upwards and wrapping to 1"""
    rec = club(c)
    for i in range(1, 4):
        block = (w.rd8('clubs', rec + 0x3A + i) - 1) * 20 & M16
        for j in range(1, 21):
            if w.rd8('p8', (block + j) * 8 & M16) == 0:
                hit('free_slot: found in the club block')
                return (block + j) & M16
    n = (w.rand(3520) - 1) & M16
    while w.rd8('p8', n * 8 & M16):
        n = (n + 1) & M16
        if n > 0xDC0:
            n = 1
    hit('free_slot: found by search')
    return n
