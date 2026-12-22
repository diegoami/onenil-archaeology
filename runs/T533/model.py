"""T533: plain readings of `1B55:10AF`, `15CF`, `185D`, `421A` and `7826`."""

import collections
import struct

DS_SEG = 0x2864


class World:
    """the data segment and the regions, writable, and the calls to the screen writers"""

    def __init__(self, oracle, ds, regions, cs):
        self.o, self.cs = oracle, cs
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.calls = []

    def byte(self, region, at):
        return self.r[region][at & 0xFFFF]

    def word(self, region, at):
        return self.byte(region, at) | self.byte(region, at + 1) << 8

    def write_at(self, call, text, row, column):
        self.calls.append([call, text.hex(), row & 0xFF, column & 0xFF, [DS_SEG, 0xDD5C]])


def available(w, pid):
    """`4F89` (F512)"""
    status, energy = w.byte('p15', 15 * pid + 0x0B), w.byte('p15', 15 * pid + 8)
    return bool(pid) and 0 < energy < 128 and not status & 0xA6


def shape_10af(w, club):
    """`10AF(club)`: how many of the first eleven who can play stand in each line, as `defenders-midfielders-forwards`"""
    counts = collections.Counter()
    record = 62 * (club - 1) & 0xFFFF
    for i in range(11):
        pid = w.word('clubs', record + 2 * i)
        if available(w, pid):
            counts[w.ds[0x0F22 + w.byte('p8', 8 * pid + 6)]] += 1
    dash = w.cs(0x10AD)
    return dash.join(str(counts[line]).encode() for line in (1, 2, 3))       # five characters, within the ten kept


def calendar(club, week, part):
    """the offset of byte `part` of the club's week in the schedule"""
    return (0xAE * club + 3 * week - 0xB1 + part) & 0xFFFF


def mark_15cf(w, club, week, row, column):
    """`15CF(club, week, row, column)`: the tick before the name of the club that won the tie (status 8 in the week's third byte), or
    after the opponent's when it did"""
    if w.byte('schedule', calendar(club, week, 2)) >> 4 == 8:
        w.write_at('232A:039D', w.cs(0x15CD), row, column - 2)
        return
    opponent = w.byte('schedule', calendar(club, week, 1))
    if w.byte('schedule', calendar(opponent, week, 2)) >> 4 == 8:
        w.write_at('232A:039D', w.cs(0x15CD), row, column + 4)


def nibbles(w, club, week):
    value = w.byte('results', (0x3A * club + week - 0x3B) & 0xFFFF)
    return value & 0x0F, value >> 4


def score_1542(w, packed, row, column):
    """`1542` (F216): the two nibbles as numbers, the winner's colour of `DS:0FE0` or 6 for a draw in `DS:DD64`"""
    first, second = packed & 0x0F, packed >> 4
    mark = 6 if first == second else w.ds[0x0FE0 + (max(first, second) == first)]
    struct.pack_into('<H', w.ds, 0xDD64, mark)
    w.write_at('232A:0283', str(first).encode(), row, column)
    w.write_at('232A:039D', str(second).encode(), row, column + 2)


def aggregate_185d(w, club, first_leg, second_leg, row, column):
    """`185D(club, week, week, row, column)`: the two legs' scores added nibble by nibble (`17F9`), drawn, and the winner's tick"""
    a, b = nibbles(w, club, first_leg)
    c, d = nibbles(w, club, second_leg)
    home, away = (a + c) & 0xFF, (b + d) & 0xFF
    score_1542(w, (home + (away << 4)) & 0xFF, row, column)               # `01C5` packs the two bytes into one
    mark_15cf(w, club, second_leg, row, column)


def clubs_421a(w, week):
    """`421A(week)`: the clubs of `DS:D7D6` that have an opponent and a fixture this week, each pair once, listed from `DS:D4FC`"""
    seen = set()
    count = 0
    for i in range(1, 177):
        club = w.ds[0xD7D5 + i]
        at = calendar(club, week, 0)
        opponent = w.byte('schedule', at + 1)
        if opponent and w.byte('schedule', at + 2) & 0x0F and club not in seen:
            seen.update((club, opponent))
            count += 1
            w.ds[0xD4FB + count] = club
    w.ds[0xD686:0xD688] = count.to_bytes(2, 'little')


def sort_7826(w, low, high):
    """`7826(low, high)`: the club ids `DS:D4FB + low .. high` in the order of the clubs' names (a quick sort)"""
    def name(i):
        at = (16 * w.ds[0xD4FB + i] - 0x10) & 0xFFFF
        return bytes(w.r['names'][at + 1:at + 1 + w.r['names'][at]])

    i, j = low, high
    pivot = name((low + high) >> 1)                       # `0B6D` keeps 15 characters; no name is longer
    w.ds[0xD792:0xD793 + len(pivot)] = bytes([len(pivot)]) + pivot
    while i <= j:
        while name(i) < pivot:
            i += 1
        while pivot < name(j):
            j -= 1
        if i <= j:
            w.ds[0xD4FB + i], w.ds[0xD4FB + j] = w.ds[0xD4FB + j], w.ds[0xD4FB + i]
            i += 1
            j -= 1
    if low < j:
        sort_7826(w, low, j)
    if i < high:
        sort_7826(w, i, high)
