"""T568: the rules of eleven staff and career routines (a model, checked against the routines' machine code): the signing-on bonus (`01EF:2D98`), the staff panel (`2FF3`), the hire (`311D`), the sack
(`32DE`), the next and the previous role (`3332`, `3352`), the list frame (`3377`), the exchange (`37A6`) and its event (`36E5`), the league results screen (`3DD9`) and the league table screen (`467A`).

`rule(name, args, state, script)` -> (the calls, the state after, the answer or None); `args` are the words in the order pushed, `state` {'ds': bytes, 'ss': bytes, 'regions': {name: bytes},
'segments': {name: segment}}, `script` {stub: [answers]}."""

DS = 0x2864
SS = 'the stack segment'
BUFFER = 0xDD5C
NOT_INTERESTED = b' is not interested in joining you'
AGREES = b' agrees to join you. Okay'
SACK_QUESTION = b'Sack '
SACK = b'SACK'
JOINED = b': your assistant has joined '
UNEMPLOYED = b'Unemployed'
NONE = b'None'


def signed8(v):
    return v - 0x100 if v & 0x80 else v


def order(v):
    """A signed word's place in the signed order, as an unsigned number."""
    return v ^ 0x8000


def pstr(text):
    return bytes([len(text)]) + text


def joined(a, b):
    """`26C9:0B53` then `0BD2`: the second string appended to the first, cut at 255 characters."""
    return pstr((a + b)[:255])


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.ss = bytearray(state['ss'])
        self.regions = {key: bytearray(v) for key, v in state['regions'].items()}
        self.mem = {state['segments'][key]: v for key, v in self.regions.items()}
        self.mem[DS] = self.ds
        self.mem[SS] = self.ss
        self.script = {key: list(v) for key, v in script.items()}
        self.calls = []

    def byte(self, seg, off):
        return self.mem[seg][off & 0xFFFF]

    def word(self, seg, off):
        return self.byte(seg, off) | self.byte(seg, off + 1) << 8

    def put(self, seg, off, value):
        self.mem[seg][off & 0xFFFF] = value & 0xFF

    def far(self, at):
        return self.word(DS, at + 2), self.word(DS, at)

    def string(self, seg, off):
        """The Pascal string at seg:off with its length byte."""
        return bytes(self.byte(seg, off + i) for i in range(self.byte(seg, off) + 1))

    def call(self, name, *words):
        """A call of a stub, recorded with the colour word `DS:DD64` it would print in."""
        self.calls.append((name, self.word(DS, 0xDD64), *words))
        if len(self.calls) // len(self.ds):            # a runaway loop
            raise OverflowError('too many calls')

    def answer(self, name):
        return self.script[name].pop(0)

    def colour_word(self, colour):
        """The word `DS:DD64`: the colour, the high byte 0."""
        self.put(DS, 0xDD64, colour)
        self.put(DS, 0xDD65, 0)

    def paint(self, colour, text, row, column):
        """`232A:041B` with the colour: it leaves the colour word."""
        self.colour_word(colour)
        self.call('232A:041B', colour, text, row, column, DS, BUFFER)

    # ---- the records

    def manager_club(self):
        """The club (the byte `DS:DCB9 + m`) of the manager shown (byte +4 of the state record)."""
        seg, off = self.far(0xD7D2)
        return self.byte(DS, 0xDCB9 + self.byte(seg, off + 4))

    def staff(self, number):
        """The segment and offset of the 4-byte entry of the staff member `number`."""
        seg, off = self.far(0xDCC8)
        return seg, (off + 4 * number) & 0xFFFF

    def club(self, number):
        """The segment and offset of the 62-byte record of the club `number` (from 1)."""
        seg, off = self.far(0xD7C2)
        return seg, (off + 62 * number - 62) & 0xFFFF

    def staff_name(self, number):
        seg, off = self.far(0xDCCC)
        return self.string(seg, (off + 11 * number) & 0xFFFF)

    def team_name(self, number):
        seg, off = self.far(0xD7B2)
        return self.string(seg, (off + 16 * number - 16) & 0xFFFF)

    def human(self, club):
        return club == self.byte(DS, 0xDCBA) or club == self.byte(DS, 0xDCBB)

    def cost(self, number):
        """`06E8:01DF`: the level times the role's base (the role byte signed)."""
        seg, off = self.staff(number)
        return self.byte(seg, off + 2) * self.byte(DS, 0x2DC + signed8(self.byte(seg, off + 3)))

    def colour(self, number):
        """`01EF:28E1`: 7 without a team, else `1B55:0EA2` of the team."""
        seg, off = self.staff(number)
        team = self.byte(seg, off)
        if team == 0:
            return 7
        if self.human(team):
            return 0xF
        cseg, coff = self.club(team)
        return self.byte(DS, 0xA23C + signed8(self.byte(cseg, coff + 0x37)))


# ---------------------------------------------------------------- 01EF:2D98, 2FF3, 311D, 32DE

