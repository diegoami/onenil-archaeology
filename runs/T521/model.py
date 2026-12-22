"""T521: plain readings of `0AB9:8973`, `8B0B`, `1998:0B9E`, `1B55:4C4A`, `4D0C` and `4DC2` with what they call."""


class World:
    """The data segment and the regions its pointers name (see the oracle), writable."""

    def __init__(self, ds, regions, pointers, texts):
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}
        self.at, self.texts = pointers, texts
        self.df, self.ax = 0, None

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF

    def base(self, variable):
        region, offset = self.at[variable]
        return self.r[region], offset

    def p8(self, pid, field):
        buf, base = self.base(0xD7BA)
        return buf[(base + 8 * pid + field) & 0xFFFF]

    def p15(self, pid, field):
        buf, base = self.base(0xD7BE)
        return buf[(base + 15 * pid + field) & 0xFFFF]

    def club(self, number, field):
        buf, base = self.base(0xD7C2)
        return buf[(base + 62 * (number - 1) + field) & 0xFFFF]


def signed8(v):
    return v - 0x100 if v >= 0x80 else v


def signed(v):
    return v - 0x10000 if v >= 0x8000 else v


def bit(n, value):
    """`24BC:0259`"""
    return (value >> (n - 1)) & 1


def pascal(buf, at):
    return bytes(buf[(at + 1 + i) & 0xFFFF] for i in range(buf[at & 0xFFFF]))


def cell(w, row, col):
    buf, base = w.base(0xDD5C)
    return buf, (base + 160 * row + 2 * col - 162) & 0xFFFF


def paint(w, row, col, attribute, count):
    screen, at = cell(w, row, col)
    for i in range(count):
        screen[(at + 2 * i + 1) & 0xFFFF] = attribute & 0xFF


def print_039d(w, string, row, col):
    """`232A:039D`: the string at (row, col) of the buffer [DS:DD5C], in the colour of the byte DS:DD64"""
    paint(w, row & 0xFF, col & 0xFF, w.ds[0xDD64], len(string))
    screen, at = cell(w, row & 0xFF, col & 0xFF)
    for i, byte in enumerate(string):
        screen[(at + 2 * i) & 0xFFFF] = byte


def print_041b(w, colour, string, row, col):
    w.put(w.ds, 0xDD64, colour & 0xFF)
    print_039d(w, string, row, col)


def right_0283(w, string, row, col):
    """`232A:0283`: the string ending at (row, col); leaves the direction flag set if it is not empty"""
    row &= 0xFF
    col &= 0xFF
    paint(w, row, col - len(string) + 1, w.ds[0xDD64], len(string))
    screen, at = cell(w, row, col)
    for byte in reversed(string):
        screen[at] = byte
        at = (at - 2) & 0xFFFF
    if string:
        w.df = 1


def side_slot_8973(w, pid):
    """`0AB9:8973(id)`: his place 1 .. 11 among his club's first eleven words, plus 11 if the club is not the word DS:D6E6; 0 if not there"""
    club = w.p8(pid, 0)
    buf, base = w.base(0xD7C2)
    slot = 0
    for k in range(1, 12):
        if w.word(buf, base + 62 * (club - 1) + 2 * k - 2) == pid:
            slot = k
    if slot:
        slot += w.ds[0x0D56 + int(club == w.word(w.ds, 0xD6E6))]
    return slot


def mark_8a0f(w, man):
    """`0AB9:8A0F(b)`: in a match with b set "Protect zone", else the word of DS:0B5A + 11 b"""
    if w.ds[0x0D91] and man:
        string = w.texts[(0x0AB9, 0x8A02)]
    else:
        string = pascal(w.ds, 0x0B5A + 11 * man)
    print_039d(w, string, 0x12, 0x13)


def marking_8a62(w, pid):
    """`0AB9:8A62`: the marking row, for the positions 2 and up"""
    if w.p8(pid, 6) < 2:
        return
    if bit(7, w.p15(pid, 0x0B)):
        print_039d(w, w.texts[(0x0AB9, 0x8A53)], 0x12, 0x13)
        print_039d(w, b'P', 0x12, 0x23)
    else:
        mark_8a0f(w, bit(8, w.club(w.p8(pid, 0), 0x39)))


def colour_724a(w, pid, position):
    """`1B55:724A(id, position)`: 6 when the byte p15[8] is 0, 5 or 4 by the flags of p15[0xB], else the position's colour DS:8708"""
    flags = w.p15(pid, 0x0B)
    if not w.p15(pid, 8):
        return 6
    if bit(8, flags) or bit(6, flags):
        return 5
    if bit(2, flags):
        return 4
    return w.ds[(0x8708 + position) & 0xFFFF]


def name_44dc(w, pid):
    index, i = w.base(0xD7A6)
    text, t = w.base(0xD7A2)
    start, end = w.word(index, i + 2 * pid), w.word(index, i + 2 * pid + 2)
    return bytes(text[(t + start + k) & 0xFFFF] for k in range(min((end - start) & 0xFF, 10)))


