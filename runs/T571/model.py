"""T571: plain readings of `232A:0C5C` (with `09BF`, `0A60`, `0BBA`), `0167` and `0E60`."""
import hashlib


class World:
    """The data segment, the screen segment and the segment of the edited string, writable."""

    def __init__(self, ds, screen, data):
        self.ds, self.screen, self.data = bytearray(ds), bytearray(screen), bytearray(data)
        self.writes, self.frames = [], []

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF


def upper(c):
    """`26C9:1986`"""
    return c - 0x20 if 0x61 <= c <= 0x7A else c


def copy(s, index, count):
    """`26C9:0B91`"""
    index = max(index, 1)
    return s[index - 1:index - 1 + max(count, 0)]


class Field:
    """One edit: the string at `at` of the data segment of strings, `maxlen` characters, a window of `width` cells at (row, column)."""

    def __init__(self, w, at, maxlen, column, end, row):
        self.w, self.at, self.maxlen, self.column, self.row = w, at, maxlen & 0xFF, column & 0xFF, row
        self.width = ((end & 0xFF) - self.column) & 0xFF
        self.pos, self.scroll = 1, 1

    def get(self):
        d = self.w.data
        return bytes(d[(self.at + 1 + i) & 0xFFFF] for i in range(d[self.at]))

    def set(self, s):
        self.w.data[self.at:self.at + 1 + len(s)] = bytes([len(s)]) + s

    def print(self, string, column):
        """`232A:039D` on the buffer [DS:DD58]"""
        w = self.w
        at = (w.word(w.ds, 0xDD58) + 160 * (self.row & 0xFF) + 2 * (column & 0xFF) - 162) & 0xFFFF
        for i, byte in enumerate(string):
            w.screen[(at + 2 * i + 1) & 0xFFFF] = w.ds[0xDD64]
            w.screen[(at + 2 * i) & 0xFFFF] = byte

    def draw(self):
        """`0A60`: the window from max(1, position - width + 1), the rest shaded, a blank at the end of a short string"""
        w = self.w
        w.put(w.ds, 0xDD64, 6)
        w.data[(self.at + 1) & 0xFFFF] = upper(w.data[(self.at + 1) & 0xFFFF])
        self.scroll = max(1, self.pos - self.width + 1) & 0xFF
        s = self.get()
        if s:
            self.print(copy(s, self.scroll, self.width), self.column)
        if len(s) < self.width:
            self.print(b'\xb1' * (self.width - len(s)), self.column + len(s))
        if len(s) < self.pos:
            self.print(b' ', min(self.column + self.width - 1, self.column + len(s)))

    def put_char(self, c):
        """`0BBA`: insert (in insert mode, or past the end) while the string is below the maximum, else overwrite"""
        s = self.get()
        if self.maxlen > self.pos and (self.w.ds[0xA332] or len(s) < self.pos) and len(s) < self.maxlen:
            self.set((copy(s, 1, self.pos - 1) + bytes([c]) + copy(s, self.pos, 255))[:255])
        else:
            self.w.data[(self.at + self.pos) & 0xFFFF] = c
        if self.maxlen == self.pos:
            self.w.data[self.at] = self.maxlen

    def delete(self):
        s = self.get()
        self.set(copy(s, 1, self.pos - 1) + copy(s, self.pos + 1, 255))

    def key(self, code, first):
        data = self.w.data
        if 0x20 <= code <= 0x7E:
            if first:
                self.set(bytes([upper(code)]))
            else:
                self.put_char(upper(code) if data[(self.at + self.pos - 1) & 0xFFFF] == 0x20 else code)
            if self.maxlen > self.pos:
                self.pos += 1
        elif code == 0x0E:
            self.delete()
        elif code == 0x0F:
            if self.pos > 1:
                self.pos -= 1
            self.delete()
        elif code == 1:
            self.set(self.saved)
        elif code == 0x0D:
            self.w.ds[0xA332] = int(not self.w.ds[0xA332])
        elif code == 7:
            if self.pos > 1:
                self.pos -= 1
                if data[self.at] == self.pos and data[(self.at + self.pos) & 0xFFFF] == 0x20:
                    data[self.at] -= 1
        elif code == 8:
            if self.maxlen > self.pos:
                if data[self.at] + 1 == self.pos:
                    self.put_char(0x20)
                self.pos += 1
        elif code == 9:
            self.pos = 1
        elif code == 0x0A:
            self.pos = min(data[self.at] + 1, self.maxlen)

    def edit(self, take_key):
        """`0C5C`: draw, wait, take a key and apply it, until Escape (1) or Return (2); then trim the blanks at the end"""
        ds = self.w.ds
        self.saved = self.get()
        first = True
        for _ in range(64):
            self.draw()
            cursor = (self.column + self.pos - self.scroll) & 0xFFFF
            self.w.frames.append([hashlib.sha256(bytes(self.w.screen)).hexdigest(), self.row & 0xFFFF, cursor])
            take_key(self.w)
            code = ds[0xDE88]
            self.key(code, first)
            first = False
            if ds[0xDE88] in (1, 2):
                break
        else:
            raise RuntimeError('the field does not end')
        data = self.w.data
        while data[self.at] and data[(self.at + data[self.at]) & 0xFFFF] == 0x20:
            data[self.at] -= 1
        self.pos = 1
        self.draw()
        if ds[0xDE88] == 1:
            ds[0xDE88] = 0


def take_key(w):
    """`099B` with the queue of `0C17` (no key CDh in these cases)"""
    ds = w.ds
    if not w.word(ds, 0xDE8E):
        raise RuntimeError('no key left')
    key = w.word(ds, 0xDE90)
    ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
    w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def field_0c5c(w, at, maxlen, column, end, row):
    Field(w, at, maxlen, column, end, row).edit(take_key)


def blink_09bf(w, row, column, ticks):
    """`09BF(row, column)`: until a key waits, the cell shows the cursor (character 2, bright on its background) while the clock
    divided by 3 is even and the saved word while it is odd; then the saved word is put back"""
    at = (w.word(w.ds, 0xDD58) + 160 * row + 2 * column - 162) & 0xFFFF
    saved = w.word(w.screen, at)
    cursor = saved & 0xF000 | 0x0F02
    for tick in ticks:
        word = saved if (tick & 0xFFFF) // 3 & 1 else cursor
        w.put(w.screen, at, word)
        w.writes.append([at, word])
    w.put(w.screen, at, saved)
    w.writes.append([at, saved])
    w.put(w.ds, 0xDE8E, 1)


def marks_0167(w, above, below, last, row, column):
    """`0167`: the attribute 0Eh at (row, column) if the first number is above the second, at column + 1 if the first is below the third"""
    base = w.word(w.ds, 0xDD5C)
    for shown, col in ((above > below, column), (above < last, column + 1)):
        if shown:
            w.screen[(base + 160 * row + 2 * col - 162 + 1) & 0xFFFF] = 0x0E


def step_0e60(w, at, top):
    """`0E60(variable, top)`: 5, 7 lower (not below 1); 6, 8 raise (below top, signed); 9, 0Bh set 1; 0Ah, 0Ch set top"""
    key = w.word(w.ds, 0xDE88)
    value = w.data[at]
    if key in (5, 7):
        if value > 1:
            w.data[at] = value - 1
    elif key in (6, 8):
        if value < (top - 0x10000 if top & 0x8000 else top):
            w.data[at] = (value + 1) & 0xFF
    elif key in (9, 0x0B):
        w.data[at] = 1
    elif key in (0x0A, 0x0C):
        w.data[at] = top & 0xFF
