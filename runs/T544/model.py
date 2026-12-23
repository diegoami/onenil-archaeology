"""T544: the rules of nine routines of the segment `1B55` (a model, checked against the routines' machine code): the amount with its commas (`0F95`), the big digit writer (`101E`), the match line (`167D`), the second-leg
line (`18BB`), the middle box's dispatcher (`345A`), the cup prize posting (`34B1`), the chairman's test (`3875`), the first free squad slot (`5CA9`) and the club's best-player records (`6447`).

`rule(name, args, state, script)` -> (AX or None, the calls, the state after); `args` are the words in the order pushed, `state` {'ds': bytes, 'regions': {name: bytes}, 'segments': {name: segment}},
`script` {stub: [answers]}."""

DS = 0x2864


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.regions = {key: bytearray(v) for key, v in state['regions'].items()}
        self.mem = {state['segments'][key]: v for key, v in self.regions.items()}
        self.mem[DS] = self.ds
        self.script = {key: list(v) for key, v in script.items()}
        self.calls = []

    def byte(self, seg, off):
        return self.mem[seg][off & 0xFFFF]

    def word(self, seg, off):
        return self.byte(seg, off) | self.byte(seg, off + 1) << 8

    def long(self, seg, off):
        return self.word(seg, off) | self.word(seg, off + 2) << 16

    def put(self, seg, off, value):
        self.mem[seg][off & 0xFFFF] = value & 0xFF

    def put_word(self, seg, off, value):
        self.put(seg, off, value)
        self.put(seg, off + 1, value >> 8)

    def far(self, at):
        return self.word(DS, at + 2), self.word(DS, at)

    def pascal(self, seg, off):
        n = self.byte(seg, off)
        return bytes([n]) + bytes(self.byte(seg, off + 1 + i) for i in range(n))

    def call(self, name, *words):
        self.calls.append((name, *words))

    def ask(self, name, *words):                                   # a call whose answer the rule uses
        self.call(name, *words)
        return self.script[name].pop(0)

    # ---- the text printers (stubs): 030C and 041B leave their colour in DS:DD64, 039D and 0283 paint in it

    def colour(self, value):
        self.put_word(DS, 0xDD64, value & 0xFF)

    def paint(self, proc, colour, text, row, column):
        self.call(proc, colour, text, row & 0xFF, column & 0xFF, DS, 0xDD5C)
        self.colour(colour)

    def write(self, proc, text, row, column):
        self.call(proc, self.word(DS, 0xDD64), text, row & 0xFF, column & 0xFF, DS, 0xDD5C)

    # ---- the calendar, the scores, the names

    def entry(self, club, week, k):
        seg, off = self.far(0xD7CA)
        return self.byte(seg, off + 0xAE * club + 3 * week - 0xB1 + k)

    def score(self, club, week):
        seg, off = self.far(0xD7CE)
        return self.byte(seg, off + 0x3A * club + week - 0x3B)

    def name(self, club):
        seg, off = self.far(0xD7B2)
        return self.pascal(seg, off + 16 * club - 16)

    def club_colour(self, club):
        self.colour(self.ask('1B55:0EA2', club))

    def name_right(self, club, row, column):                       # 0F3B
        self.paint('232A:030C', 9, self.pascal(DS, 0xF10), row, column)
        if club != 0:
            self.club_colour(club)
            self.write('232A:0283', self.name(club), row, column)

    def name_left(self, club, row, column):                        # 0EE3
        self.paint('232A:041B', 9, self.pascal(DS, 0xF10), row, column)
        if club != 0:
            self.club_colour(club)
            self.write('232A:039D', self.name(club), row, column)

    def goals(self, packed, row, column):                          # 1542
        low, high = packed & 0xF, packed >> 4
        colour = 6
        if low > high:
            colour = self.byte(DS, 0xFE1)
        if low < high:
            colour = self.byte(DS, 0xFE0)
        self.colour(colour)
        self.write('232A:0283', pascal_text(str(low)), row, column)
        self.write('232A:039D', pascal_text(str(high)), row, column + 2)

    def mark(self, club, week, row, column):                       # 15CF
        tick = b'\x01\xfb'
        if self.entry(club, week, 2) >> 4 == 8:
            self.write('232A:039D', tick, row, column - 2)
        elif self.entry(self.entry(club, week, 1), week, 2) >> 4 == 8:
            self.write('232A:039D', tick, row, column + 4)


def pascal_text(text):
    data = text.encode('latin-1')
    return bytes([len(data)]) + data


def signed32(value):
    value &= 0xFFFFFFFF
    return value - ((value >> 31) << 32)


def amount(value):                                                 # 0F95
    return pascal_text(f'{signed32(value):,}')