def instructions_8b0b(w, pid):
    """`0AB9:8B0B(id)`: the four instruction rows, the marking row or the man marked"""
    keeper = w.p8(pid, 6) == 0
    saved = bytes(w.ds[0x8608:0x8708])
    if keeper:
        w.ds[0x8608:0x8628] = w.ds[0x0B70:0x0B90]
        w.ds[0x8648:0x8668] = w.ds[0x0B90:0x0BB0]
    for i in range(1, 5):
        own = bit(i + 4, w.p15(pid, 0x0A))
        b = bit(i, w.p15(pid, 0x0A) if own else w.club(w.p8(pid, 0), 0x39))
        print_039d(w, pascal(w.ds, 0x85E8 + 32 * i + 16 * b), i + 13, 0x13)
        if own:
            print_039d(w, b'P', i + 13, 0x23)
    slot = side_slot_8973(w, pid) if w.ds[0x0D91] else 0
    if not slot or not w.word(w.ds, 25 * slot + 0xCD03):
        marking_8a62(w, pid)
    else:
        entry = 25 * slot + 0xCCEF
        before = w.word(w.ds, 0xDD64)
        man = w.word(w.ds, entry + 0x14)
        position = w.p8(man, 6)
        print_041b(w, colour_724a(w, man, position), name_44dc(w, man), 0x12, 0x13)
        print_039d(w, bytes([w.ds[(0x8716 + position) & 0xFFFF]]), 0x12, 0x21)
        if bit(7, w.p15(pid, 0x0B)):
            print_041b(w, before, b'P', 0x12, 0x23)
    if keeper:
        w.ds[0x8608:0x8708] = saved


def average_5634(goals, games):
    """`1B55:5634`: goals / max(games, 1) with two decimals"""
    value = goals * 100 // max(games, 1) if goals else 0
    return f'{value // 100}.{value % 100:02d}'.encode()[:10]


def average_0b9e(w, outfield, goals, games, row, col):
    """`1998:0B9E`: the average, in brackets when the flag (the first position) is 0, right-aligned at (row, col)"""
    text = average_5634(goals, games)
    if not outfield:
        text = b'(' + text + b')'
    right_0283(w, text, row, col)


def unavailable_4f89(w, pid):
    flags = w.p15(pid, 0x0B)
    return int(pid == 0 or signed8(w.p15(pid, 8)) < 1 or any(bit(n, flags) for n in (8, 6, 2, 3)))


def side_4e81(w, pid):
    return w.ds[(0x129E + 14 * w.ds[0x12BA + pid % 3] + w.p8(pid, 7)) & 0xFFFF]


def out_of_place_4f05(w, pid):
    position, first = w.p8(pid, 6), w.p8(pid, 7)
    wrong = (3, 7, 10) if side_4e81(w, pid) else (4, 8, 11)
    return int(position in wrong or (position == 0) != (first == 0))


def worth_4b4a(w, pid):
    """`1B55:4B4A(id, 1)`, as `4C4A` calls it: 0 if unavailable, else rating and fitness, 0 .. 256, halved out of place"""
    if unavailable_4f89(w, pid):
        return 0
    value = w.p8(pid, 4) - 0x3E + signed8(w.p15(pid, 8))
    if signed8(w.p15(pid, 6)) < 0x20:
        value += signed8(w.p15(pid, 6))
    elif w.p8(pid, 7) == 0:
        value -= int(value / w.ds[0x1287])
    value = max(0, min(value, 0x100))
    if out_of_place_4f05(w, pid):
        value //= 2
    return value


def rating_4c4a(w, pid, row, col):
    """`1B55:4C4A(id, row, col)`: the rating as a word under a bar of up to 16 cells"""
    r = min(worth_4b4a(w, pid) >> 4, 16)
    if not r and unavailable_4f89(w, pid):
        print_039d(w, w.texts[(0x1B55, 0x4C2D)], row, col)
    elif w.p8(pid, 1) < 18:
        print_039d(w, w.texts[(0x1B55, 0x4C38)], row, col)
    else:
        print_039d(w, pascal(w.ds, 0x8A0C + 16 * w.ds[(r - 0x6C72) & 0xFFFF]), row, col)
        paint(w, row, col, 0x70, r)


def band_4d0c(w, value, row, col):
    """`1B55:4D0C(value, row, col)`: a signed value in eight bands: the word in the colour 6 and a bar as long as the band"""
    band = 1 + sum(signed(value) >= limit for limit in (-50, 0, 20, 40, 80, 150, 300))
    print_041b(w, 6, pascal(w.ds, 0x8A0C + 16 * w.ds[0x1287 + band]), row, col)
    paint(w, row, col, 0x70, band)


def look_4dc2(w, pid):
    """`1B55:4DC2(id)`: the byte [DS:D7A2] + id modulo 6 plus DS:1290 of the first position"""
    text, t = w.base(0xD7A2)
    w.ax = (text[(t + pid) & 0xFFFF] % 6 + w.ds[(0x1290 + w.p8(pid, 7)) & 0xFFFF]) & 0xFFFF