def bonus(m, number):
    seg, off = m.staff(number)
    return 0 if m.byte(seg, off) == 0 else 58 * m.cost(number)


def panel(m, number):
    seg, off = m.staff(number)
    buf = (DS, BUFFER)
    m.colour_word(m.colour(number))
    m.call('1B55:1E90', number, 5, 0x4B)
    nseg, noff = m.far(0xDCD0)
    m.call('232A:0283', m.string(DS, (16 * m.byte(nseg, noff + number) + 0x9A2C) & 0xFFFF), 7, 0x4B, *buf)
    m.call('1B55:1D7E', number, 9, 0x4B)
    if m.byte(seg, off) == 0:
        m.call('232A:0283', pstr(UNEMPLOYED), 0xB, 0x4B, *buf)
    else:
        m.call('1B55:0F3B', m.byte(seg, off), 0xB, 0x4B)
    if m.byte(seg, off + 1) == 0:
        m.call('232A:0283', pstr(NONE), 0xD, 0x4B, *buf)
    else:
        m.call('1B55:0F3B', m.byte(seg, off + 1), 0xD, 0x4B)
    m.colour_word(0x70)
    m.call('1B55:101E', m.cost(number), 0xF, 0x4C)
    m.call('1B55:101E', bonus(m, number), 0x11, 0x4C)


def hire(m, number):
    own = m.manager_club()
    seg, off = m.staff(number)
    refused = 1 if m.byte(seg, off + 1) == own else 0
    if not refused and m.byte(seg, off) != 0:
        m.call('1B55:265B', own)
        mine = m.answer('1B55:265B')
        m.call('1B55:265B', m.byte(seg, off))
        refused = 1 if order(m.answer('1B55:265B')) > order(mine) else 0
    m.call('232A:0098', refused, joined(m.staff_name(number)[1:], NOT_INTERESTED))
    if (m.answer('232A:0098') if '232A:0098' in m.script else refused) & 0xFF:
        return
    m.call('232A:06E5', joined(m.staff_name(number)[1:], AGREES))
    if not m.answer('232A:06E5') & 0xFF:
        return
    gseg, goff = m.far(0xD7D2)
    fseg, foff = m.far(0xDCC4)
    at = foff + 0x5E * m.byte(gseg, goff + 4) - 0x24
    total = (m.word(fseg, at) | m.word(fseg, at + 2) << 16) + bonus(m, number)
    for k in range(4):
        m.put(fseg, at + k, total >> 8 * k)
    previous = m.byte(seg, off)
    club = m.manager_club()
    cseg, coff = m.club(club)
    holder = m.word(cseg, coff + 0x28 + 2 * signed8(m.byte(seg, off + 3)))
    if holder != 0:
        m.call('01EF:2DDA', holder, club)
    m.call('01EF:2E1C', number, club)
    if previous != 0:
        m.call('01EF:2E68', m.byte(seg, off + 3))
        m.call('01EF:2E1C', m.answer('01EF:2E68'), previous)


def sack(m, number):
    m.call('232A:06E5', joined(SACK_QUESTION, m.staff_name(number)[1:]))
    if m.answer('232A:06E5') & 0xFF:
        m.call('01EF:2DDA', number, m.manager_club())


# ---------------------------------------------------------------- 01EF:3332, 3352, 3377

def next_role(m):
    role = m.byte(DS, 0x27F)
    if 3 <= role < 0x80:            # a signed byte of 3 or more
        return 1
    return (role + 1) & 0xFF


def previous_role(m):
    role = m.byte(DS, 0x27F)
    if role <= 1 or role >= 0x80:            # a signed byte of 1 or less
        return 3
    return role - 1


def role_name(m, role):
    return m.string(DS, (0x279 + 13 * signed8(role)) & 0xFFFF)


def frame(m, bp):
    buf = (DS, BUFFER)
    m.call('232A:052F', DS, 0x6CC2, *buf)
    top = m.word(DS, 0x27C)
    row = 4
    if top <= 0xFFEC:            # a window that wraps the word lists nothing
        for n in range(top, top + 20):
            number = m.word(DS, 0xD1DA + 2 * n)
            colour = m.colour(number)
            iseg, ioff = m.far(0xDCD4)
            m.paint(colour, pstr(bytes([m.byte(iseg, ioff + number)])), row, 0xB)
            m.call('232A:039D', m.staff_name(number), row, 0xD, *buf)
            row += 1
    m.call('232A:0203', m.byte(DS, 0x27E) + 3, 0xA, 0xE)
    chosen = (m.byte(DS, 0x27E) + m.word(DS, 0x27C) - 1) & 0xFFFF
    m.put(SS, bp - 2, chosen)
    m.put(SS, bp - 1, chosen >> 8)
    own = m.manager_club()
    number = m.word(DS, 0xD1DA + 2 * chosen)
    seg, off = m.staff(number)

    if m.byte(seg, off) == own:
        m.paint(0xB, pstr(SACK), 0x17, 0x2C)
    m.paint(m.colour(number), m.staff_name(number), 0x17, 0x31)
    m.paint(7, role_name(m, next_role(m)), 0x15, 0x2B)
    m.call('232A:039D', role_name(m, previous_role(m)), 0x16, 0x2B, *buf)
    m.paint(0x70, role_name(m, m.byte(DS, 0x27F)), 2, 0x3D)
    m.call('232A:0167', chosen, 1, 0xC8, 0x18, 0xB)


