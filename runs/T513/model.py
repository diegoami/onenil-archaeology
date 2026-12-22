"""T513: plain readings of `1B55:6284` and `1B55:56E7` with what they call."""


class World:
    """The data segment (read only) and the writable regions: the clubs (62 bytes each), the players' 8-byte and 15-byte records, the seed word."""

    def __init__(self, ds, clubs, p8, p15, seed):
        self.ds = bytes(ds)
        self.clubs, self.p8, self.p15, self.seed = bytearray(clubs), bytearray(p8), bytearray(p15), bytearray(seed)

    def word(self, buf, at):
        return buf[at] | buf[at + 1] << 8

    def put(self, buf, at, value):
        buf[at:at + 2] = (value & 0xFFFF).to_bytes(2, 'little')

    def random(self, n):
        """`24BC:0CDC`: the seed steps and the answer is 1 .. n (the high word of seed times n, plus one)."""
        seed = (self.word(self.seed, 0) * 0x7ABD + 0x1B0F) & 0xFFFF
        self.put(self.seed, 0, seed)
        return ((seed * (n & 0xFFFF)) >> 16) + 1 & 0xFFFF


def set_bit(buf, at, n, on=True):
    bit = 1 << (n - 1) & 0xFF
    buf[at] = buf[at] | bit if on else buf[at] & (0xFF ^ bit)


def rating_535b(w, p):
    """`535B`: the rating byte +2 from two draws of three, then raised until it is at least age - 6."""
    ra = w.random(3)
    rb = w.random(3)
    keeper = int(w.p8[p + 7] == 0)
    w.p8[p + 2] = (w.ds[0x12CE + keeper] + rb - ra) & 0xFF
    while w.p8[p + 2] + 6 < w.p8[p + 1]:
        w.p8[p + 2] += 1


def effective_5284(w, p):
    """`5284`: the current rating +4 from the base +3: unchanged from the peak +2 to three years after it, lower before and after."""
    age, peak, base = w.p8[p + 1], w.p8[p + 2], w.p8[p + 3]
    if peak <= age <= peak + 3:
        w.p8[p + 4] = base
        return
    if age > peak + 3:
        years = age - (peak + 3)
    else:
        years = (peak - age) >> 1
    factor = 16 - min(15, years)
    w.p8[p + 4] = ((base * factor & 0xFFFF) >> 4) & 0xFF


def term_6557(w, pid):
    """`6557` and `6507`: the term from the table at DS:1313 by age, the offered rating +9, the top bit of +0Bh."""
    p, q = pid * 8, pid * 15
    age, peak = w.p8[p + 1], w.p8[p + 2]
    if age > peak + 2:
        index = 1
    elif age < 22:
        index = w.random(2) + 2
    elif age < 25:
        index = w.random(3) + 1
    elif age <= peak or age == peak + 1:
        index = w.random(2) + 1
    else:
        index = w.random(4)
    w.p15[q + 0x0D] = 0
    w.p15[q + 0x0C] = w.ds[0x1313 + index]
    w.p15[q + 9] = w.p8[p + 4]
    set_bit(w.p15, q + 0x0B, 1, w.p8[p + 4] > 0xB4)


def flags_53fb(w, pid):
    """`53FB`: flag bits of +0Ah from the potential (`4E0C`) and the position."""
    p, q = pid * 8, pid * 15
    if w.p8[p + 1] < 0x12:
        potential = max(w.p8[p + 5] - 1 - (0x12 - w.p8[p + 1]) * 3, 0) & 0xFF
    else:
        potential = (w.p8[p + 5] - (w.p8[p + 3] & 1)) & 0xFF
    if potential < 4:
        set_bit(w.p15, q + 0x0A, 8)
        set_bit(w.p15, q + 0x0A, 4, False)
    position = w.p8[p + 6]
    if position <= 1 or 3 <= position <= 4:
        for n in (5, 1):
            set_bit(w.p15, q + 0x0A, n)
    elif position == 2:
        for n in (5, 6, 2):
            set_bit(w.p15, q + 0x0A, n)


