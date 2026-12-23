"""T525: plain readings of `1B55:013C`, `0DE2`, `0E40`, `0F3B`, `1542`, `357B`, `364E`, `3B02` and `795A` with what they call."""


class Quit(Exception):
    """the program's end (`26C9:0116`)"""


class World:
    """The data segment and the regions its pointers name (see the oracle), writable; the calls to the save and the end."""

    def __init__(self, ds, regions, pointers, texts, answers):
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.at, self.texts, self.answers = pointers, texts, list(answers)
        self.calls, self.df, self.ax, self.dx = [], 0, None, None

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF

    def base(self, variable):
        region, offset = self.at[variable]
        return self.r[region], offset

    def club(self, number):
        buf, base = self.base(0xD7C2)
        return buf, (base + 62 * (number - 1)) & 0xFFFF


def pascal(buf, at, limit=255):
    return bytes(buf[(at + 1 + i) & 0xFFFF] for i in range(min(buf[at & 0xFFFF], limit)))


def store(buf, at, string):
    buf[at:at + 1 + len(string)] = bytes([len(string)]) + string


def signed(v):
    return v - 0x10000 if v & 0x8000 else v


def file_name_013c(w):
    """`013C`: the league's file name in DS:D68C: the first four characters of the country (dots dropped as spaces, short names
    padded with '-'), '-', the two last digits of the word DS:DCDA and '.DAT'"""
    if w.ds[0xDCD8] == 2:
        name = w.texts[(0x1B55, 0x012C)]
    else:
        raw = pascal(w.ds, (0x9A2C + 16 * w.ds[0xDCD8]) & 0xFFFF)
        name = bytes(c - 0x20 if 0x61 <= c <= 0x7A else c for c in raw)[:15]
    name = name.replace(b'.', b' ').replace(b' ', b'')
    while len(name) < 4:
        name += b'-'
    name = name[:4] + b'-'
    number = w.word(w.ds, 0xDCDA) % 100
    store(w.ds, 0xD68C, name + b'%02d' % number + b'.DAT')


def cell(w, row, col, variable=0xDD5C):
    buf, base = w.base(variable)
    return buf, (base + 160 * row + 2 * col - 162) & 0xFFFF


def paint(w, at, buf, attribute, count):
    for i in range(count):
        buf[(at + 2 * i + 1) & 0xFFFF] = attribute & 0xFF


def print_039d(w, string, row, col):
    """`232A:039D`: the string at (row, col) of the buffer [DS:DD5C] in the colour of the byte DS:DD64"""
    screen, at = cell(w, row & 0xFF, col & 0xFF)
    w.df = 0
    paint(w, at, screen, w.ds[0xDD64], len(string))
    for i, byte in enumerate(string):
        screen[(at + 2 * i) & 0xFFFF] = byte


def right_0283(w, string, row, col):
    """`232A:0283`: the string ending at (row, col); a non-empty one leaves the direction flag set, an empty one clear"""
    row &= 0xFF
    col &= 0xFF
    screen, first = cell(w, row, col - len(string) + 1)
    paint(w, first, screen, w.ds[0xDD64], len(string))
    screen, at = cell(w, row, col)
    for byte in reversed(string):
        screen[at] = byte
        at = (at - 2) & 0xFFFF
    w.df = int(bool(string))        # 0283 clears the flag itself before it copies; the backward write sets it


def human(w, club):
    return club in (w.ds[0xDCBA], w.ds[0xDCBB])


def colour_0ea2(w, club):
    if human(w, club):
        return 0x0F
    buf, rec = w.club(club)
    level = buf[(rec + 0x37) & 0xFFFF]
    return w.ds[(0xA23C + level - (256 if level >= 0x80 else 0)) & 0xFFFF]


def club_line_0f3b(w, club, row, col):
    """`0F3B(club, row, col)`: the blank string DS:0F10 then the club's name (16 bytes at [DS:D7B2]), right-aligned at (row, col),
    in the club's colour; club 0 only blanks"""
    w.put(w.ds, 0xDD64, 9)
    right_0283(w, pascal(w.ds, 0x0F10), row, col)
    if not club:
        return
    w.put(w.ds, 0xDD64, colour_0ea2(w, club))
    buf, base = w.base(0xD7B2)
    right_0283(w, pascal(buf, (base + 16 * club - 16) & 0xFFFF), row, col)


def score_1542(w, value, row, col):
    """`1542(byte, row, col)`: the low nibble right-aligned at (row, col), the high nibble at col + 2, in the colour 6 when equal,
    else DS:0FE0 (low below high) or DS:0FE1"""
    low, high = value & 0x0F, (value & 0xF0) >> 4
    colour = 6 if low == high else w.ds[0x0FE0 + int(low > high)]
    w.put(w.ds, 0xDD64, colour)
    right_0283(w, str(low).encode(), row, col)
    print_039d(w, str(high).encode(), row, col + 2)


def rank_265b(w, club):
    """`265B(club)`: 0xB1 - the club's byte +33h + 10h - the byte +36h, or, if that is 0, +5 of the first squad player"""
    buf, rec = w.club(club)
    weight = buf[(rec + 0x36) & 0xFFFF]
    if not weight:
        players, p = w.base(0xD7BA)
        weight = players[(p + 8 * w.word(buf, rec) + 5) & 0xFFFF]
    return (0xB1 - buf[(rec + 0x33) & 0xFFFF] + 0x10 - weight) & 0xFFFF


