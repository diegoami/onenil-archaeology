"""T462: the rules of five routines of segment 0AB9 (models, checked against the machine code): `E479`, `00D6`, `09BD`, `D29E` and `EAB6`.

`rule(name, args, regions, tables, pointers, frame, rets, entry)` returns a dict: `value` (the answer, in the width the routine's callers read), `regions` (the data segment's windows after the call), `tables` and `calls`:
the calls to the routines that are not part of the batch, `(stub name, the words it sees in the order pushed, the strings it peeks)` in the order made. `args` are the words pushed (first pushed first),
`pointers` the offset words of the far pointers `DS:xxxx` (their segments are the harness's), `rets` holds each stub's answers (taken in turn; 0 when the list is out).
"""
DS = 0x2864
SS = 0x9000
TOP = 0xFFF0                 # the harness's stack pointer before the arguments are pushed
SEG_ROWS = 0x4000            # the harness's table `DS:D7CA` points at
CS_SPACE = b'\x01 '          # the string at 0AB9:09BB, in the listing's data: one space
POINTER_SEGS = {0xD7CA: 0x4000, 0xDD58: 0x3A00}      # the segment words of the far pointers in the data segment
FRAMES = {'00D6': (0xFEDC, 0x10C), '09BD': (0xFDBE, 0x228)}      # name: the stack window the machine code is compared on (the offset in the stack segment, its size)


def frame_pointer(count, near=True):
    """`bp` inside a routine the harness calls with `count` words pushed: the return address and the saved `bp` are below them."""
    return TOP - 2 * count - (2 if near else 4) - 2


class Machine:
    def __init__(self, name, args, regions, tables, pointers, frame, rets, count, near):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.tables = {seg: bytearray(raw) for seg, raw in tables.items()}
        self.pointers = dict(pointers)
        self.lo, size = FRAMES.get(name, (0, 0))
        self.frame = bytearray(bytes(frame).ljust(size, b'\0'))
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []
        self.bp = frame_pointer(count, near)

    def b(self, a):
        return self.mem[a & 0xFFFF]             # a KeyError: the address is outside the windows

    def setb(self, a, v):
        self.b(a)
        self.mem[a & 0xFFFF] = v & 0xFF

    def w(self, a):
        return self.b(a) | self.b(a + 1) << 8

    def setw(self, a, v):
        self.setb(a, v)
        self.setb(a + 1, v >> 8)

    def sb(self, a, v):
        self.frame[a - self.lo] = v & 0xFF            # an IndexError: the address is outside the window

    def gb(self, a):
        return self.frame[a - self.lo]

    def sw(self, a, v):
        self.sb(a, v)
        self.sb(a + 1, v >> 8)

    def pstr(self, a, raw):
        """A Pascal string (its length byte and bytes) written at the stack offset `a`."""
        for i, v in enumerate(raw):
            self.sb(a + i, v)

    def ds_pstr(self, a):
        """The Pascal string at the data segment's offset `a` (its length byte and bytes)."""
        return bytes(self.b(a + i) for i in range(1 + self.b(a)))

    def ss_pstr(self, a):
        return bytes(self.gb(a + i) for i in range(1 + self.gb(a)))

    def copy_max(self, dst, text, most):
        """26C9:0B6D: the string `text` is stored at the stack offset `dst`, cut to `most` characters."""
        keep = min(text[0], most)
        self.pstr(dst, bytes([keep]) + text[1:1 + keep])

    def concat(self, dst, text):
        """26C9:0BD2: `text` is appended to the string at `dst`; the length is kept to 255."""
        old = self.gb(dst)
        room = min(text[0], 255 - old)
        self.pstr(dst, bytes([old + room]))
        self.pstr(dst + 1 + old, text[1:1 + room])

    def fill(self, a, count, value):
        """24BC:0222: `count` bytes of `value` from the stack offset `a`."""
        for i in range(count):
            self.sb(a + i, value)

    def stub(self, name, *words, peeks=()):
        self.calls.append((name,) + tuple(x & 0xFFFF for x in words) + tuple(peeks))
        script = self.rets.get(name)
        return script.pop(0) if script else 0

    def result(self, value, name):
        return {'value': value, 'regions': {lo: bytes(self.mem[lo + i] for i in range(size)) for lo, size in self.sizes.items()}, 'calls': self.calls,
                'tables': {seg: bytes(raw) for seg, raw in self.tables.items()}, 'frame': bytes(self.frame)}


