"""T575: plain readings of `24BC:0784`, `0802`, `0AD8`, `0E82`, `101C`, `26C9:0C9C`, `0CFB`, `1827`, `1843` and `190A`."""


class World:
    """The data segment, the screen segment and a segment of strings, writable; the port accesses made."""

    def __init__(self, ds, screen, data, texts, ports):
        self.ds, self.screen, self.data = bytearray(ds), bytearray(screen), bytearray(data)
        self.texts, self.ports, self.io, self.al = texts, ports, [], None

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF


def pascal(buf, at, limit=255):
    return bytes(buf[(at + 1 + i) & 0xFFFF] for i in range(min(buf[at & 0xFFFF], limit)))


def store(buf, at, string):
    buf[at:at + 1 + len(string)] = bytes([len(string)]) + string


def signed16(v):
    return v - 0x10000 if v & 0x8000 else v


def keyboard_0ad8(w):
    """The keyboard interrupt: the scan code is read and acknowledged, the key's flag at DS:DEA3 set or cleared, and for a key
    pressed the character of DS:A33F (the second table with Shift) put in DS:DE8C, plus 200h with Alt and 100h with Ctrl."""
    ds = w.ds
    scan, control = w.ports[0x60], w.ports[0x61]
    w.io += [['in', 0x60, scan], ['in', 0x61, control], ['out', 0x61, control | 0x80], ['out', 0x61, control]]
    w.put(ds, 0xDEFE, scan)
    if scan & 0x7F <= 0x56:
        if scan >= 0x80:
            ds[0xDEA3 + (scan & 0x7F)] = 0
        else:
            ds[0xDEA3 + scan] = 1
            toggle = {0x3A: 0xA3EC, 0x45: 0xA3ED, 0x46: 0xA3EF, 0x52: 0xA3EE}.get(scan)
            if toggle:
                ds[toggle] = int(not ds[toggle])
            shift = int(bool(ds[0xDEA3 + 0x2A] or ds[0xDEA3 + 0x36]))
            if 0x47 <= scan <= 0x53:
                shift = 0
            elif ds[0xA3EC] and 0x61 <= ds[0xA33F + scan] <= 0x7A:
                shift = int(not shift)
            char = ds[0xA33F + 0x56 * shift + scan]
            if char:
                w.put(ds, 0xDE8C, char + (0x200 if ds[0xDEA3 + 0x38] else 0) + (0x100 if ds[0xDEA3 + 0x1D] else 0))
    w.io.append(['out', 0x20, 0x20])


def status_line(w, attribute, string):
    """`24BC:05C8` as F558 rule 3"""
    string = string[:80]
    width = w.ds[0xE0DC]
    if w.ds[0xE0DE]:
        line = string[:width].ljust(width, b' ')
    else:
        room = signed16((width - len(string)) & 0xFFFF)
        blank = b' ' * (room >> 1) if room >= 2 else b''
        line = (blank + string + blank)[:80]
        if len(line) < width:
            line = (line + b' ')[:80]
    if w.word(w.ds, 0xF872) <= 0x19:
        at = (w.word(w.ds, 0xDE1E) + 2 * w.word(w.ds, 0xDE82) - 2) & 0xFFFF
        for i, byte in enumerate(line):
            w.screen[(at + 2 * i + 1) & 0xFFFF] = attribute & 0xFF
        for i, byte in enumerate(line):
            w.screen[(at + 2 * i) & 0xFFFF] = byte


def keep_line(w, restore):
    """`0568` / `0598`"""
    if not w.ds[0xA336] or w.word(w.ds, 0xF872) != 0x19:
        return
    line = (w.word(w.ds, 0xDE1E) + 2 * w.word(w.ds, 0xDE82) - 2) & 0xFFFF
    if restore:
        block = bytes(w.ds[0xF878:0xF878 + 160])
        for i, byte in enumerate(block):
            w.screen[(line + i) & 0xFFFF] = byte
    else:
        w.ds[0xF878:0xF878 + 160] = bytes(w.screen[(line + i) & 0xFFFF] for i in range(160))


def take_key(w):
    ds = w.ds
    if not w.word(ds, 0xDE8E):
        raise RuntimeError('no key left')
    key = w.word(ds, 0xDE90)
    ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
    w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def error_066f(w, message):
    """`24BC:066F` as F558 rule 4"""
    keep_line(w, False)
    status_line(w, 0x4F, b'ERROR: ' + message[:80])
    take_key(w)
    keep_line(w, True)


