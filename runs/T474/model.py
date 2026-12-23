"""T474: the rules of two unread routines of segment 1B55 (models, checked against the machine code): `4F05` and `50EB`.

`rule(name, args, regions, tables, pointers, frame, rets, entry)` returns a dict: `value` (the answer's low byte, None when there is none), `regions` (the data segment's windows after the call), `tables`, `frame` and
`calls`: the calls to the routines that are not part of the batch, `(stub name, the words it sees in the order pushed, the strings it peeks)`, in the order made. `pointers` are the offset words of the far
pointers `DS:xxxx` (their segments are the harness's), `rets` holds each stub's answers (taken in turn; 0 when the list is out).
"""
TOP = 0xFFF0                 # the harness's stack pointer before the arguments are pushed
SEG_PLAYERS, SEG_CLUBS = 0x3C00, 0x3E00      # the harness's tables the pointers DS:D7BA (8-byte rows) and D7C2 (62-byte rows) point at
FRAMES = {'4F05': ((0xFFE2, 6),), '50EB': ((0xFFD6, 0xE),)}      # name: the stack windows the machine code is compared on ((the offset in the stack segment, its size), ...)


def frame_pointer(count):
    """`bp` inside a far routine the harness calls with `count` words pushed: the return address (4 bytes) and the saved `bp` are below them."""
    return TOP - 2 * count - 6


class Machine:
    def __init__(self, name, args, regions, tables, pointers, frame, rets, count, _near):
        self.mem = {lo + i: v for lo, raw in regions.items() for i, v in enumerate(raw)}
        self.sizes = {lo: len(raw) for lo, raw in regions.items()}
        self.tables = {seg: bytearray(raw) for seg, raw in tables.items()}
        self.pointers = dict(pointers)
        self.windows = FRAMES.get(name, ())
        self.frame = bytearray(bytes(frame).ljust(sum(size for _, size in self.windows), b'\0'))
        self.rets = {k: list(v) for k, v in rets.items()}
        self.calls = []
        self.bp = frame_pointer(count)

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

    def tw(self, seg, a):
        return self.tb(seg, a) | self.tb(seg, a + 1) << 8

    def tb(self, seg, a):
        return self.tables[seg][a & 0xFFFF]      # an IndexError: the address is outside the harness's table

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


def kind(m, p):
    """`1B55:4E81(p)` (run for real): the byte DS:129E + 14 x DS:[12BA + p mod 3] + the byte +7 of the player's 8-byte row."""
    return m.b(0x129E + 0xE * m.b(0x12BA + p % 3) + m.tb(SEG_PLAYERS, m.pointers[0xD7BA] + 8 * p + 7))


def r4f05(m, p):
    """A player is flagged (1) when his kind (4E81) is not 0 and his position (byte +6) is 3, 7 or 10; when the kind is 0 and the position is 4, 8 or 11; when the position is 0 and the byte +7 is not 0;
    or when the byte +7 is 0 and the position is not 0; otherwise 0."""
    bp = m.bp
    row = (m.pointers[0xD7BA] + 8 * p) & 0xFFFF
    m.sw(bp - 6, row)
    m.sw(bp - 4, SEG_PLAYERS)
    position, other = m.tb(SEG_PLAYERS, row + 6), m.tb(SEG_PLAYERS, row + 7)
    answer = int(kind(m, p) != 0 and position in (3, 7, 10) or kind(m, p) == 0 and position in (4, 8, 11) or position == 0 and other != 0 or other == 0 and position != 0)
    m.sb(bp - 1, answer)
    return answer


def r50eb(m, club, side, flag):
    """The four ratings of a side, `DS:D674 + 4 k + 2 side` (k = 0 ... 3), are cleared and rebuilt from the 11 players of the club's record (62 bytes, the words 1 ... 0xB of `DS:D7C2`'s table, 0 passed over):
    a player's value is `4B4A(player, 0)` plus `4A37(club)` when it is not 0, the table DS:12BE gives the position's group `t` of the player (byte +6): below 4 the value goes to the rating `t`; otherwise it is halved
    and added to the ratings `t - 3` and `t - 2`. When `flag` is not 0 each rating gets its own value divided by the byte DS:12CC (the club's byte +0x37 is 0) or DS:12CD, added."""
    bp = m.bp
    row = (m.pointers[0xD7C2] + 0x3E * club + 0xFFC2) & 0xFFFF
    m.sw(bp - 0xA, row)
    m.sw(bp - 8, SEG_CLUBS)
    bonus = m.stub('1B55:4A37', club)
    m.sw(bp - 4, bonus)

    def rating(k):
        return 0xD674 + 4 * k + 2 * side

    for k in range(4):
        m.sw(bp - 2, k)
        m.setw(rating(k), 0)
    for j in range(1, 0xC):
        m.sw(bp - 2, j)
        player = m.tw(SEG_CLUBS, row + 2 * j - 2)
        if player == 0:
            continue
        prow = (m.pointers[0xD7BA] + (player << 3 & 0xFFFF)) & 0xFFFF
        m.sw(bp - 0xE, prow)
        m.sw(bp - 0xC, SEG_PLAYERS)
        value = m.stub('1B55:4B4A', player, 0)
        if value != 0:
            value = (value + bonus) & 0xFFFF
        m.sw(bp - 6, value)
        group = m.b(0x12BE + m.tb(SEG_PLAYERS, prow + 6))
        if group < 4:
            m.setw(rating(group), m.w(rating(group)) + value)
        else:
            value >>= 1
            m.sw(bp - 6, value)
            m.setw(rating(group - 3), m.w(rating(group - 3)) + value)
            m.setw(rating(group - 2), m.w(rating(group - 2)) + value)
    if flag & 0xFF != 0:
        for k in range(4):
            m.sw(bp - 2, k)
            divisor = m.b(0x12CC + (m.tb(SEG_CLUBS, row + 0x37) == 0))
            m.setw(rating(k), m.w(rating(k)) + m.w(rating(k)) // divisor)


def rule(name, args, regions, tables, pointers, frame, rets, entry):
    m = Machine(name, args, regions, tables, pointers, frame, rets, *entry)
    if name == '4F05':
        return m.result(r4f05(m, *args))
    return m.result(r50eb(m, *args))