# ---------------------------------------------------------------- 01EF:36E5, 37A6

def exchange_event(m, kind, mine, theirs, a, b):
    """The staff member `theirs` of the club `b` takes the place of `mine` at the club `a`."""
    human = m.human(b)
    if human:
        m.call('24BC:0702', joined(joined(m.team_name(b)[1:], JOINED)[1:], m.team_name(a)[1:]))
    m.call('01EF:2DDA', mine, a)
    m.call('01EF:2DDA', theirs, b)
    m.call('01EF:2E1C', theirs, a)
    if not human:
        m.call('01EF:2E68', kind & 0xFF)
        m.call('01EF:2E1C', m.answer('01EF:2E68'), b)
    m.call('01EF:23B9', a)
    if not human:
        m.call('01EF:23B9', b)


def draw(m, league, above):
    """A club: the slot `above` + 1 ... 8 past the league's offset."""
    m.call('232A:076D', 8)
    return m.byte(DS, 0xD7D5 + ((m.answer('232A:076D') + above + m.byte(DS, 0x2AD + league)) & 0xFFFF))


def exchanges(m):
    for league in (1, 2, 3):
        for kind in (0, 1):
            a = draw(m, league, 8)
            b = draw(m, league, 16)
            aseg, aoff = m.club(a)
            bseg, boff = m.club(b)
            mine = m.word(aseg, aoff + 0x28 + 2 * kind)
            theirs = m.word(bseg, boff + 0x28 + 2 * kind)
            sseg, soff = m.staff(mine)
            tseg, toff = m.staff(theirs)
            if m.byte(sseg, soff + 2) >= m.byte(tseg, toff + 2):
                continue
            if m.human(a) or m.human(b) and kind != 1:
                continue
            exchange_event(m, kind, mine, theirs, a, b)


# ---------------------------------------------------------------- 01EF:3DD9, 467A

def league_title(m, club, row, column):
    seg, off = m.club(club)
    level = signed8(m.byte(seg, off + 0x37))
    m.paint(m.byte(DS, 0xA23C + level), m.string(DS, (16 * level + 0xDCE6) & 0xFFFF), row, column)


def results(m, week, first):
    m.call('232A:052F', DS, 0x7204, DS, BUFFER)
    m.paint(0xE, m.string(DS, (8 * week + 0x8826) & 0xFFFF), 3, 0xA)
    league_title(m, m.byte(DS, 0xD4FB + first), 5, 0x15)
    if first > 0xFFF8:            # eight places that wrap the word: none
        return
    row = 4
    for place in range(first, first + 8):
        club = m.byte(DS, 0xD4FB + place)
        seg, off = m.far(0xD7CA)
        at = off + 0xAE * club + 3 * week - 0xB1
        if m.byte(seg, at) == 0 and m.byte(seg, at + 2) & 0xF == 1:
            row += 2
            m.call('1B55:167D', club, week, row, 0x26)


def table(m, first):
    m.call('232A:052F', DS, 0x7766, DS, BUFFER)
    league_title(m, m.byte(DS, 0xD7D5 + first), 2, 7)
    row = 4
    if first <= 0xFFF0:            # sixteen places that wrap the word: none
        for place in range(first, first + 16):
            club = m.byte(DS, 0xD7D5 + place)
            seg, off = m.far(0xD7C6)
            m.call('01EF:44D1', seg, (off + 12 * club - 12) & 0xFFFF, club, row)
            row += 1
    from_seg, from_off = m.far(BUFFER)
    to_seg, to_off = m.far(0xDD58)
    m.call('26C9:0A12', from_seg, from_off, to_seg, to_off, 0xFA0)


def rule(name, args, state, script):
    m = Machine(state, script)
    answer = None
    if name == '2D98':
        answer = bonus(m, args[0])
    elif name == '2FF3':
        panel(m, args[0])
    elif name == '311D':
        hire(m, args[0])
    elif name == '32DE':
        sack(m, args[0])
    elif name == '3332':
        answer = next_role(m)
    elif name == '3352':
        answer = previous_role(m)
    elif name == '3377':
        frame(m, args[0])
    elif name == '36E5':
        kind, mine, theirs, bp = args
        exchange_event(m, kind, mine, theirs, m.word(SS, bp - 2), m.word(SS, bp - 4))
    elif name == '37A6':
        exchanges(m)
    elif name == '3DD9':
        results(m, *args)
    else:
        table(m, args[0])
    return m.calls, {'ds': m.ds, 'ss': m.ss, 'regions': m.regions}, answer
