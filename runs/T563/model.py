"""T563: plain readings of `232A:0FD7`, `0555`, `1208`, `24BC:042B`, `0637`, `066F`, `11E1`, `26B8:0000`, `003E`, `26C9:0B91` and `0E1F`."""


class World:
    """The data segment, the screen segment and a segment of strings and variables, writable; the DOS calls made."""

    def __init__(self, ds, screen, data, answer, found):
        self.ds, self.screen, self.data = bytearray(ds), bytearray(screen), bytearray(data)
        self.answer, self.found, self.calls, self.df, self.ax, self.dx, self.dta = answer, found, [], 0, None, None, None

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF


def signed(v):
    v &= 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def pascal(buf, at, limit):
    return bytes(buf[(at + 1 + i) & 0xFFFF] for i in range(min(buf[at & 0xFFFF], limit)))


def move_list(w, cursor_at, top_at, page, count):
    """`0FD7(cursor byte, top word, page, count)`: the list of `count` lines shown `page` at a time, moved by the key DS:DE88."""
    cursor, top = w.data[cursor_at], w.word(w.data, top_at)
    index = (cursor + top - 1) & 0xFFFF
    key = w.ds[0xDE88]

    def set_(c, t):
        w.data[cursor_at] = c & 0xFF
        w.put(w.data, top_at, t)

    if key == 6:
        if index < count:
            set_(cursor + 1, top) if cursor != page else set_(cursor, top + 1)
    elif key == 5:
        if index > 1:
            set_(cursor - 1, top) if cursor != 1 else set_(cursor, top - 1)
    elif key == 0x0B:
        if top > 1:
            set_(cursor, top - page) if (page + 1) & 0xFFFF <= top else set_(cursor, 1)
        else:
            set_(1, top)
    elif key == 0x0C:
        if (top + page - 1) & 0xFFFF < count:
            set_(cursor, top + page) if (2 * page + top) & 0xFFFF <= count else set_(cursor, count - page + 1)
        else:
            set_(min(count, page), top)
    elif key == 9:
        set_(1, 1)
    elif key == 0x0A:
        set_(min(page, count), max(1, count - page + 1))


def step_042b(w, at, low, high, delta):
    """`042B(variable, low, high, delta)`: a signed word stepped around the range low .. high"""
    moved = signed(w.word(w.data, at) + delta)
    if signed(delta) > 0:
        value = moved if moved <= signed(high) else moved - signed(high) + signed(low) - 1
    else:
        value = moved if moved >= signed(low) else moved + signed(high) - signed(low) + 1
    w.put(w.data, at, value)


def paint(w, at, attribute, count):
    for i in range(count):
        w.screen[(at + 2 * i + 1) & 0xFFFF] = attribute & 0xFF


def text(w, at, string):
    for i, byte in enumerate(string):
        w.screen[(at + 2 * i) & 0xFFFF] = byte


def cell(screen_at, row, col):
    return (screen_at + 160 * row + 2 * col - 162) & 0xFFFF


def box_0555(w, row, string_at, screen_at):
    """`0555(row, string, pointer)`: a blank either side, centred in 80 cells filled with FEh, in the colour DS:A2A6 (82h if the
    line holds ".."); the two letters of "? (Y/N)" get the colour DS:A2A7."""
    line = pascal(w.data, string_at, 80)
    if line[:1] != b' ':
        line = (b' ' + line)[:80]
    line = (line + b' ')[:80]
    left = (80 - len(line)) // 2
    line = b'\xfe' * left + line + b'\xfe' * (80 - len(line) - left)
    colour = 0x82 if b'..' in line else w.ds[0xA2A6]
    w.put(w.ds, 0xDD64, colour)
    at = cell(screen_at, row, 1)
    paint(w, at, colour, 80)
    text(w, at, line)
    found = line.find(b'? (Y/N)') + 1
    if found:
        for offset in (3, 5):
            paint(w, cell(screen_at, row, found + offset), w.ds[0xA2A7], 1)


def status_line(w, attribute, string):
    """`24BC:05C8(attribute, string)`: the string fitted to DS:E0DC columns (padded on the right if DS:E0DE is set, else centred)
    and written on the line DS:DE82 of the screen [DS:DE1E], if DS:F872 is at most 25."""
    string = string[:80]
    width = w.ds[0xE0DC]
    if w.ds[0xE0DE]:
        line = string[:width].ljust(width, b' ')
    else:
        room = signed(width - len(string))
        blank = b' ' * (room >> 1) if room >= 2 else b''
        line = (blank + string + blank)[:80]
        if len(line) < width:
            line = (line + b' ')[:80]
    if w.word(w.ds, 0xF872) <= 0x19:
        at = (w.word(w.ds, 0xDE1E) + 2 * w.word(w.ds, 0xDE82) - 2) & 0xFFFF
        paint(w, at, attribute, len(line))
        text(w, at, line)