def staff_rating(w, club):
    buf, rec = w.club(club)
    staff, s0 = w.base(0xDCC8)
    return staff[(s0 + 4 * w.word(buf, rec + 0x30) + 2) & 0xFFFF]


def value_357b(w, club):
    """`357B(club)`: (2 rating + rank + DS:D935[club]) * 800, a long in DX:AX"""
    extra = (rank_265b(w, club) + w.ds[(0xD935 + club) & 0xFFFF]) & 0xFFFF
    total = (2 * staff_rating(w, club) + signed(extra)) & 0xFFFFFFFF
    result = (total * 800) & 0xFFFFFFFF
    w.ax, w.dx = result & 0xFFFF, result >> 16


def value_364e(w, club):
    """`364E(club)`: ((rank + rating) / 2) * 10000 * 2, a long in DX:AX"""
    total = signed((rank_265b(w, club) + staff_rating(w, club)) & 0xFFFF)
    half = int(total / 2)
    result = ((half * 10000 & 0xFFFFFFFF) * 2) & 0xFFFFFFFF
    w.ax, w.dx = result & 0xFFFF, result >> 16


def entry_3b02(w, a, row, col):
    """`3B02(a, row, col)`: the word of the entry a's kind at (row, col - 4), then its count DS:1101[a] at (row, col) if not 0"""
    game, g = w.base(0xD7D2)
    mine = int(game[g & 0xFFFF] + 1 == a)
    colour = (mine << 7) + w.ds[0x0DA2 + int(w.ds[(0xA26A + a) & 0xFFFF] == 0)]
    word = pascal(w.ds, 0x1098 + 4 * w.ds[(0x10C7 + a) & 0xFFFF])
    w.put(w.ds, 0xDD64, colour)
    print_039d(w, word, row, (col - 4) & 0xFFFF)
    count = w.ds[(0x1101 + a) & 0xFFFF]
    if count:
        print_039d(w, str(count).encode(), row, col)


def base_name_795a(w, dest_region, dest_at):
    """`795A(dest)`: the file name DS:D731 up to its first dot (nothing if there is none), at most 15, at `dest`"""
    name = pascal(w.ds, 0xD731)
    at = name.find(b'.')
    store(w.r[dest_region], dest_at, name[:at][:15] if at >= 0 else b'')


def take_key(w):
    ds = w.ds
    if not w.word(ds, 0xDE8E):
        raise RuntimeError('no key left')
    key = w.word(ds, 0xDE90)
    ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
    w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def ask_06e5(w, question):
    """`232A:06E5(question)` as F546 rule 4, for these two questions (short, without "..", not starting with a blank); the screen
    line is not kept here (DS:A336 = 0)"""
    line = b' ' + question + b'? (Y/N) '
    left = (80 - len(line)) // 2
    line = b'\xfe' * left + line + b'\xfe' * (80 - len(line) - left)
    colour = w.ds[0xA2A6]
    w.put(w.ds, 0xDD64, colour)
    screen, at = cell(w, 25, 1, 0xDD58)
    paint(w, at, screen, colour, 80)
    for i, byte in enumerate(line):
        screen[(at + 2 * i) & 0xFFFF] = byte
    found = line.find(b'? (Y/N)') + 1
    if found:
        for offset in (3, 5):
            screen, mark = cell(w, 25, found + offset, 0xDD58)
            paint(w, mark, screen, w.ds[0xA2A7], 1)
    members = bytes(w.ds[0xA2CA:0xA2EA])
    while True:
        take_key(w)
        key = w.ds[0xDE88]
        if members[key >> 3] >> (key & 7) & 1:
            break
    answer = int(bytes([w.ds[0xDE88]]).upper() == b'Y')
    w.ds[0xDE88] = 0
    return answer


def failed_1194(w, stop):
    """`232A:1194(stop)`: 0 without an error in DS:DF02; 1 to try again if the user says so (not asked for the code FFh); else the
    program ends if `stop`, or 0"""
    if not w.word(w.ds, 0xDF02):
        return 0
    if w.word(w.ds, 0xDF02) != 0xFF and ask_06e5(w, w.texts[(0x232A, 0x118A)]):
        return 1
    if stop:
        w.calls.append(['0116'])
    return 0


def save_until_done_0de2(w):
    """`0DE2`: the save `0C3A(0, 0)` again while it fails and the user asks to"""
    while True:
        w.calls.append(['0C3A', 0, 0])
        if w.answers.pop(0) or not failed_1194(w, 0):
            return


def quit_0e40(w):
    """`0E40`: "Are you sure you want to quit"; then, if the game is marked unsaved or the user wants it, the save, and the end"""
    if not ask_06e5(w, w.texts[(0x1B55, 0x0E04)]):
        return
    game, g = w.base(0xD7D2)
    if game[(g + 0xF4) & 0xFFFF] or ask_06e5(w, w.texts[(0x1B55, 0x0E22)]):
        save_until_done_0de2(w)
    w.calls.append(['0116'])