def ask_0784(w, question_at):
    """`0784(question)`: the question and "? (Y/N)" on the status line in the colour DS:A335, then keys until Y, y, N, n or code 1;
    AL = 1 for Y or y; the line is put back"""
    question = pascal(w.data, question_at, 80)
    keep_line(w, False)
    status_line(w, w.ds[0xA335], (question + w.texts[(0x24BC, 0x077C)])[:255])
    for _ in range(64):
        take_key(w)
        if w.ds[0xDE88] in (1, ord('N'), ord('Y'), ord('n'), ord('y')):
            break
    else:
        raise RuntimeError('no answer')
    w.al = int(bytes([w.ds[0xDE88]]).upper() == b'Y')
    keep_line(w, True)


MESSAGES = {2: None, 3: 0x0D92, 5: 0x0DA1, 8: 0x0DB4, 0x25: 0x0DC6, 0x64: 0x0DD2, 0x65: 0x0DFC, 0x96: 0x0E09, 0x98: 0x0E21,
            0x99: 0x0E32, 0x9C: 0x0E42, 0xA0: 0x0E52, 0xA1: 0x0E65}


def error_0e82(w, name_at, code):
    """`0E82(name, code)`: the message of an error code on the status line, if DS:A3F1 allows; nothing for 0 and 1"""
    name = pascal(w.data, name_at, 80)
    if not w.ds[0xA3F1] or code in (0, 1):
        return
    if code == 2:
        error_066f(w, (name + w.texts[(0x24BC, 0x0D87)])[:255])
    elif code in MESSAGES:
        error_066f(w, w.texts[(0x24BC, MESSAGES[code])])
    else:
        error_066f(w, w.texts[(0x24BC, 0x0E77)] + str(code).encode())


def decimal(value):
    """a signed 32-bit number as text"""
    return str(value - (1 << 32) if value & 0x80000000 else value).encode()


def number_0802(w, value, dest_at):
    """`0802(value)`: the number's text, at most 15, at `dest`"""
    store(w.ds, dest_at, decimal(value)[:15])


def record_101c(w, record_at):
    """`101C(record)`: DOS's answer in a register record: with carry (bit 0 of the flags word at +12h) the code to DS:DF02 and no
    handle, else the handle to DS:DF04"""
    ax = w.word(w.data, record_at)
    if w.word(w.data, record_at + 0x12) & 1:
        w.put(w.ds, 0xDF04, 0)
        w.put(w.ds, 0xDF02, ax)
    else:
        w.put(w.ds, 0xDF02, 0)
        w.put(w.ds, 0xDF04, ax)


def copy(s, index, count):
    index = max(index, 1)
    return s[index - 1:index - 1 + max(count, 0)]


def insert_0c9c(w, source_at, dest_at, maxlen, index):
    """`0C9C`, Pascal's Insert(source, dest, index): an index below 1 is 1; at most 255, then cut to the destination's size"""
    source, s = pascal(w.data, source_at), pascal(w.data, dest_at)
    index = max(signed16(index), 1)
    joined = (copy(s, 1, index - 1) + source)[:255]
    joined = (joined + copy(s, index, 255))[:255]
    store(w.data, dest_at, joined[:maxlen & 0xFF])                  # the string store takes the low byte of the size


def delete_0cfb(w, s_at, index, count):
    """`0CFB`, Pascal's Delete(s, index, count): nothing unless count is above 0 and the index 1 .. 255"""
    index, count = signed16(index), signed16(count)
    if count <= 0 or not 0 < index <= 255:
        return
    s = pascal(w.data, s_at)
    store(w.data, s_at, (copy(s, 1, index - 1) + copy(s, index + min(count, 255), 255))[:255])


def digits_1843(w, value, base, end):
    """`1843`: the digits of an unsigned 32-bit number written backwards from `end`; AH..: returns (start, length)"""
    out = bytearray()
    while True:
        value, d = divmod(value, base)
        out.insert(0, (0x30 + d + (7 if 0x30 + d >= 0x3A else 0)) & 0xFF)
        if not value:
            break
    start = (end - len(out)) & 0xFFFF
    w.data[start:start + len(out)] = out
    return start, len(out)


def signed_1827(w, value, end):
    """`1827`: a signed 32-bit number in decimal, '-' first"""
    negative = value & 0x80000000
    start, length = digits_1843(w, (-value & 0xFFFFFFFF) if negative else value, 10, end)
    if negative:
        start = (start - 1) & 0xFFFF
        w.data[start] = 0x2D
        length += 1
    return start, length


def str_190a(w, value, width, dest_at, maxlen):
    """`190A`, Pascal's Str(value: width): right-aligned in `width`, both cut to `maxlen`"""
    text = decimal(value)
    width, maxlen = signed16(width), signed16(maxlen)
    width = min(width, maxlen)
    length = min(len(text), maxlen)
    total = max(width, length)
    store(w.data, dest_at, b' ' * (total - length) + text[:length])
