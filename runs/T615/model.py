"""T615: plain readings of `1B55:1BB2`, `1BFB`, `1C99`, `7090` and `7164`."""
import struct

DS_SEG = 0x2864


def signed8(v):
    return v - 0x100 if v & 0x80 else v


class World:
    """the data segment and the regions, writable, the calls to the stubbed routines and the keys"""

    def __init__(self, oracle, ds, regions, keys):
        self.o = oracle
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.calls, self.keys, self.used = [], tuple(keys), 0
        self.al = None

    def byte(self, region, at):
        return self.r[region][at & 0xFFFF]

    def word(self, region, at):
        return self.byte(region, at) | self.byte(region, at + 1) << 8

    def text(self, region, at):
        return bytes(self.r[region][at + 1:at + 1 + self.r[region][at]])

    def data_text(self, at):
        at &= 0xFFFF
        return bytes(self.ds[at + 1:at + 1 + self.ds[at]])

    def call(self, name, *args):
        self.calls.append([name, *args])
        if len(self.calls) > self.o.CALLS_MAX:
            raise RuntimeError('runaway')

    def wait_key(self):
        """the key wait: `DS:DE88` takes the next key, 2 (Return) once the case's are used"""
        self.call('232A:099B')
        self.ds[0xDE88] = self.keys[self.used] if self.used < len(self.keys) else 2
        self.used += 1

    def move_screen(self):
        """`26C9:0A12`: the 4,000 bytes of the screen being made to the one shown"""
        target, source = (struct.unpack_from('<HH', self.ds, at) for at in (0xDD58, 0xDD5C))
        buf = lambda seg: self.r[next(n for n, (_, s) in self.o.REGIONS.items() if s == seg)]
        buf(target[1])[target[0]:target[0] + 0xFA0] = buf(source[1])[source[0]:source[0] + 0xFA0]


BACK = [DS_SEG, 0xDD5C]


def opening_1bb2(country):
    """`1BB2`: the page's first country and the line on it, for the country the list opens on (0 for none)"""
    if not country:
        return 1, 1
    line = (country - 1) % 16 + 1
    return country - line + 1, line


def page_1bfb(w, first, line):
    """`1BFB`: the sixteen names of the page, the bar on the line and the name under it"""
    w.call('232A:052F', [DS_SEG, 0x7076], BACK)
    w.ds[0xDD64:0xDD66] = (2).to_bytes(2, 'little')
    for row, i in enumerate(range(first, first + 16), 4):
        w.call('232A:039D', w.data_text(0x9A2C + 16 * (i & 0xFF)).hex(), row, 0x3A, BACK)
    w.call('232A:0203', (line + 3) & 0xFF, 0x39, 0x11)
    w.call('232A:0167', (line + first - 1) & 0xFF, 1, 0x84, 0x15, 0x3A)


def countries_1c99(w, country):
    """`1C99(country)`: the list of the 128 countries, sixteen to a page; answers the one Return takes"""
    w.call('232A:052F', [DS_SEG, 0x6322], BACK)
    first, line = opening_1bb2(country)
    while True:
        page_1bfb(w, first, line)
        w.move_screen()
        w.wait_key()
        key = w.ds[0xDE88]
        if key in (5, 7):                                       # up, over the top of the page to the one before
            if line > 1:
                line -= 1
            elif first != 1:
                first, line = first - 16, 16
        elif key in (6, 8):                                     # down
            if line < 16:
                line += 1
            elif first < 113:
                first, line = first + 16, 1
        elif key == 11 and first != 1:
            first -= 16
        elif key == 12 and first < 113:
            first += 16
        elif key == 9:
            first, line = 1, 1
        elif key == 10:
            first, line = 113, 16
        if key == 2:
            break
    w.al = (line + first - 1) & 0xFF


def club_cells_0ee3(w, club, row, column):
    """`0EE3` (F512)"""
    w.call('232A:041B', 9, w.data_text(0x0F10).hex(), row, column, BACK)
    if not club:
        return
    colour = 0x0F if club in (w.ds[0xDCBA], w.ds[0xDCBB]) else w.ds[(0xA23C + signed8(w.byte('clubs', 62 * (club - 1) + 0x37))) & 0xFFFF]
    struct.pack_into('<H', w.ds, 0xDD64, colour)
    at = (16 * club - 0x10) & 0xFFFF
    w.call('232A:039D', w.text('names', at).hex(), row, column, BACK)


def month_screen_7090(w):
    """`7090`: the five managers of the month, a league to a line: the league's name, the club and the manager"""
    w.call('232A:052F', [DS_SEG, 0x716A], BACK)
    w.call('232A:052F', [DS_SEG, 0x4EDA], BACK)
    for k in range(5):
        row = 0x13 + k
        w.call('232A:041B', w.ds[0xA23C + k], w.data_text(0xDCE6 + 16 * k).hex(), row, 0x0F, BACK)
        club_cells_0ee3(w, w.byte('game', 0x21 + k), row, 0x33)
        at = (11 * w.word('game', 0x26 + 2 * k)) & 0xFFFF
        w.call('232A:039D', w.text('people', at).hex(), row, 0x20, BACK)
    w.move_screen()
    w.wait_key()


def raise_4a8f(w, club, delta):
    """`4A8F` (F590): the ratings of the first two staff entries of the club move by delta, within 1 .. 176"""
    for k in range(2):
        entry = w.word('clubs', (62 * (club - 1) & 0xFFFF) + 0x28 + 2 * k)
        if entry:
            at = (4 * entry + 2) & 0xFFFF
            rating = w.byte('staff', at) + delta
            w.r['staff'][at] = min(0xB0, rating)          # a rise: never below 1


def month_7164(w):
    """`7164`: in each block of sixteen clubs of `DS:D7D6` the one of the highest byte `+35h` (the first of equals) is the manager of the
    month, its staff raised by 4; the byte is then cleared for every club and the screen shown"""
    first = 1
    for k in range(5):
        best = 0
        for i in range(first, first + 16):
            club = w.ds[0xD7D5 + i]
            record = 62 * (club - 1) & 0xFFFF
            form = w.byte('clubs', record + 0x35)
            if form > best:
                best = form
                w.r['game'][0x21 + k] = club
                w.r['game'][0x26 + 2 * k:0x28 + 2 * k] = w.word('clubs', record + 0x28).to_bytes(2, 'little')
        first += 16
        raise_4a8f(w, w.byte('game', 0x21 + k), 4)
    for club in range(1, 177):
        w.r['clubs'][62 * (club - 1) + 0x35] = 0
    month_screen_7090(w)
