"""T462: the rules of five routines of segment 0AB9 (models, checked against the machine code): `E479`, `00D6`, `09BD`, `D29E` and `EAB6`.

`rule(name, args, regions, tables, pointers, frame, rets, entry)` returns a dict: `value` (the answer, in the width the routine's callers read), `regions` (the data segment's windows after the call), `tables` and `calls`:
the calls to the routines that are not part of the batch, `(stub name, the words it sees in the order pushed, the strings it peeks)` in the order made. `args` are the words pushed (first pushed first),
`pointers` the offset words of the far pointers `DS:xxxx` (their segments are the harness's), `rets` holds each stub's answers (taken in turn; 0 when the list is out).
"""
DS = 0x2864


def pstring(text):
    return bytes([len(text)]) + text.encode('latin-1')


SS = 0x9000
TOP = 0xFFF0                 # the harness's stack pointer before the arguments are pushed
SEG_ROWS = 0x4000            # the harness's table `DS:D7CA` points at
CS_STRINGS = {0xD23E: pstring(' has insufficient players'), 0xD258: pstring(' has an ineligible player in the first team'), 0xD284: pstring(' has too many '), 0xD293: pstring('s'), 0xD295: pstring(' has no ')}
CS_SPACE = pstring(' ')          # the string at 0AB9:09BB, in the listing's data: one space
SEG_NAMES, SEG_PLAYERS, SEG_CLUBS = 0x3A00, 0x3C00, 0x3E00      # the harness's tables the pointers DS:D7B2 (16-byte names), D7BA (8-byte rows) and D7C2 (62-byte rows) point at
SEG_SCREEN, SEG_BUFFER = 0x4800, 0x4900      # the segments of the pointers DS:DD58, DD5C (screens: nothing in them is read)      # the segment words of the far pointers in the data segment
FRAMES = {'00D6': ((0xFEDC, 0x10C),), '09BD': ((0xFDBE, 0x228),), 'D29E': ((0xFDD2, 0x218), (0xFBF0, 0x20)), 'EAB6': ((0xFFDA, 0xE),)}      # name: the stack windows the machine code is compared on ((the offset in the stack segment, its size), ...)


def frame_pointer(count, near=True):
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

    def at(self, a):
        """The index of the stack offset `a` in the frame bytes."""
        cursor = 0
        for lo, size in self.windows:
            if lo <= a < lo + size:
                return cursor + a - lo
            cursor += size
        raise IndexError(a)                             # the address is outside the windows

    def sb(self, a, v):
        self.frame[self.at(a)] = v & 0xFF

    def gb(self, a):
        return self.frame[self.at(a)]

    def sw(self, a, v):
        self.sb(a, v)
        self.sb(a + 1, v >> 8)

    def pstr(self, a, raw):
        """A Pascal string (its length byte and bytes) written at the stack offset `a`."""
        for i, v in enumerate(raw):
            self.sb(a + i, v)

    def tb(self, seg, a):
        return self.tables[seg][a & 0xFFFF]      # an IndexError: the address is outside the harness's table

    def tw(self, seg, a):
        return self.tb(seg, a) | self.tb(seg, a + 1) << 8

    def tpstr(self, seg, a):
        return bytes([self.tb(seg, a)]) + bytes(self.tb(seg, a + 1 + i) for i in range(self.tb(seg, a)))

    def ds_pstr(self, a):
        """The Pascal string at the data segment's offset `a` (its length byte and bytes)."""
        return bytes([self.b(a)]) + bytes(self.b(a + 1 + i) for i in range(self.b(a)))

    def ss_pstr(self, a):
        return bytes([self.gb(a)]) + bytes(self.gb(a + 1 + i) for i in range(self.gb(a)))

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
        """24BC:0222: `count` bytes of `value` from the stack offset `a` (the caller's test that the string is shorter than 0x20 is the same as a count above 0)."""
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
    m.sw(bp - 8, SEG_SCREEN)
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
    m.fill(text + m.gb(text) + 1, 0x20 - m.gb(text), 0x20)
    m.sb(text, 0x20)
    colour = m.b(0xD0C8 + ((m.b(entry + 5) ^ 0x80) - 0x80))
    m.stub('232A:041B', colour, SS, text, b & 0xFF, c & 0xFF, DS, 0xDD58, peeks=[m.ss_pstr(text)])
    if b <= 4:
        m.stub('232A:041B', colour, SS, text, b & 0xFF, c & 0xFF, DS, 0xDD60, peeks=[m.ss_pstr(text)])
    return None


