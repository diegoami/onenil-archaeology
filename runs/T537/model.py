"""T537: plain readings of ten routines of segment `1B55`."""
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


def colour_0ea2(w, club):
    """`0EA2`: white for a human's club, else the league's colour"""
    return 0x0F if club in (w.ds[0xDCBA], w.ds[0xDCBB]) else w.ds[(0xA23C + signed8(w.byte('clubs', 62 * (club - 1) + 0x37))) & 0xFFFF]


def ds_word(w, at):
    return struct.unpack_from('<H', w.ds, at)[0]


def cells_0ee3(w, club, row, column):
    """`0EE3` (F512)"""
    w.calls.append(['232A:041B', 9, w.data_text(0x0F10).hex(), row, column, BACK])
    if not club:
        return
    colour = colour_0ea2(w, club)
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
        totals[1] += signed8(w.byte('p15', row + 7))          # the code's test `+8 > 0` is always true for a player who can play
        totals[2] += age_value_4e0c(w, pid)
        totals[3] += w.byte('p15', row + 8)                   # 1 to 127 for a player who can play
    averages = [(t & 0xFFFF) // 11 for t in totals]
    averages[0] = max(averages[0], 1)
    for at, value in zip((0xD1D4, 0xD1D6, 0xD1DA, 0xD1D8), averages):
        struct.pack_into('<H', w.ds, at, value)


def signed16(v):
    return v - 0x10000 if v & 0x8000 else v


def club_byte(w, club, offset):
    return w.byte('clubs', 62 * (club - 1) + offset)


def money_101e(w, value, row, column):
    """`101E` prints a sum of money (not run here)"""
    value &= 0xFFFFFFFF
    w.calls.append(['1B55:101E', value >> 16, value & 0xFFFF, row, column])


def thousands_2700(w, club):
    """`2700(club)`: the byte `DS:D9E5 + club` in thousands"""
    return w.ds[0xD9E5 + club] * 1000


def club_view_2efa(w, club, always):
    """`2EFA(club, always)`: the club's facts; the money only for a human's club, one of the two clubs of the game record, or when asked"""
    w.calls.append(['232A:052F', [DS_SEG, 0x23D8], BACK])
    for i in range(1, 4):
        w.calls.append(['232A:041B', w.ds[0xDA92 + 3 * club + i], w.cs(0x2EF8).hex(), 6, w.ds[0x108B + i], BACK])
    cells_0f3b(w, club, 4, 0x35)
    w.write_text(w.data_text(0x9A2C + 16 * w.byte('nation', club - 1)), 8, 0x35)
    w.write_text(w.data_text(0xDCE6 + 16 * signed8(club_byte(w, club, 0x37))), 10, 0x35)
    w.write_text(str(club_byte(w, club, 0x36)).encode(), 12, 0x35)
    w.write_text(str(thousands_2700(w, club)).encode(), 14, 0x35)
    step = min(w.ds[0xD935 + club] // 18, 11)
    w.write_text(w.data_text(0x8A0C + 16 * w.ds[0x93EC + step]), 16, 0x35)
    w.write_text(str(club_byte(w, club, 0x32)).encode(), 18, 0x35)
    human = club in (w.ds[0xDCBA], w.ds[0xDCBB])
    if not (always or human or club in (w.byte('game', 0x19), w.byte('game', 0x1A))):
        return
    w.calls.append(['232A:052F', [DS_SEG, 0x2522], BACK])
    struct.pack_into('<H', w.ds, 0xDD64, 0x70)
    if human:
        manager = 0 if w.ds[0xDCBA] == club else 1
        money = w.word('managers', 0x5E * manager + 0x52) | w.word('managers', 0x5E * manager + 0x54) << 16
    else:
        money = board_357b(w, club)
    money_101e(w, money, 0x14, 0x36)
    money_101e(w, 2 * chairman_35f5(w, club), 0x16, 0x36)


def cells_0f3b(w, club, row, column):
    """`0F3B`: the dashed field and the club's name in its colour (`0EA2`)"""
    w.calls.append(['232A:030C', 9, w.data_text(0x0F10).hex(), row, column, BACK])
    if not club:
        return
    colour = colour_0ea2(w, club)
    struct.pack_into('<H', w.ds, 0xDD64, colour)
    at = (16 * club - 0x10) & 0xFFFF
    w.write_text(bytes(w.r['names'][at + 1:at + 1 + w.r['names'][at]]), row, column)


def strength_265b(w, club):
    """`265B(club)`: 193 less the byte `+0x33`, less the byte `+0x36` (when it is 0: byte `+5` of the first player)"""
    taken = club_byte(w, club, 0x36) or w.byte('p8', 8 * w.word('clubs', 62 * (club - 1)) + 5)
    return (0xC1 - club_byte(w, club, 0x33) - taken) & 0xFFFF


def chairman_rating(w, club):
    return w.byte('staff', 4 * w.word('clubs', 62 * (club - 1) + 0x30) + 2)


def chairman_half(w, club):
    """half of the chairman's rating and `265B`, a signed word sum, truncated"""
    return int(signed16((chairman_rating(w, club) + strength_265b(w, club)) & 0xFFFF) / 2)


def chairman_35f5(w, club):
    """`35F5(club)`: that half in ten thousands"""
    return chairman_half(w, club) * 10000 & 0xFFFFFFFF


def quarter_38ca(w, club):
    """`38CA(club)`: a quarter of `35F5`, which is a multiple of ten thousand"""
    return chairman_half(w, club) * 2500 & 0xFFFFFFFF


def board_357b(w, club):
    """`357B`"""
    extra = signed16((strength_265b(w, club) + w.ds[0xD935 + club]) & 0xFFFF)
    return (2 * chairman_rating(w, club) + extra) * 800 & 0xFFFFFFFF


def formation_10af(w, club):
    """`10AF`: how many of the first eleven who can play are of each of the three kinds"""
    pids = [w.word('clubs', 62 * (club - 1) + 2 * i) for i in range(11)]
    kinds = [w.ds[0x0F22 + w.byte('p8', 8 * pid + 6)] for pid in pids if available(w, pid)]
    return '-'.join(str(kinds.count(kind)) for kind in (1, 2, 3)).encode()


def ratings_321f(w, club):
    """`321F(club)`: the three ratings quartered, the four capped at 256 and drawn as bars; the value of the players over 17"""
    w.calls.append(['1B55:50EB', club, 1, 0])
    values = [ds_word(w, at) for at in range(0xD676, 0xD686, 4)]
    values = values[:1] + [v >> 2 for v in values[1:]]
    for i, value in enumerate(values):
        value = min(value, 0x100)
        struct.pack_into('<H', w.ds, 0xD676 + 4 * i, value)
        w.calls.append(['232A:0203', i + 9, 0x27, value >> 4])
    total = 0
    for i in range(11):
        pid = w.word('clubs', 62 * (club - 1) + 2 * i)
        if pid and w.byte('p8', 8 * pid + 1) > 0x11:
            w.calls.append(['1B55:485D', pid])
            total += w.o.value_of(pid)
    struct.pack_into('<H', w.ds, 0xDD64, 0x70)
    money_101e(w, total, 0x0E, 0x36)


def team_view_3323(w, club):
    """`3323(club)`: the team panel: the eight tactics, the formation, the four averages as words, the ratings"""
    w.ds[0x0D90] = 3
    w.calls.append(['232A:052F', [DS_SEG, 0x3B82], BACK])
    cells_0ee3(w, club, 1, 0x17)
    tactics = club_byte(w, club, 0x39)
    for i in range(1, 9):
        on = tactics >> (i - 1) & 1
        w.write_text(w.data_text(0x85E8 + 32 * i + 16 * on), i + 15, 0x35)
    w.write_text(formation_10af(w, club), 2, 0x35)
    averages_311e(w, club)
    for row, word, table in ((4, 0xD1D4, 0x935B), (5, 0xD1D6, 0x93A0), (6, 0xD1D8, 0x93C2), (7, 0xD1DA, 0x937C)):
        w.write_text(w.data_text(0x8A0C + 16 * w.ds[(table + ds_word(w, word)) & 0xFFFF]), row, 0x35)
    ratings_321f(w, club)
