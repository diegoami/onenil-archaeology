"""T470: the rules of three unread routines (models, checked against the machine code): `0AB9:ED8F`, `1B55:0055` and `1B55:0EA2`.

`rule(name, args, regions, tables, pointers, frame, rets, entry)` returns a dict: `value` (the answer's low byte, None when there is none), `regions` (the data segment's windows after the call), `tables`, `frame` and
`calls`: the calls to the routines that are not part of the batch, `(stub name, the words it sees in the order pushed, the strings it peeks)`, in the order made. `pointers` are the offset words of the far
pointers `DS:xxxx` (their segments are the harness's), `rets` holds each stub's answers (taken in turn; 0 when the list is out).
"""
DS = 0x2864
SS = 0x9000
TOP = 0xFFF0                 # the harness's stack pointer before the arguments are pushed
SEG_CLUBS = 0x3E00           # the harness's table `DS:D7C2` points at (62 bytes a club)
SEG_SCREEN, SEG_BUFFER, SEG_PAGE, SEG_WORDS = 0x4800, 0x4900, 0x4A00, 0x4B00      # the segments of the pointers DS:DD58, DD5C, DD60, DE26
FRAMES = {'0055': ((0xFED2, 0x116),), '0EA2': ((0xFFE2, 6),)}      # name: the stack windows the machine code is compared on ((the offset in the stack segment, its size), ...)


def pstring(text):
    return bytes([len(text)]) + text.encode('latin-1')


LOAD_FAILED = pstring('Cannot load file "')      # 1B55:0028
TERMINATED = pstring('" - program terminated - ')      # 1B55:003B


def frame_pointer(count, near):
    """`bp` inside a routine the harness calls with `count` words pushed: the return address and the saved `bp` are below them."""
    return TOP - 2 * count - (2 if near else 4) - 2


class Machine:
    def __init__(self, name, args, regions, tables, pointers, frame, rets, count, near):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.tables = {seg: bytearray(raw) for seg, raw in tables.items()}
        self.pointers = dict(pointers)
        self.windows = FRAMES.get(name, ())
        self.frame = bytearray(bytes(frame).ljust(sum(size for _, size in self.windows), b'\0'))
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

    def at(self, a):
        cursor = 0
        for lo, size in self.windows:
            if lo <= a < lo + size:
                return cursor + a - lo
            cursor += size
        raise IndexError(a)

    def sb(self, a, v):
        self.frame[self.at(a)] = v & 0xFF

    def gb(self, a):
        return self.frame[self.at(a)]

    def sw(self, a, v):
        self.sb(a, v)
        self.sb(a + 1, v >> 8)

    def pstr(self, a, raw):
        for i, v in enumerate(raw):
            self.sb(a + i, v)

    def ss_pstr(self, a):
        return bytes([self.gb(a)]) + bytes(self.gb(a + 1 + i) for i in range(self.gb(a)))

    def tb(self, seg, a):
        return self.tables[seg][a & 0xFFFF]      # an IndexError: the address is outside the harness's table

    def tpstr(self, seg, a):
        return bytes([self.tb(seg, a)]) + bytes(self.tb(seg, a + 1 + i) for i in range(self.tb(seg, a)))

    def concat(self, dst, text):
        """26C9:0BD2: `text` is appended to the string at `dst` (the routine's strings stay far below 255 characters: a name of 20, two texts of 18 and 25)."""
        old = self.gb(dst)
        self.pstr(dst, bytes([old + text[0]]))
        self.pstr(dst + 1 + old, text[1:])

    def stub(self, name, *words, peeks=()):
        self.calls.append((name,) + tuple(words) + tuple(peeks))
        script = self.rets.get(name)
        answer = script.pop(0) if script else 0
        for off, raw in (answer.get('ds', {}) if isinstance(answer, dict) else {}).items():
            for i, v in enumerate(raw):
                self.setb(off + i, v)
        return None if isinstance(answer, dict) else answer      # a dict answer only writes the data segment

    def result(self, value):
        return {'value': value, 'regions': {lo: bytes(self.mem[lo + i] for i in range(size)) for lo, size in self.sizes.items()}, 'calls': self.calls,
                'tables': {seg: bytes(raw) for seg, raw in self.tables.items()}, 'frame': bytes(self.frame)}


def ed8f(m):
    """The boot copies the far pointers `DS:DD58` (twice: to D09A and to D08A), `DD5C` (to D08E) and `DD60` (to D096) and the word its pointer `DE26` points at (to D0D0); in between
    `24BC:1485(DS:D092, 0xFA0)` is called (it fills D092-D095)."""
    m.setw(0xD09A, m.pointers[0xDD58])
    m.setw(0xD09C, SEG_SCREEN)
    m.setw(0xD08A, m.w(0xD09A))
    m.setw(0xD08C, m.w(0xD09C))
    m.setw(0xD08E, m.pointers[0xDD5C])
    m.setw(0xD090, SEG_BUFFER)
    m.stub('24BC:1485', DS, 0xD092, 0xFA0)
    m.setw(0xD096, m.pointers[0xDD60])
    m.setw(0xD098, SEG_PAGE)
    m.setw(0xD0D0, m.tb(SEG_WORDS, m.pointers[0xDE26]) | m.tb(SEG_WORDS, m.pointers[0xDE26] + 1) << 8)


def r0055(m, seg, off):
    """The load failure: the name (a string at the far pointer, cut to 20 characters) is checked by `232A:1250`; when that answers 0 the text 'Cannot load file "', the name and
    '" - program terminated - ' is shown by `232A:07F6`."""
    bp = m.bp
    name, text = bp - 0x16, bp - 0x116
    given = m.tpstr(seg, off)
    m.pstr(name, bytes([min(given[0], 0x14)]) + given[1:1 + min(given[0], 0x14)])
    m.stub('232A:052F', DS, 0x0E8A, DS, 0xDD58)
    if m.stub('232A:1250', SS, name, peeks=[m.ss_pstr(name)]) & 0xFF != 0:
        return
    m.pstr(text, LOAD_FAILED)
    m.concat(text, m.ss_pstr(name))
    m.concat(text, TERMINATED)
    m.stub('232A:07F6', SS, text, peeks=[m.ss_pstr(text)])


def r0ea2(m, club):
    """A club's value: 0xF when `1B55:0E7A(club)` (the club is one of the two the bytes DS:DCBA, DCBB name); otherwise the byte DS:A23C + the signed byte +0x37 of the club's 62-byte record."""
    bp = m.bp
    row = (m.pointers[0xD7C2] + 0x3E * club + 0xFFC2) & 0xFFFF
    m.sw(bp - 6, row)
    m.sw(bp - 4, SEG_CLUBS)
    if m.b(0xDCBA) == club or m.b(0xDCBB) == club:
        m.sb(bp - 1, 0xF)
    else:
        m.sb(bp - 1, m.b(0xA23C + ((m.tb(SEG_CLUBS, row + 0x37) ^ 0x80) - 0x80)))
    return m.gb(bp - 1)


def rule(name, args, regions, tables, pointers, frame, rets, entry):
    m = Machine(name, args, regions, tables, pointers, frame, rets, *entry)
    if name == 'ED8F':
        return m.result(ed8f(m))
    if name == '0055':
        return m.result(r0055(m, *args))
    return m.result(r0ea2(m, *args))
