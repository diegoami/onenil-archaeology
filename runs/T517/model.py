"""T517: plain readings of `1B55:4F89`, `0EE3`, `7777`, `12B1`, `142B` and `4EBF`."""

import math
import struct

DS_SEG = 0x2864


def signed8(v):
    return v - 0x100 if v >= 0x80 else v


class World:
    """the data segment and the regions its pointers name, writable, and the calls to the screen writers"""

    def __init__(self, oracle, ds, regions):
        self.o = oracle
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.calls = []

    def pointer(self, name):
        """the segment the region's pointer variable names, at offset 0"""
        return self.o.REGIONS[name][1]

    def text(self, at):
        return bytes(self.ds[at + 1:at + 1 + self.ds[at]])


def available_4f89(w, pid):
    """`4F89(id)`: 0 for a player who can play: an id, an energy (byte +8, signed) of at least 1, none of the bits 8, 6, 2, 3 of byte +0Bh"""
    energy, status = signed8(w.r['p15'][15 * pid + 8]), w.r['p15'][15 * pid + 0x0B]
    out = not pid or energy < 1 or any(status >> (bit - 1) & 1 for bit in (8, 6, 2, 3))
    return int(out)


def value_4ebf(w, pid):
    """`4EBF(id)`: the signed remainder by 8 of byte +3 less byte +5; halved, as an unsigned word, below the age 21"""
    at = 8 * pid
    diff = w.r['p8'][at + 3] - w.r['p8'][at + 5]
    rest = int(math.fmod(diff, 8)) & 0xFFFF
    return rest >> 1 if w.r['p8'][at + 1] < 0x15 else rest


def human_0e7a(w, club):
    """`0E7A(club)`: one of the two bytes DS:DCBA, DCBB"""
    return club in (w.ds[0xDCBA], w.ds[0xDCBB])


def club_name_0ee3(w, club, a, b):
    """`0EE3(club, a, b)`: nine cells of DS:0F10 at (a, b) of the back screen, and unless the club is 0 its name there, in the division's colour"""
    low_a, low_b = a & 0xFF, b & 0xFF
    w.calls.append(['232A:041B', 9, [DS_SEG, 0x0F10], low_a, low_b, [DS_SEG, 0xDD5C]])
    if not club:
        return
    colour = 0x0F if human_0e7a(w, club) else w.ds[(0xA23C + signed8(w.r['clubs'][62 * (club - 1) + 0x37])) & 0xFFFF]
    struct.pack_into('<H', w.ds, 0xDD64, colour)
    high = (16 * club) // 256 * 256               # AH still holds the offset's high byte when the two bytes are pushed
    w.calls.append(['232A:039D', [w.pointer('names'), (16 * club - 0x10) & 0xFFFF], high | low_a, high | low_b, [DS_SEG, 0xDD5C]])


def sort_7777(w, club):
    """`7777(list, club)`: the first eleven ids of the list put in order of their players' byte +6, ascending; a hole counts as 14.
    A human club's list keeps the order of equals (bubble), another club's is a quick sort."""
    ids = [w.r['list'][2 * i] | w.r['list'][2 * i + 1] << 8 for i in range(11)]
    p8 = w.r['p8']
    kept = []
    for pid in ids:
        kept.append(p8[8 * pid + 6])
        if not pid:
            p8[6] = 0x0E
    rank = lambda i: p8[8 * ids[i] + 6]

    def swap(i, j):
        ids[i], ids[j] = ids[j], ids[i]
        kept[i], kept[j] = kept[j], kept[i]

    if human_0e7a(w, club):
        for first in range(1, len(ids)):
            for j in range(10, first - 1, -1):
                if rank(j) < rank(j - 1):
                    swap(j, j - 1)
    else:
        def quick(low, high):
            i, j = low, high
            pivot = rank((low + high) // 2)
            while i <= j:
                while rank(i) < pivot:
                    i += 1
                while rank(j) > pivot:
                    j -= 1
                if i <= j:
                    swap(i, j)
                    i, j = i + 1, j - 1
            if low < j:
                quick(low, j)
            if i < high:
                quick(i, high)

        quick(0, 10)
    for i, pid in enumerate(ids):
        w.r['list'][2 * i:2 * i + 2] = pid.to_bytes(2, 'little')
        p8[8 * pid + 6] = kept[i]


STAGE = {(8, 10, 12, 23): 0x1189, (14, 20, 22, 29): 0x1191, (18, 35): 0x1199, (25, 27, 33, 41): 0x11A1, (31, 39, 43, 46): 0x11B0}
FINALS = (37, 48, 51, 53, 57)
LEG = {27: 0x12F8, 33: 0x12FF, 39: 0x1306, 43: 0x130D, 53: 0x1324}


def stage_11c2(cs, kind, week):
    """`11C2`: the round's name by the week; the final only for the kind 7"""
    for weeks, at in STAGE.items():
        if week in weeks:
            return cs(at)
    if week in FINALS and kind == 7:
        return cs(0x11BC)
    return b''


def leg_1334(cs, kind, week):
    """`1334`: the leg's name by the week; the kind 6 says Final in the week 57, else Group"""
    if kind == 6:
        return cs(0x1314 if week == 57 else 0x132E)
    if week == 48:
        return cs(0x1314 if kind == 7 else 0x131A)
    return cs(LEG[week]) if week in LEG else b''


def title_12b1(w, cs, kind, week):
    """`12B1(kind, week)`: the competition's name, a space and the round's name, at most 30"""
    name = w.text((0x0F30 + 16 * signed8(kind & 0xFF)) & 0xFFFF)
    return (name + cs(0x12AF) + stage_11c2(cs, kind & 0xFF, week & 0xFF))[:30]


def label_142b(w, cs, kind, week):
    """`142B(kind, week)`: the competition's label of the week, at most 20, without a space at its end"""
    low, day = kind & 0xFF, week & 0xFF
    name = (w.text((0x0F30 + 16 * signed8(low)) & 0xFFFF) + cs(0x1429))[:20]
    of_week = w.ds[0xA26A + day]
    round_text = w.text(0x8826 + 8 * day)
    if of_week == low:
        name = (name + round_text)[:20]
    if of_week == 5 and 6 <= low <= 8:
        name = (name + (round_text if day <= 0x16 else leg_1334(cs, low, day)))[:20]
    return name[:-1] if name.endswith(b' ') else name
