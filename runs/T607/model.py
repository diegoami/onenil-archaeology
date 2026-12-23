"""T607: plain readings of `06E8:1D4F`, `1D94`, `1E05`, `2CEA` and `346F`."""
import struct

DS_SEG = 0x2864


def signed8(v):
    return v - 0x100 if v & 0x80 else v


class World:
    """the data segment and the regions, writable, the parent's frame and the calls to the stubbed routines"""

    def __init__(self, oracle, ds, ss, regions, cs):
        self.o, self.cs = oracle, cs
        self.ds, self.ss = bytearray(ds), bytearray(ss)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.calls = []

    def byte(self, region, at):
        return self.r[region][at & 0xFFFF]

    def word(self, region, at):
        return self.byte(region, at) | self.byte(region, at + 1) << 8

    def text(self, region, at):
        return bytes(self.r[region][at + 1:at + 1 + self.r[region][at]])

    def cells_0ee3(self, row, column, club):
        """`0EE3` (F512): nine cells at (row, column), then the club's name in its colour when the club is not 0"""
        back = [DS_SEG, 0xDD5C]
        self.calls.append(['232A:041B', 9, self.ds[0x0F11:0x0F11 + self.ds[0x0F10]].hex(), row & 0xFF, column, back])
        if club:
            colour = 0x0F if club in (self.ds[0xDCBA], self.ds[0xDCBB]) else self.ds[(0xA23C + signed8(self.byte('clubs', 62 * (club - 1) + 0x37))) & 0xFFFF]
            struct.pack_into('<H', self.ds, 0xDD64, colour)
            at = (16 * club - 0x10) & 0xFFFF
            self.calls.append(['232A:039D', self.text('names', at).hex(), row & 0xFF, column, back])

    def name_44dc(self, pid):
        start, end = self.word('offsets', 2 * pid), self.word('offsets', 2 * pid + 2)
        return bytes(self.r['text'][start:end])[:10]


def release_all_1d4f(w, club):
    """`1D4F(list, club)`: every player of the twenty words of the list is released from the club"""
    for i in range(20):
        pid = w.word('list', 2 * i)
        if pid:
            w.calls.append(['1B55:6447', pid, club, 0, 0, 0])


def result_line_1d94(w, row):
    """`1D94(record, row)`: a club's line with its score"""
    club = w.byte('record', 0)
    if not club:
        return
    w.cells_0ee3(row, 0x3D, 0)
    colour = w.ds[(0xA23C + signed8(w.byte('record', 1))) & 0xFFFF]
    at = (16 * club - 0x10) & 0xFFFF
    w.calls.append(['232A:041B', colour, w.text('names', at).hex(), row & 0xFF, 0x3D, [DS_SEG, 0xDD5C]])
    score = w.byte('record', 2)
    home, away = score & 0x0F, score >> 4                   # `1542` (F216): the two nibbles, the winner's colour or 6 for a draw
    mark = 6 if home == away else w.ds[0x0FE0 + (max(home, away) == home)]
    struct.pack_into('<H', w.ds, 0xDD64, mark)
    w.calls.append(['232A:0283', str(home).encode().hex(), row & 0xFF, 0x38, [DS_SEG, 0xDD5C]])
    w.calls.append(['232A:039D', str(away).encode().hex(), row & 0xFF, 0x3A, [DS_SEG, 0xDD5C]])


def player_line_1e05(w, row):
    """`1E05(record, row)`: a player's letter and name in the colour of his byte 5, and the record's second word"""
    second = w.word('record', 2)
    if not second:
        return
    colour = w.ds[(0x8708 + w.byte('record', 5)) & 0xFFFF]
    line = bytes([w.byte('record', 4)]) + w.cs(0x1E03) + w.name_44dc(w.word('record', 0))
    w.calls.append(['232A:041B', colour, line.hex(), row & 0xFF, 0x31, [DS_SEG, 0xDD5C]])
    w.calls.append(['232A:0283', str(second).encode().hex(), row & 0xFF, 0x42, [DS_SEG, 0xDD5C]])


def join_2cea(w, slot, club, pid):
    """`2CEA(list, slot, club, pid)`: the player takes the slot; the club's count, his club byte and two words of his row"""
    struct.pack_into('<H', w.r['list'], 2 * slot - 2, pid)
    at = 62 * (club - 1) + 0x32
    w.r['clubs'][at] = (w.r['clubs'][at] + 1) & 0xFF
    w.r['p8'][8 * pid] = club & 0xFF
    w.r['p15'][15 * pid:15 * pid + 4] = bytes(4)


def status_colour_724a(w, pid, kind):
    """`724A(pid, position)`: 6 with no energy, 5 with bit 8 or 6 of byte +0Bh, 4 with bit 2, else the position's colour"""
    status = w.byte('p15', 15 * pid + 0x0B)
    if not w.byte('p15', 15 * pid + 8):
        return 6
    if status & 0x80 or status & 0x20:
        return 5
    if status & 0x02:
        return 4
    return w.ds[(0x8708 + kind) & 0xFFFF]


def squad_line_346f(w, pid, frame):
    """`346F(pid)`, nested: the next line of the list of players of the parent's frame, drawing its frame at the first"""
    def get(off):
        return struct.unpack_from('<H', w.ss, frame + off)[0]

    def put(off, value):
        struct.pack_into('<H', w.ss, frame + off, value & 0xFFFF)

    put(-0x0E, get(-0x0E) + 1)
    if get(-0x0E) == 1:
        w.calls.append(['232A:052F', [DS_SEG, 0x2706], [DS_SEG, 0xDD5C]])
        w.calls.append(['232A:052F', [DS_SEG, 0x4EDA], [DS_SEG, 0xDD5C]])
        for row in range(3, 15):
            w.cells_0ee3(row, 0x21, 0)
            w.cells_0ee3(row, 0x36, 0)
        put(-2, 2)
    if get(-2) >= 0x0E:
        return
    put(-2, get(-2) + 1)
    row = get(-2)
    colour = status_colour_724a(w, pid, w.byte('p8', 8 * pid + 7))
    letter = bytes([w.byte('letters', pid)])
    w.calls.append(['232A:041B', colour, letter.hex(), row & 0xFF, 0x0C, [DS_SEG, 0xDD5C]])
    w.calls.append(['232A:039D', w.name_44dc(pid).hex(), row & 0xFF, 0x0E, [DS_SEG, 0xDD5C]])
    w.cells_0ee3(row, 0x21, get(-8))
    w.cells_0ee3(row, 0x36, get(-6))
