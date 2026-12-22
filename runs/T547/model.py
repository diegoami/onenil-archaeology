"""T547: plain readings of `232A:052F`, `099B`, `041B`, `07C9`, `039D` and `0203` with what they call."""


class World:
    """The data segment, the screen segment and a segment of pictures and strings (64 KiB each), writable."""

    def __init__(self, ds, screen, data):
        self.ds, self.screen, self.data = bytearray(ds), bytearray(screen), bytearray(data)
        self.calls = []

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF


def decode_052f(w, screen_at, picture):
    """`052F` through `24BC:0000`: a stored screen is a start cell (from 1), a height, a width and row by row tokens: a character
    (written with the current attribute), FFh and a new attribute, or 0 and a count (the last cell again, that many times)."""
    d = w.data
    at = (screen_at + 2 * ((w.word(d, picture) - 1) & 0xFFFF)) & 0xFFFF
    height, width = d[(picture + 2) & 0xFFFF], 2 * d[(picture + 3) & 0xFFFF]
    src, attribute, last = picture + 4, 0, 0
    budget = 4000                                                   # more tokens than any case has: a reading that does not end is stopped
    for _ in range(height):
        end = (at + width) & 0xFFFF
        while at != end:
            budget -= 1
            if budget < 0:
                raise RuntimeError('the decoder does not end')
            token = d[src & 0xFFFF]
            src += 1
            while token == 0xFF and budget >= 0:
                budget -= 1
                attribute = d[src & 0xFFFF]
                token = d[(src + 1) & 0xFFFF]
                src += 2
            if token:
                last = token | attribute << 8
                w.put(w.screen, at, last)
                at = (at + 2) & 0xFFFF
            else:
                attribute = last >> 8
                for _ in range(d[src & 0xFFFF]):
                    w.put(w.screen, at, last)
                    at = (at + 2) & 0xFFFF
                src += 1
        at = (at - width + 0xA0) & 0xFFFF


def cell(screen_at, row, col):
    """the offset of a cell, rows and columns from 1"""
    return (screen_at + 160 * row + 2 * col - 162) & 0xFFFF


def paint(w, at, attribute, count):
    """`24BC:034B`: the attribute byte of `count` cells"""
    for i in range(count):
        w.screen[(at + 2 * i + 1) & 0xFFFF] = attribute & 0xFF


def text(w, at, string):
    """`24BC:0277`: the characters of a string, the attributes left alone"""
    for i, byte in enumerate(string):
        w.screen[(at + 2 * i) & 0xFFFF] = byte


def pascal(buf, at):
    return bytes(buf[(at + 1 + i) & 0xFFFF] for i in range(buf[at & 0xFFFF]))


def print_039d(w, screen_at, col, row, string_at):
    """`039D`: a string at (row, col) in the colour of the byte DS:DD64."""
    string = pascal(w.data, string_at)
    at = cell(screen_at, row & 0xFF, col & 0xFF)
    paint(w, at, w.ds[0xDD64], len(string))
    text(w, at, string)


def print_041b(w, screen_at, col, row, string_at, colour):
    """`041B`: as `039D`, after the colour has been stored in the word DS:DD64."""
    w.put(w.ds, 0xDD64, colour & 0xFF)
    print_039d(w, screen_at, col, row, string_at)


def bar_0203(w, row, col, count):
    """`0203`: `count` cells at (row, col) of the screen at [DS:DD5C] get the attribute 70h."""
    at = (w.word(w.ds, 0xDD5C) + 2 * col + 160 * row - 162) & 0xFFFF
    paint(w, at, 0x70, count)


def number_07c9(w, value, dest):
    """`07C9`: the decimal string of a signed 32-bit number, at most 20 characters, stored at `dest` of the data segment (where the cases put the variable)."""
    string = str(value - (1 << 32) if value & 0x80000000 else value).encode()[:20]
    w.ds[dest:dest + 1 + len(string)] = bytes([len(string)]) + string


def take_key(w):
    """`24BC:0C17`: the first key of the queue (its count DS:DE8E, its words from DS:DE90), or the waiting key DS:DE8C."""
    ds = w.ds
    if w.word(ds, 0xDE8E):
        key = w.word(ds, 0xDE90)
        ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
        w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    else:
        key = w.word(ds, 0xDE8C)
        w.put(ds, 0xDE8C, 0)
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def read_099b(w):
    """`099B`: take keys until one is not CDh; each CDh first calls `0869` (the screen print), which returns at once when the
    word DS:F872 is C8h and otherwise asks the printer status (answered "not ready" here, so it returns too)."""
    for _ in range(64):                      # the queue holds ten keys: a reading that does not end is stopped here
        take_key(w)
        if w.ds[0xDE88] != 0xCD:
            return
        if w.word(w.ds, 0xF872) != 0xC8:
            w.calls.append('126D')
    raise RuntimeError('the key read does not end')