def rule(name, args, state, script):
    m = Machine(state, script)
    ax = None
    if name == '0F95':
        seg, off, high, low = args
        for i, b in enumerate(amount(high << 16 | low)):
            m.put(seg, off + i, b)
    elif name == '101E':
        high, low, row, column = args
        colour = m.byte(DS, 0xDD64)
        m.put(DS, 0xF20, colour)
        for ch in reversed(amount(high << 16 | low)[1:]):
            comma = ch == ord(',')
            m.paint('232A:041B', m.byte(DS, 0xF20 + comma), bytes([1, ch]), row, column + comma)
            if not comma:
                column -= 2
    elif name == '167D':
        club, week, row, column = args
        m.name_right(club, row, column - 3)
        other = m.entry(club, week, 1)
        m.name_left(other, row, column + 5)
        m.paint('232A:041B', 5, b'\x01v', row, column + 1)
        if m.entry(club, week, 2) >> 4 > 1:
            m.goals(m.score(club, week), row, column)
            m.mark(club, week, row, column)
    elif name == '18BB':
        club, week, flag, seg, off, column = args
        m.put_word(seg, off, m.word(seg, off) + 1)
        row = m.word(seg, off)
        m.paint('232A:041B', 5, pascal_text('1st leg:  v'), row, column - 0x11)
        m.write('232A:039D', pascal_text('2nd leg:  v'), row, column)
        if m.entry(club, week, 2) >> 4 > 1:
            m.goals(m.score(club, week), row, column - 8)
        if m.entry(club, flag, 2) >> 4 > 1:
            m.goals(m.score(m.entry(club, week, 1), flag), row, column + 9)
            first, second = m.score(club, week), m.score(club, flag)
            low = (first & 0xF) + (second & 0xF)
            high = (first >> 4) + (second >> 4)
            m.goals((high << 4) + low & 0xFF, row - 1, column)
            m.mark(club, flag, row - 1, column)
    elif name == '345A':
        club, word = args
        m.call('232A:052F', DS, 0x132E, DS, 0xDD5C)
        m.call('232A:052F', DS, 0x6346, DS, 0xDD5C)
        view = m.byte(DS, 0xD90)
        if view == 1:
            m.call('1B55:2EFA', club, word & 0xFF)
        elif view == 2:
            m.call('1B55:1F46', club)
        elif view == 3:
            m.call('1B55:3323', club)
    elif name == '34B1':
        manager, week, kind = args
        club = m.byte(DS, 0xDCB9 + manager)
        if club != 0 and m.entry(club, week, 1) != 0 and m.entry(club, week, 0) == kind & 0xFF:
            byte = m.entry(club, week, 0)
            prize = m.word(DS, 0x108A + 2 * (byte - ((byte & 0x80) << 1)))
            seg, off = m.far(0xDCC4)
            at = off + 0x5E * manager - 0x3C
            total = m.long(seg, at) + prize * 1000
            m.put_word(seg, at, total)
            m.put_word(seg, at + 2, total >> 16)
    elif name == '3875':
        manager, high, low = args
        answer = m.ask('1B55:364E', m.byte(DS, 0xDCB9 + manager))
        facility = answer[1] << 16 | answer[0]
        limit = signed32(-(facility + 20000))
        seg, off = m.far(0xDCC4)
        record = off + 0x5E * manager - 0x5E
        cash = m.long(seg, record + 0x52) - m.long(seg, record + 0x32) - m.long(seg, record + 0x3A) + m.long(seg, record + 0x2A)
        short = signed32(cash - (high << 16 | low)) < limit
        if short:
            m.call('24BC:0702', pascal_text("Your chairman won't release the money"))
        ax = int(short)
    elif name == '5CA9':
        seg, off = args
        ax = next((i for i in range(1, 21) if not m.word(seg, off + 2 * i - 2)), 0)
    else:
        player, club, log, a, b = args
        records = m.far(0xDCC0)
        record = records[0], records[1] + 0x2E * club - 0x2E
        p15_seg, p15_off = m.far(0xD7BE)
        p15 = p15_off + 0xF * player
        p8_seg, p8_off = m.far(0xD7BA)
        position = p8_off + 8 * player + 7

        def keep(at, value):                                       # 6308
            class_seg, class_off = m.far(0xD7AA)
            m.put(record[0], at + 4, m.byte(class_seg, class_off + player))
            m.put_word(record[0], at, player)
            m.put_word(record[0], at + 2, value)
            m.put(record[0], at + 5, m.byte(p8_seg, position))

        value = m.word(p15_seg, p15)
        if value > m.word(record[0], record[1] + 0x2A):
            keep(record[1] + 0x28, value)
        if log & 0xFF:
            m.call('1B55:6350', player, club, a, b)
        if m.byte(p8_seg, position):
            skill = m.byte(p15_seg, p15 + 5)
            if skill > m.word(record[0], record[1] + 0x1E):
                keep(record[1] + 0x1C, skill)
            worth = m.word(p15_seg, p15 + 2)
            if worth > m.word(record[0], record[1] + 0x24):
                keep(record[1] + 0x22, worth)
    return ax, m.calls, {'ds': m.ds, 'regions': m.regions}
