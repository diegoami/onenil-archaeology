"""T537: plain readings of `1B55:1D7E`, `1E90`, `1F46` and `311E` (with `4E0C`)."""
import struct

DS_SEG = 0x2864
BACK = [DS_SEG, 0xDD5C]


def signed8(v):
    return v - 0x100 if v & 0x80 else v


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

    def data_text(self, at):
        at &= 0xFFFF
        return bytes(self.ds[at + 1:at + 1 + self.ds[at]])

    def write_text(self, text, row, column):
        self.calls.append(['232A:0283', text.hex(), row & 0xFF, column & 0xFF, BACK])


def capital(text):
    """`26C9:1986` on the first letter"""
    return text[:1].upper() + text[1:]


def quality_1d7e(w, entry, row, column):
    """`1D7E(entry, row, column)`: the word for a staff entry's quality: by its role byte and its rating (at most 176), 15 characters,
    a capital first"""
    role = max(w.byte('staff', 4 * entry + 3), 1) & 0xFF
    rating = min(w.byte('staff', 4 * entry + 2), 0xB0)
    if entry == 0x3BE and w.ds[0xDCD8] == 9:
        text = w.cs(0x1D73)
    elif role == 1:
        step = int((rating - 1) / 8) + 1
        text = w.data_text(0x8A0C + 16 * w.ds[(0x0FE1 + step) & 0xFFFF])
    else:
        step = int((rating - 1) / 16) + 1
        text = w.data_text(0x8A0C + 16 * w.ds[(0x0FE0 + 12 * signed8(role) + step) & 0xFFFF])
    w.write_text(capital(text[:15]), row, column)


def name_1e90(w, entry, row, column):
    """`1E90(entry, row, column)`: the entry's surname at the column, its initial before it"""
    at = 11 * entry & 0xFFFF
    surname = bytes(w.r['people'][at + 1:at + 1 + w.r['people'][at]])
    w.write_text(surname, row, column)
    w.write_text(bytes([w.byte('initials', entry)]), row, column - (w.byte('people', at) + 1))


def cells_0ee3(w, club, row, column):
    """`0EE3` (F512)"""
    w.calls.append(['232A:041B', 9, w.data_text(0x0F10).hex(), row, column, BACK])
    if not club:
        return
    colour = 0x0F if club in (w.ds[0xDCBA], w.ds[0xDCBB]) else w.ds[(0xA23C + signed8(w.byte('clubs', 62 * (club - 1) + 0x37))) & 0xFFFF]
    struct.pack_into('<H', w.ds, 0xDD64, colour)
    at = (16 * club - 0x10) & 0xFFFF
    name = bytes(w.r['names'][at + 1:at + 1 + w.r['names'][at]])
    w.calls.append(['232A:039D', name.hex(), row, column, BACK])


def staff_1f46(w, club):
    """`1F46(club)`: the club's staff screen: for each of its five staff words that is not 0, the name, the nationality and the quality"""
    w.calls.append(['232A:052F', [DS_SEG, 0x39AA], BACK])
    cells_0ee3(w, club, 2, 0x22)
    record = 62 * (club - 1) & 0xFFFF
    for k in range(5):
        row = 4 + 4 * k
        entry = w.word('clubs', record + 0x28 + 2 * k)
        if entry:
            name_1e90(w, entry, row, 0x35)
            w.write_text(w.data_text(0x9A2C + 16 * w.byte('home', entry)), row + 1, 0x35)
            quality_1d7e(w, entry, row + 2, 0x35)


def age_value_4e0c(w, pid):
    """`4E0C(id)`: below 18, byte +5 less 1 less three for each year short, at least 0; else byte +5 less the low bit of byte +3"""
    at = 8 * pid
    age, value = w.byte('p8', at + 1), w.byte('p8', at + 5)
    if age < 18:
        return max(value - 1 - 3 * (18 - age), 0) & 0xFF
    return (value - (w.byte('p8', at + 3) & 1)) & 0xFF


def available(w, pid):
    """`4F89` (F512)"""
    status, energy = w.byte('p15', 15 * pid + 0x0B), w.byte('p15', 15 * pid + 8)
    return bool(pid) and 0 < energy < 128 and not status & 0xA6


def averages_311e(w, club):
    """`311E(club)`: the four averages of the first eleven who can play, each a sum over 11"""
    totals = [0, 0, 0, 0]
    record = 62 * (club - 1) & 0xFFFF
    for i in range(11):
        pid = w.word('clubs', record + 2 * i)
        if not available(w, pid):
            continue
        row = 15 * pid
        totals[0] += min(signed8(w.byte('p15', row + 6)), 32)
        if signed8(w.byte('p15', row + 8)) > 0:
            totals[1] += signed8(w.byte('p15', row + 7))
        totals[2] += age_value_4e0c(w, pid)
        totals[3] += signed8(w.byte('p15', row + 8))
    averages = [(t & 0xFFFF) // 11 for t in totals]
    averages[0] = max(averages[0], 1)
    for at, value in zip((0xD1D4, 0xD1D6, 0xD1DA, 0xD1D8), averages):
        struct.pack_into('<H', w.ds, at, value)