def rd29e(m, fp):
    """The squad check of the two clubs the screen holds (the words DS:D6E4, D6E6; a club the 1B55:0E7A refuses is passed over): the 11 players of the club's row (the words of the table DS:D7C2, 62 bytes
    a club) are counted by their position (byte +6 of the 8-byte row DS:D7BA points at) when 1B55:4F89 does not refuse them, a free place (word 0) is counted in the last counter; the club is kept
    (flag) unless a player 4F89 refuses is found while DS:0D18 is 0, then, by what 232A:0098 answers on the messages it shows (too few players when a place is free, too many of the first position when it
    has more than one, none, then too many of the others, from a count of 4): a message answered with a non-zero value takes the club out. The answer is 1 when both clubs are kept; the byte of
    the caller's frame at `fp - 4` (a club) is written with each club and given back."""
    bp = m.bp
    flag = bp - 0x18
    counters = bp - 0x10
    saved = m.gb(fp - 4)
    m.sw(bp - 0x16, saved)

    def club_name(dst, club, then, wait):
        m.pstr(dst, m.tpstr(SEG_NAMES, m.pointers[0xD7B2] + 16 * club - 0x10))
        for text in then:
            m.concat(dst, text)
        return m.stub('232A:0098', wait, SS, dst, peeks=[m.ss_pstr(dst)]) & 0xFF

    for i in (0, 1):
        m.sb(bp - 0x13, i)
        m.sb(flag + i, int(m.stub('1B55:0E7A', m.w(0xD6E4 + 2 * i)) & 0xFF == 0))
    for i in (0, 1):
        m.sb(bp - 0x13, i)
        word = m.w(0xD6E4 + 2 * i)
        if m.stub('1B55:0E7A', word) & 0xFF == 0:
            continue
        m.sb(fp - 4, word)
        m.fill(counters, 0xF, 0)
        m.sb(flag + i, True)
        for j in range(1, 0xC):
            m.sw(bp - 0x12, j)
            club = m.gb(fp - 4)
            base = (m.pointers[0xD7C2] + 0x3E * club + 0xFFC2) & 0xFFFF
            m.sw(bp - 0x1C, base)
            m.sw(bp - 0x1A, SEG_CLUBS)
            player = m.tw(SEG_CLUBS, base + 2 * j - 2)
            if player == 0:
                m.sb(bp - 2, m.gb(bp - 2) + 1)
            elif m.stub('1B55:4F89', player) & 0xFF == 0:
                at = counters + m.tb(SEG_PLAYERS, m.pointers[0xD7BA] + (player << 3 & 0xFFFF) + 6)
                m.sb(at, m.gb(at) + 1)
            if m.b(0xD18) == 0 and m.stub('1B55:4F89', player) & 0xFF != 0:
                m.sb(flag + i, 0)
        if m.gb(flag + i) == 0:
            if club_name(bp - 0x118, m.gb(fp - 4), [CS_STRINGS[0xD23E]], int(m.gb(bp - 2) != 0)) == 0:
                club_name(bp - 0x218, m.gb(fp - 4), [CS_STRINGS[0xD258]], 1)
        else:
            if club_name(bp - 0x118, m.gb(fp - 4), [CS_STRINGS[0xD284], m.ds_pstr(0x8724), CS_STRINGS[0xD293]], int(m.gb(counters) > 1)) != 0:
                m.sb(flag + i, 0)
            else:
                m.sb(flag + i, int(club_name(bp - 0x218, m.gb(fp - 4), [CS_STRINGS[0xD295], m.ds_pstr(0x8724)], int(m.gb(counters) == 0)) == 0))
        j = 1
        m.sw(bp - 0x12, j)
        while m.gb(flag + i) != 0 and j <= 0xD:
            m.sb(flag + i, int(club_name(bp - 0x118, m.gb(fp - 4), [CS_STRINGS[0xD284], m.ds_pstr(0x8724 + 0x13 * j), CS_STRINGS[0xD293]], int(m.gb(counters + j) > 3)) == 0))
            j += 1
            m.sw(bp - 0x12, j)
    m.sb(bp - 1, int(m.gb(flag) != 0 and m.gb(flag + 1) != 0))
    m.sb(fp - 4, m.gb(bp - 0x16))
    return m.gb(bp - 1)


