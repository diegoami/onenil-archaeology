"""T567: plain readings of `1B55:5284`, `6557`, `6507`, `67BD` and `678A`."""


class World:
    """The data segment (read only) and the writable regions: the clubs, the players' 8-byte and 15-byte records, the seed word."""

    def __init__(self, ds, clubs, p8, p15, seed):
        self.ds = bytes(ds)
        self.clubs, self.p8, self.p15, self.seed = bytearray(clubs), bytearray(p8), bytearray(p15), bytearray(seed)

    def random(self, n):
        """`24BC:0CDC`: the seed steps; the answer is 1 .. n."""
        seed = ((self.seed[0] | self.seed[1] << 8) * 0x7ABD + 0x1B0F) & 0xFFFF
        self.seed[:] = seed.to_bytes(2, 'little')
        return ((seed * (n & 0xFFFF)) >> 16) + 1


def effective_5284(w, pid):
    """`5284(id)`: the current rating +4 from the base +3: the base from the peak +2 to three years after it; lower before and after,
    by a sixteenth for each year past the third (or each two years before the peak), at most fifteen sixteenths."""
    p = pid * 8
    age, peak, base = w.p8[p + 1], w.p8[p + 2], w.p8[p + 3]
    if peak <= age <= peak + 3:
        w.p8[p + 4] = base
        return
    years = age - (peak + 3) if age > peak else (peak - age) >> 1
    w.p8[p + 4] = ((base * (16 - min(15, years)) & 0xFFFF) >> 4) & 0xFF


def store_6507(w, pid, term, offered, top):
    """`6507(id, term, offered, top)`: +0Dh := 0, +0Ch := term, +9 := offered, bit 0 of +0Bh set if `top` else cleared."""
    q = pid * 15
    w.p15[q + 0x0D] = 0
    w.p15[q + 0x0C] = term & 0xFF
    w.p15[q + 9] = offered & 0xFF
    if top & 0xFF:
        w.p15[q + 0x0B] |= 1
    else:
        w.p15[q + 0x0B] &= 0xFE


def term_6557(w, pid):
    """`6557(id)`: the term from the table at DS:1313 by age and peak, stored by `6507` with the current rating."""
    p = pid * 8
    age, peak, rating = w.p8[p + 1], w.p8[p + 2], w.p8[p + 4]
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
    store_6507(w, pid, w.ds[0x1313 + index], rating, int(rating > 0xB4))


def clear_678a(w, pid):
    """`678A(id)`: the player's two records are zeroed."""
    w.p8[pid * 8:pid * 8 + 8] = bytes(8)
    w.p15[pid * 15:pid * 15 + 15] = bytes(15)


def release_67bd(w, list_offset, slot):
    """`67BD(list, slot)`: clear the player in the list's slot (1 based) and then the slot. The list is in the club region."""
    at = (list_offset + 2 * slot - 2) & 0xFFFF
    clear_678a(w, w.clubs[at] | w.clubs[at + 1] << 8)
    w.clubs[at:at + 2] = bytes(2)
