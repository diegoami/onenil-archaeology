"""T551: plain readings of `232A:0EC4`, `0283`, `030C`, `06E5`, `0795`, `0F8B`, `0507`, `0783` and `11E3` with what they call."""


class World:
    """The data segment, the screen segment and a segment of strings and variables, writable; the DOS calls made and the flags left."""

    def __init__(self, ds, screen, data, answer):
        self.ds, self.screen, self.data = bytearray(ds), bytearray(screen), bytearray(data)
        self.answer, self.calls, self.df, self.al = answer, [], 0, None

    def word(self, buf, at):
        return buf[at & 0xFFFF] | buf[(at + 1) & 0xFFFF] << 8

    def put(self, buf, at, value):
        buf[at & 0xFFFF] = value & 0xFF
        buf[(at + 1) & 0xFFFF] = (value >> 8) & 0xFF


def pascal(buf, at, limit=255):
    return bytes(buf[(at + 1 + i) & 0xFFFF] for i in range(min(buf[at & 0xFFFF], limit)))


def cell(screen_at, row, col):
    """the offset of a cell, rows and columns from 1"""
    return (screen_at + 160 * row + 2 * col - 162) & 0xFFFF


def paint(w, at, attribute, count):
    for i in range(count):
        w.screen[(at + 2 * i + 1) & 0xFFFF] = attribute & 0xFF


def step_048c(value, low, high, delta):
    """`048C`/`042B`: a byte stepped by -1 or 1 around the range low .. high"""
    if delta > 0:
        value = value + delta if value + delta <= high else value + delta - high + low - 1
    else:
        value = value + delta if value + delta >= low else value + delta + high - low + 1
    return value & 0xFF


def clamp_0e60(w, key, at, top):
    """`0E60` as `0EC4` reaches it (the keys 5 .. 8 never come here: `0EC4` handles them): 9, 0Bh set 1; 0Ah, 0Ch set `top`."""
    if key in (9, 0x0B):
        w.data[at] = 1
    elif key in (0x0A, 0x0C):
        w.data[at] = top & 0xFF


def step_0ec4(w, at, top):
    """`0EC4(variable, top)`: 5, 7 and 6, 8 go round 1 .. top; other keys as `0E60`."""
    key = w.word(w.ds, 0xDE88)
    if key in (5, 7):
        w.data[at] = step_048c(w.data[at], 1, top & 0xFF, -1)
    elif key in (6, 8):
        w.data[at] = step_048c(w.data[at], 1, top & 0xFF, 1)
    else:
        clamp_0e60(w, key, at, top)


def right_text(w, screen_at, col, row, string_at):
    """`0283`: a string ending at (row, col), attributes first from its first cell in the colour DS:DD64; written from the last
    character leftwards, which leaves the direction flag set
    (clear for an empty string)."""
    string = pascal(w.data, string_at)
    col &= 0xFF
    row &= 0xFF
    paint(w, cell(screen_at, row, col - len(string) + 1), w.ds[0xDD64], len(string))
    at = cell(screen_at, row, col)
    for byte in reversed(string):
        w.screen[at] = byte
        at = (at - 2) & 0xFFFF
    w.df = int(bool(string))                # the routine's own CLD comes first; only the backward write sets the flag


def right_text_030c(w, screen_at, col, row, string_at, colour):
    w.put(w.ds, 0xDD64, colour & 0xFF)
    right_text(w, screen_at, col, row, string_at)


def take_key(w):
    """`099B` with the queue of `0C17` (no key CDh in these cases)."""
    ds = w.ds
    if w.word(ds, 0xDE8E):
        key = w.word(ds, 0xDE90)
        ds[0xDE90:0xDE90 + 0x12] = ds[0xDE92:0xDE92 + 0x12]
        w.put(ds, 0xDE8E, w.word(ds, 0xDE8E) - 1)
    else:
        raise RuntimeError('no key left')
    w.put(ds, 0xDE88, key)
    w.put(ds, 0xDE8A, key)


def wait_0795(w, members):
    """`0795(set)`: keys are taken until the low byte of one is in the 32-byte set."""
    for _ in range(64):
        take_key(w)
        key = w.ds[0xDE88]
        if members[key >> 3] >> (key & 7) & 1:
            return
    raise RuntimeError('no key of the set')


def move_line(w, source, source_at, target, target_at):
    """`01C2` on 160 bytes: forwards if the source offset is above the target's, else backwards, which leaves DF set."""
    w.df = 0 if source_at > target_at else 1
    block = bytes(source[(source_at + i) & 0xFFFF] for i in range(160))
    for i, byte in enumerate(block):
        target[(target_at + i) & 0xFFFF] = byte