def reab6(m, x):
    """The screen of the team sheet `x` (a club): for each of the `DS:D686` places (the club numbers at DS:D4FC ...), when the record of the club holds the row `x` with the checks of E479 and 1998:1B99
    on, DS:D084 is set to the club; each such place is drawn (E5EF, E1F2, E679), then the places (E479 only) are shown one by one with a bar of progress (the blocks 24BC:034B and 26C9:0A12 move) until a key
    (24BC:0C58) ends it; the 0x60 clubs from DS:D826 without a row byte get two draws of 076D and one 1998:1897; and the message at DS:4EDA is shown when DS:D084 is set. The callees outside the batch
    only see their words; E5EF writes the byte [bp-7] of the frame it is given."""
    bp = m.bp
    m.setb(0xD084, 0)
    for at in (0xD144, 0xD145, 0xD146, 0xD147):
        m.setb(at, 0)
    m.stub('1B55:421A', x)
    available = m.w(0xD686)
    m.sw(bp - 0xA, available)

    def place(i, ids=0xD4FB):
        m.sw(bp - 2, i)
        club = m.b(ids + i)
        at = (m.pointers[0xD7CA] + 0xAE * club + 3 * x + 0xFF4F) & 0xFFFF
        m.sw(bp - 0xE, at)
        m.sw(bp - 0xC, SEG_ROWS)
        return club, at

    def draw(shown):
        answer = m.stub('0AB9:E5EF', shown, bp)
        if answer:
            m.sb(bp - 7, answer['ssrel'][0][2][0])

    for i in range(1, available + 1):
        club, at = place(i)
        if e479(m, club, x) != 0 and m.stub('1998:1B99', club, m.tb(SEG_ROWS, at + 1)) & 0xFF != 0:
            m.setb(0xD084, club)
    for i in range(1, available + 1):
        club, at = place(i)
        if e479(m, club, x) != 0 and m.stub('1998:1B99', club, m.tb(SEG_ROWS, at + 1)) & 0xFF != 0:
            draw(1)
            if m.gb(bp - 7) != 0:
                m.stub('0AB9:E1F2', club, x)
                m.stub('0AB9:E679', bp)
    for i in range(1, available + 1):
        club, at = place(i)
        if e479(m, club, x) != 0:
            draw(0)
            m.stub('0AB9:9CAC', club)
            m.stub('0AB9:9CAC', m.tb(SEG_ROWS, at + 1))
            m.stub('0AB9:E8F3', bp)
            m.stub('0AB9:E679', bp)
            m.stub('232A:052F', DS, 0x30E8, DS, 0xDD5C)
            above = (m.pointers[0xDD5C] + 0xF00) & 0xFFFF
            m.stub('24BC:034B', SEG_BUFFER, above, 0x70, (i * 0x50 & 0xFFFF) // available)
            m.stub('26C9:0A12', SEG_BUFFER, above, SEG_SCREEN, (m.pointers[0xDD58] + 0xF00) & 0xFFFF, 0xA0)
            if m.stub('24BC:0C58') & 0xFF != 0:
                m.stub('232A:099B')
                m.setb(0xD084, 0)
    if m.b(x + 0xA26A) == 0:
        m.stub('0AB9:9840')
        for i in range(0x51, 0xB1):
            m.sw(bp - 2, i)
            club = m.b(0xD7D5 + i)
            if m.tb(SEG_ROWS, m.pointers[0xD7CA] + 0xAE * club + 3 * x + 0xFF4F + 1) == 0:
                m.setb(0xD086, (m.stub('232A:076D', 4) - 1) & 0xFF)
                m.setb(0xD087, (m.stub('232A:076D', 4) - 1) & 0xFF)
                m.stub('0AB9:9CAC', club)
                m.stub('1998:1897', club, m.b(0xD086), m.b(0xD087))
    if m.b(0xD084) != 0:
        m.stub('232A:052F', DS, 0x4EDA, DS, 0xDD58)
        m.stub('232A:099B')
    if m.b(x + 0xA26A) != 0:
        m.stub('0AB9:E87A', bp)
    return None


def rule(name, args, regions, tables, pointers, frame, rets, entry):
    m = Machine(name, args, regions, tables, pointers, frame, rets, *entry)
    if name == 'EAB6':
        return m.result(reab6(m, *args), name)
    if name == 'D29E':
        return m.result(rd29e(m, *args), name)
    if name == '09BD':
        return m.result(r09bd(m, *args), name)
    if name == '00D6':
        return m.result(r00d6(m, *args), name)
    if name == 'E479':
        return m.result(e479(m, *args), name)
    raise KeyError(name)