def note_0637(w, string_at):
    """`0637(message)`: the status line in the colour DS:A334"""
    status_line(w, w.ds[0xA334], pascal(w.data, string_at, 80))


def move_line(w, source, source_at, target, target_at):
    """`01C2` on 160 bytes: forwards if the source offset is above the target's, else backwards, which leaves DF set."""
    w.df = 0 if source_at > target_at else 1
    block = bytes(source[(source_at + i) & 0xFFFF] for i in range(160))
    for i, byte in enumerate(block):
        target[(target_at + i) & 0xFFFF] = byte


def keep_line(w, restore):
    """`0568` / `0598`: the screen line kept at DS:F878 and put back, if DS:A336 and DS:F872 = 25"""
    if not w.ds[0xA336] or w.word(w.ds, 0xF872) != 0x19:
        return
    line = (w.word(w.ds, 0xDE1E) + 2 * w.word(w.ds, 0xDE82) - 2) & 0xFFFF
    if restore:
        move_line(w, w.ds, 0xF878, w.screen, line)
    else:
        move_line(w, w.screen, line, w.ds, 0xF878)


def take_key(w):
    ds = w.ds
    if not w.word(ds, 0xDE8E):
        raise RuntimeError('no key left')
    key = w.word(ds, 0xDE90)
    ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
    w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def error_066f(w, string_at):
    """`066F(message)`: "ERROR: " and the message on the status line in the colour 4Fh, a key waited for, the line put back"""
    message = pascal(w.data, string_at, 80)
    keep_line(w, False)
    w.df = 0
    status_line(w, 0x4F, b'ERROR: ' + message)
    take_key(w)
    keep_line(w, True)


def read_11e1(w, segment, offset, count):
    """`11E1(buffer, count)`: DOS reads `count` bytes from the handle DS:DF04 (nothing if either is 0); DS:DF00 gets the count
    read (the request unless DOS answers a smaller number that is not 0), DS:DF02 the code on carry."""
    handle = w.word(w.ds, 0xDF04)
    if not count or not handle:
        return
    w.calls.append(['3F', handle, count, segment, offset])
    answer, carry = w.answer
    w.put(w.ds, 0xDF00, count)
    if carry:
        w.put(w.ds, 0xDF02, answer)
    if answer and answer < count:
        w.put(w.ds, 0xDF00, answer)


def found_0058(w, dta_at):
    """`26B8:0058`: on carry the code goes to DS:F924; else the name DOS left at DTA+1Eh is made a Pascal string there, F924 = 0"""
    answer, carry = w.answer
    if carry:
        w.put(w.ds, 0xF924, answer)
        return
    at = (dta_at + 0x1E) & 0xFFFF
    name = w.found
    w.data[at:at + 1 + len(name)] = bytes([len(name)]) + name
    w.put(w.ds, 0xF924, 0)


def dos_name(w, dta_at):
    """DOS writes the found name, zero-ended, into the DTA"""
    if not w.answer[1] and w.found is not None:
        w.data[dta_at + 0x1E:dta_at + 0x1F + len(w.found)] = w.found + b'\0'


def find_first(w, name_at, attributes, segment, dta_at):
    """`26B8:0000(name, attributes, dta)`: set the DTA, find first (the name cut to 79), convert what was found"""
    w.calls.append(['1A', segment, dta_at])
    w.calls.append(['4E', attributes, pascal(w.data, name_at, 0x4F).split(b'\0')[0].hex()])
    dos_name(w, dta_at)
    found_0058(w, dta_at)


def find_next(w, segment, dta_at):
    w.calls.append(['1A', segment, dta_at])
    w.calls.append(['4F'])
    dos_name(w, dta_at)
    found_0058(w, dta_at)


def copy_0b91(w, dest_at, source_at, index, count):
    """`0B91`, Pascal's Copy(source, index, count) into the string at `dest_at`"""
    length = w.data[source_at]
    index = signed(index) if signed(index) > 0 else 1
    taken = 0 if index > length else min(length - index + 1, max(signed(count), 0))
    piece = bytes(w.data[(source_at + index + i) & 0xFFFF] for i in range(taken))
    w.data[dest_at:dest_at + 1 + taken] = bytes([taken]) + piece


def set_bit_0e1f(w, ax, dx):
    """`0E1F`: AL = the element, AH = the bit to rotate, DL = the set's size in bytes, DH = its first byte: AL = the element's mask
    and DX = its byte; outside the set DX = 0 and AX = 0 or FFFFh by the sign of AX."""
    al, ah = ax & 0xFF, ax >> 8
    at = (al >> 3) - (dx >> 8)
    if at < 0 or at >= dx & 0xFF:
        w.ax, w.dx = (0xFFFF if ax >= 0x8000 else 0), 0
        return
    k = al & 7
    w.ax, w.dx = ah << 8 | ((ah << k | ah >> (8 - k)) & 0xFF), at