def fitness_54a6(w, pid):
    p, q = pid * 8, pid * 15
    x = w.random(25) if w.p8[p + 1] > w.p8[p + 2] + 4 else w.random(32)
    w.p15[q + 7] = x & 0xFF
    w.p15[q + 8] = x & 0xFF
    w.p15[q + 0x0E] = 0


def record_5516(w, pid):
    """`5516`: the two career words +0 and +2, from the player's id and age alone."""
    p, q = pid * 8, pid * 15
    w.put(w.seed, 0, pid)
    total = 0
    for _ in range(20, w.p8[p + 1] + 1):
        if w.random(2) == 1:
            total = (total + w.random(32)) & 0xFFFF
    w.put(w.p15, q, total)
    w.put(w.p15, q + 2, 0)
    if not total:
        return
    if w.p8[p + 7] == 0:
        less = w.random(total >> 1)
        more = w.random(total)
        w.put(w.p15, q + 2, total + more - less)
    else:
        share = total // w.ds[0x12CF + w.p8[p + 7]]
        less = w.random(share // 2)
        more = w.random(share)
        value = (share + more - less) & 0xFFFF
        if value:                              # never negative here: the draws take at most half of the share from it
            w.put(w.p15, q + 2, value)


def squad_56e7(w, club):
    """`56E7(club)`: each squad slot's player, seeded with his id."""
    rec = 62 * (club - 1)
    for k in range(1, w.clubs[rec + 0x32] + 1):
        pid = w.word(w.clubs, rec + 2 * k - 2)
        p, q = pid * 8, pid * 15
        w.put(w.seed, 0, pid)
        w.p8[p] = club & 0xFF
        index = k if k < 14 else w.ds[0x0D84 + k]
        formation = w.ds[0xD885 + w.p8[p]]
        w.p8[p + 7] = w.ds[0x9404 + 14 * formation + index]
        w.p8[p + 6] = w.p8[p + 7]
        w.p8[p + 5] = w.random(16) & 0xFF
        if w.p8[p + 1] == 0:
            r1 = w.random(7)
            r2 = w.random(7)
            w.p8[p + 1] = (w.ds[0x12DE + int(w.p8[p + 7] == 0)] - r2 + r1) & 0xFF
        rating_535b(w, p)
        if w.ds[0x0DA4]:
            w.p8[p + 3] = (0xB0 - w.clubs[rec + 0x33] + 0x50) & 0xFF
        elif w.p8[p + 3] == 0:
            w.p8[p + 3] = (0xB0 - w.ds[0xD78F] + 0x50) & 0xFF
        effective_5284(w, p)
        w.p15[q + 9] = w.p8[p + 4]
        w.p15[q + 6] = w.random(32) & 0xFF
        if w.random(w.clubs[rec + 0x32]) == 1:
            w.p15[q + 0x0D] = 2
        else:
            term_6557(w, pid)
        w.p15[q + 0x0C] = (w.p15[q + 0x0C] - w.random(57)) & 0xFF
        if w.p8[p + 4] > 0xB4:
            set_bit(w.p15, q + 0x0B, 1)
        flags_53fb(w, pid)
        fitness_54a6(w, pid)
        record_5516(w, pid)


def build_6284(w):
    """`6284`: clubs 1..176 get a squad size from their level, the ids 20(c-1)+k and their players."""
    for club in range(1, 0xB1):
        rec = 62 * (club - 1)
        level = w.clubs[rec + 0x37]
        level -= 0x100 if level >= 0x80 else 0
        size = w.ds[(0xA262 + level) & 0xFFFF]
        w.clubs[rec + 0x32] = size
        for k in range(1, size + 1):
            w.put(w.clubs, rec + 2 * k - 2, 20 * (club - 1) + k)
        squad_56e7(w, club)