def e479(m, b, a):
    """The row `a` of the record `b` (0xAE bytes per record, 3 per row, from `DS:D7CA` - 0xB1): the byte +1 is set, the low nibble of the byte +2 is not 0 and its high nibble is 0 or 1."""
    row = m.tables[SEG_ROWS]
    at = (m.pointers[0xD7CA] + 0xAE * b + 3 * a + 0xFF4F) & 0xFFFF
    return int(row[at + 1] != 0 and row[at + 2] & 0xF != 0 and row[at + 2] >> 4 <= 1)


def r00d6(m, value, unused):
    """The last character of the first 5 characters of the number `value` (as Str gives them) is drawn at the position 0x23 of the scene `bp` (and the second at 0x1d, when the number has 2 digits):
    the argument [bp+4] is shifted left by 8 in place and read by nothing else."""
    bp = m.bp
    m.sw(bp - 0xA, m.pointers[0xDD58])
    m.sw(bp - 8, POINTER_SEGS[0xDD58])
    m.stub('232A:052F', DS, 0x19DE, DS, 0xDD58)
    answer = m.stub('232A:07C9', SS, bp - 0x10C, 0, value)
    text = answer['mem'][0][2]
    m.pstr(bp - 0x10C, text)
    kept = bytes([min(text[0], 5)]) + text[1:1 + min(text[0], 5)]
    m.pstr(bp - 6, kept)
    if kept[0] == 2:
        m.stub('0AB9:0060', kept[1], 0x1D, bp)
    m.stub('0AB9:0060', kept[kept[0]], 0x23, bp)
    return None


def r09bd(m, a, b, c):
    """The text of the entry `a` of the six-byte table at DS:A52A (its first byte: the index of a name in the 21-byte strings at DS:0382, a signed byte; 0xFF: nothing), 32 characters: a first character 1
    is replaced by 0x20 and the number of the entry's word +1 is put in front, and a last character 1 or 2 by a space and the number of the word +1 or +3 (a name of a club, with the position, a number);
    blank-filled, drawn with the colour DS:D0C8 + the signed byte +5 at the two places `b`, `c` (the second only when `b` is 4 or less)."""
    bp = m.bp
    text, one, two = bp - 0x24, bp - 0x128, bp - 0x228
    entry = (0xA52A + 6 * a) & 0xFFFF
    m.sw(bp - 0x28, entry)
    m.sw(bp - 0x26, DS)
    index = m.b(entry)
    if index == 0xFF:
        return None
    m.copy_max(text, m.ds_pstr((0x382 + 0x15 * ((index ^ 0x80) - 0x80)) & 0xFFFF), 0x23)
    if m.gb(text) != 0:
        if m.gb(text + 1) == 1:
            m.sb(text + 1, 0x20)
            m.pstr(one, m.stub('1B55:44DC', SS, one, m.w(entry + 1))['mem'][0][2])
            m.concat(one, m.ss_pstr(text))
            m.copy_max(text, m.ss_pstr(one), 0x23)
        for last, offset in ((1, 1), (2, 3)):
            if m.gb(text + m.gb(text)) == last:
                m.sb(text, m.gb(text) - 1)
                m.pstr(one, m.ss_pstr(text))
                m.concat(one, CS_SPACE)
                m.pstr(two, m.stub('1B55:44DC', SS, two, m.w(entry + offset))['mem'][0][2])
                m.concat(one, m.ss_pstr(two))
                m.copy_max(text, m.ss_pstr(one), 0x23)
    if m.gb(text) < 0x20:
        m.fill(text + m.gb(text) + 1, 0x20 - m.gb(text), 0x20)
    m.sb(text, 0x20)
    colour = m.b(0xD0C8 + ((m.b(entry + 5) ^ 0x80) - 0x80))
    m.stub('232A:041B', colour, SS, text, b & 0xFF, c & 0xFF, DS, 0xDD58, peeks=[m.ss_pstr(text)])
    if b <= 4:
        m.stub('232A:041B', colour, SS, text, b & 0xFF, c & 0xFF, DS, 0xDD60, peeks=[m.ss_pstr(text)])
    return None


def rule(name, args, regions, tables, pointers, frame, rets, entry):
    m = Machine(name, args, regions, tables, pointers, frame, rets, *entry)
    if name == '09BD':
        return m.result(r09bd(m, *args), name)
    if name == '00D6':
        return m.result(r00d6(m, *args), name)
    if name == 'E479':
        return m.result(e479(m, *args), name)
    raise KeyError(name)