def keep_line(w, restore):
    """`0568` / `0598`: the screen line DS:DE82 of the buffer [DS:DE1E] kept at DS:F878 and put back, if DS:A336 and F872 = 25."""
    if not w.ds[0xA336] or w.word(w.ds, 0xF872) != 0x19:
        return
    line = (w.word(w.ds, 0xDE1E) + 2 * w.word(w.ds, 0xDE82) - 2) & 0xFFFF
    if restore:
        move_line(w, w.ds, 0xF878, w.screen, line)
    else:
        move_line(w, w.screen, line, w.ds, 0xF878)


def box_0555(w, row, string, screen_at):
    """`0555(row, string, pointer)`: a blank either side, centred in 80 cells filled with FEh, in the colour DS:A2A6 (82h if it
    holds ".."); the two letters of "? (Y/N)" get the colour DS:A2A7."""
    line = string[:80]
    if line[:1] != b' ':
        line = (b' ' + line)[:80]
    line = (line + b' ')[:80]
    left = (80 - len(line)) // 2
    line = b'\xfe' * left + line + b'\xfe' * (80 - len(line) - left)
    colour = 0x82 if b'..' in line else w.ds[0xA2A6]
    w.put(w.ds, 0xDD64, colour)
    at = cell(screen_at, row, 1)
    paint(w, at, colour, 80)
    for i, byte in enumerate(line):
        w.screen[(at + 2 * i) & 0xFFFF] = byte
    found = line.find(b'? (Y/N)') + 1
    if found:
        for offset in (3, 5):
            paint(w, cell(screen_at, row, found + offset), w.ds[0xA2A7], 1)
    w.df = 0


def ask_06e5(w, question_at):
    """`06E5(question)`: the question and "? (Y/N)" on row 25 of the buffer [DS:DD58], then a key of the set at DS:A2CA; AL = 1 for
    Y or y."""
    question = pascal(w.data, question_at, 80)
    keep_line(w, False)
    box_0555(w, 25, (question + b'? (Y/N)')[:80], w.word(w.ds, 0xDD58))
    wait_0795(w, bytes(w.ds[0xA2CA:0xA2EA]))
    w.al = int(bytes([w.ds[0xDE88]]).upper() == b'Y')
    keep_line(w, True)
    w.ds[0xDE88] = 0


def show_and_step_0f8b(w, at, top):
    """`0F8B(variable, top)`: the buffer [DS:DD5C] is copied to [DS:DD58] (4000 bytes), a key is read, `0EC4` steps the variable."""
    source, target = w.word(w.ds, 0xDD5C), w.word(w.ds, 0xDD58)
    for i in range(4000):
        w.screen[(target + i) & 0xFFFF] = w.screen[(source + i) & 0xFFFF]
    take_key(w)
    step_0ec4(w, at, top)


def fill_0507(w, screen_at, colour, left, right, top, bottom):
    """`0507(colour, left, right, top, bottom, pointer)` through `04A1`: rows top .. bottom, columns left .. right: blanks in the colour."""
    w.put(w.ds, 0xDD64, colour & 0xFF)
    word = ((colour & 0xFF) << 8) + 0x20
    for row in range(top & 0xFF, (bottom & 0xFF) + 1):
        at = cell(screen_at, row, left & 0xFF)
        for i in range(((right & 0xFF) - (left & 0xFF) + 1) & 0xFFFF):
            w.put(w.screen, at + 2 * i, word)


def push_key_0783(w, key):
    """`0783(key)` through `0C81`: the key's low byte joins the queue if it holds fewer than ten."""
    count = w.word(w.ds, 0xDE8E)
    if count < 10:
        w.put(w.ds, 0xDE8E, count + 1)
        w.put(w.ds, 0xDE8E + 2 * (count + 1), key & 0xFF)


def write_11e3(w, segment, offset, count):
    """`11E3(buffer, count)` through `116A`: DOS writes `count` bytes to the handle DS:DF04 (nothing if either is 0); the error
    word DS:DF02 gets DOS's code, or 25h for a short write to a handle other than 4; AL = 1 while DS:DF02 is 0."""
    handle = w.word(w.ds, 0xDF04)
    if count and handle:
        w.calls.append([0x40, handle, count, segment, offset])
        answer, carry = w.answer
        if carry:
            w.put(w.ds, 0xDF02, answer)
        elif answer != count and handle != 4:
            w.put(w.ds, 0xDF02, 0x25)
        w.ds[0xA43D:0xA43F] = b'\x01\\'
    w.al = int(w.word(w.ds, 0xDF02) == 0)
