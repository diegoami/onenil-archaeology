"""T548: the rules of six routines of the segment `0006` (a model, checked against the routines' machine code): the club's fixture list (`02CA`), the manager's nationality prompt (`0AA0`), the transfer log screen
(`0C1E`), the game configuration box (`10BF`), the main screen's left panel (`1197`) and the seasonal history loop (`1A67`).

`rule(name, args, state, script)` -> (the calls, the state after); `args` are the words in the order pushed, `state` {'ds': bytes, 'ss': bytes, 'regions': {name: bytes}, 'segments': {name: segment}},
`script` {stub: [answers]}."""

DS = 0x2864


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.regions = {key: bytearray(v) for key, v in state['regions'].items()}
        self.mem = {state['segments'][key]: v for key, v in self.regions.items()}
        self.mem[DS] = self.ds
        self.mem['ss'] = bytearray(state['ss'])          # the stack segment: only the caller's frame is read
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

    def answer(self, name, default):
        queue = self.script.get(name)
        return queue.pop(0) if queue else default

    # ---- the stubbed callees that leave something behind

    def screen(self, source):                                      # 052F(source, DS:DD5C)
        self.call('232A:052F', DS, source, DS, 0xDD5C)

    def blit(self):                                                # 26C9:0A12(DD5C's pointer, DD58's, 4000 bytes)
        seg, off = self.far(0xDD5C)
        shown_seg, shown_off = self.far(0xDD58)
        self.call('26C9:0A12', seg, off, shown_seg, shown_off, 0xFA0)

    def colour(self, value):
        self.put_word(DS, 0xDD64, value & 0xFF)

    def paint(self, proc, colour, text, row, column):
        seg, off = DS, 0xDD5C
        self.call(proc, colour, text, row & 0xFF, column & 0xFF, seg, off)
        self.colour(colour)

    def write(self, proc, text, row, column):
        self.call(proc, self.word(DS, 0xDD64), text, row & 0xFF, column & 0xFF, DS, 0xDD5C)

    def leaves_colour(self, name, *words):                         # 0EE3, 1542, 3B02
        self.call(name, *words)
        self.put_word(DS, 0xDD64, self.answer(name, 0))

    def formatted(self, name, *words):                             # 142B, 44DC: the text the callee writes
        self.call(name, *words)
        return pascal_bytes(self.answer(name, b''))

    def key(self):                                                 # 099B
        value = self.answer('232A:099B', 1)
        self.call('232A:099B')
        self.put(DS, 0xDE88, value)
        self.put(DS, 0xDE89, 0)

    def attributes(self, column_offset, count, value):             # 24BC:034B on the screen buffer
        seg, off = self.far(0xDD5C)
        for i in range(count):
            self.put(seg, off + column_offset + 1 + 2 * i, value)


def pascal_bytes(data):
    return bytes([len(data)]) + bytes(data)


def pascal_text(text):
    return pascal_bytes(text.encode('latin-1'))


def signed8(value):
    return value - ((value & 0x80) << 1)


def signed32(value):
    value &= 0xFFFFFFFF
    return value - ((value >> 31) << 32)


def amount(value):                                                 # 1B55:0F95
    return pascal_text(f'{signed32(value):,}')


def two_digits(year):                                              # 1B55:00C1
    return f'{year % 100:02}'


def club_record(club):                                             # the offset of the 62-byte record of a club
    return 0x3E * club - 0x3E


def fixtures(m, club):                                             # 02CA
    for source in (0x4F5E, 0x1AD6, 0x6322):
        m.screen(source)
    first = m.byte(DS, 0xE2)
    if first < 0x2F:
        m.attributes(0xCB0, 4, 0xE)
    if first > 1:
        m.attributes(0xCBA, 4, 0xE)
    row = 4
    for week in range(first, min(first + 15, 0x3A) + 1):
        seg, off = m.far(0xD7CA)
        entry = off + 0xAE * club + 3 * week - 0xB1
        kind, opponent, status = (m.byte(seg, entry + k) for k in range(3))
        game_seg, game_off = m.far(0xD7D2)
        clubs_seg, clubs_off = m.far(0xD7C2)
        if m.byte(game_seg, game_off) + 1 == week and m.byte(clubs_seg, clubs_off + club_record(club) + 0x3A) != 0:
            m.paint('232A:041B', 0xF, pascal_text('\xfb'), row, 0x17)
        drawn = False
        for k in (1, 2):
            att_seg, att_off = m.far(0xDCDC)
            at = att_off + 0xE8 * k + 4 * week - 0xEC
            if m.byte(att_seg, at + 3) == club:
                drawn = True
                shade = m.byte(DS, 0xDA2 + (m.byte(DS, 0xA26A + week) == 0))
                m.paint('232A:030C', shade, amount(m.byte(att_seg, at) * 1000 + m.word(att_seg, at + 1)), row, 0x1E)
        if not drawn:
            m.leaves_colour('1B55:3B02', week, row, 0x1D)
        label = m.formatted('1B55:142B', kind, week)
        m.write('232A:039D', label, row, 0x38)
        if opponent != 0:
            m.leaves_colour('1B55:0EE3', opponent, row, 0x20)
            m.write('232A:039D', m.pascal(DS, 0xA244 + 8 * (status & 0xF)), row, 0x30)
        if status >> 4 > 1:
            score_seg, score_off = m.far(0xD7CE)
            m.leaves_colour('1B55:1542', m.byte(score_seg, score_off + 0x3A * club + week - 0x3B), row, 0x4C)
        row += 1


def nationality(m, word):                                          # 0AA0
    m.screen(0x226C)
    m.screen(0x49B2)
    m.blit()
    m.call('0006:0002', word, 0x17, 4, pascal_text(''), 0)
    m.screen(0x3138)
    m.screen(0x145E)
    m.blit()
    seg, off = m.far(0xDCD0)
    m.put(seg, off + word, m.byte(DS, 0xDCD8))
    m.call('1B55:1C99', m.byte(seg, off + word))
    chosen = m.answer('1B55:1C99', 0)
    if chosen != 0:
        m.put(seg, off + word, chosen)


def transfer_log(m, frame):                                        # 0C1E
    start, total = m.word('ss', frame - 4), m.word('ss', frame - 2)
    m.screen(0x4B7A)
    row = 3
    m.put_word(DS, 0x7C7E, (row - 1) * 80 + 2)
    for index in range(start, ((start + 6) & 0xFFFF) + 1):
        if total >= 0x8000 or index > total:
            continue
        game_seg, game_off = m.far(0xD7D2)
        seg, off = m.far(0xDCE2)
        at = off + 0x233A * m.byte(game_seg, game_off + 4) + 0x12 * index - 0x233A
        if m.byte(seg, at + 5) <= 14:
            continue
        m.screen(0x7C7E)
        flag = signed8(m.byte(seg, at + 3))
        year = m.word(DS, 0xDCDA) + m.word(seg, at + 0xF)
        season = f'{(year - 2) & 0xFFFF}/{two_digits((year - 1) & 0xFFFF)}'
        m.paint('232A:041B', m.byte(DS, 0x12 + flag), pascal_text(season), row, 2)
        m.write('232A:039D', pascal_text(str(m.byte(seg, at + 0x11))), row, 0x10)
        m.write('232A:039D', m.pascal(DS, 4 + 7 * flag), row, 0x13)
        m.write('232A:039D', bytes([1, m.byte(seg, at)]), row, 0x1A)
        surname = m.formatted('1B55:44DC', m.word(seg, at + 1))
        m.write('232A:039D', surname, row, 0x1C)
        m.write('232A:039D', m.pascal(DS, 0x14 + 5 * flag), row, 0x27)
        names_seg, names_off = m.far(0xD7B2)
        m.write('232A:039D', m.pascal(names_seg, names_off + 16 * m.byte(seg, at + 4) - 16), row, 0x2C)
        m.write('232A:039D', amount(m.long(seg, at + 7)), row, 0x40)
        m.write('232A:039D', pascal_text(str(m.byte(seg, at + 5))), row + 1, 0x0A)
        m.write('232A:039D', pascal_text(str(m.word(seg, at + 0xB))), row + 1, 0x18)
        position = m.byte(seg, at + 6)
        second = str(m.word(seg, at + 0xD))
        if position == 0:
            second = '(' + second + ')'
        m.write('232A:039D', pascal_text(second), row + 1, 0x23)
        m.call('1998:0B9E', position, m.word(seg, at + 0xD), m.word(seg, at + 0xB), row + 1, m.byte(DS, 0x1E + (position == 0)))
        m.paint('232A:041B', m.byte(DS, 0x8708 + position), m.pascal(DS, 0x8724 + 0x13 * position), row + 1, 0x3C)
        row += 3
        m.put_word(DS, 0x7C7E, m.word(DS, 0x7C7E) + 0xF0)


def tick(m, value, row):                                           # 108F
    letter = m.byte(DS, 0xA2EA + signed8(value))
    m.paint('232A:041B', 0xE, bytes([1, letter]), row, 0x4F)


def configuration(m):                                              # 10BF
    game_seg, game_off = m.far(0xD7D2)
    settings = game_off + 0xF2
    m.screen(0x145E)
    while True:
        if len(m.calls) // len(m.ds):
            raise OverflowError('the box does not end')
        m.screen(0x49E8)
        m.attributes(0xA0 * m.byte(DS, 0x21 + m.byte(DS, 0x20)) + 2 * 0x3A - 0xA2, 0x14, 0x70)
        for k in (1, 2, 3, 4, 5):
            tick(m, m.byte(game_seg, settings + k - 1), m.byte(DS, 0x21 + k))
        tick(m, 1, m.byte(DS, 0x27))
        cursor, pressed = m.answer('232A:0F8B', (m.byte(DS, 0x20), 1))
        m.call('232A:0F8B', DS, 0x20, 6)
        m.put(DS, 0x20, cursor)
        m.put(DS, 0xDE88, pressed)
        m.put(DS, 0xDE89, 0)
        if m.byte(DS, 0xDE88) == 2:
            if m.byte(DS, 0x20) == 6:
                m.put(DS, 0xDE88, 1)
            else:
                at = settings + m.byte(DS, 0x20) - 1
                m.put(game_seg, at, m.byte(game_seg, at) == 0)
        if m.byte(DS, 0xDE88) == 1:
            return


def left_panel(m):                                                 # 1197
    game_seg, game_off = m.far(0xD7D2)
    m.screen(0x69C4)
    human = m.byte(game_seg, game_off + 4)
    club = m.byte(DS, 0xDCB9 + human)
    pool_seg, pool_off = m.far(0xDCCC)
    m.paint('232A:041B', 7, m.pascal(pool_seg, pool_off + 0xB * m.word(game_seg, game_off + 3 + 2 * human)), 5, 3)
    if club == 0:
        return
    fin_seg, fin_off = m.far(0xDCC4)
    m.write('232A:039D', amount(m.long(fin_seg, fin_off + 0x5E * human - 0xC)), 7, 3)
    m.leaves_colour('1B55:0EE3', club, 3, 3)
    clubs_seg, clubs_off = m.far(0xD7C2)
    m.write('232A:0283', pascal_text(str(m.byte(clubs_seg, clubs_off + club_record(club) + 0x36))), 8, 0x11)
    year = m.byte(game_seg, game_off + 1) + m.word(DS, 0xDCDA)
    season = f'{(year - 2) & 0xFFFF}/{two_digits((year - 1) & 0xFFFF)}'
    m.paint('232A:030C', 0xB, pascal_text(season), 9, 0x11)
    week = m.byte(game_seg, game_off) + 1
    cal_seg, cal_off = m.far(0xD7CA)
    entry = cal_off + 0xAE * club + 3 * week - 0xB1
    label = m.formatted('1B55:142B', m.byte(cal_seg, entry), week)
    m.paint('232A:041B', 5, label, 0x15, 2)
    m.call('1B55:40DF', club, week)
    if m.answer('1B55:40DF', 0) != 0:
        return
    opponent = m.byte(cal_seg, entry + 1)
    other = clubs_off + club_record(opponent)
    m.put(clubs_seg, other + 0x3A, 1)
    m.leaves_colour('1B55:0EE3', opponent, 0xD, 3)
    m.write('232A:039D', m.pascal(pool_seg, pool_off + 0xB * m.word(clubs_seg, other + 0x28)), 0xF, 3)
    league = signed8(m.byte(clubs_seg, other + 0x37))
    m.write('232A:039D', m.pascal(DS, 0xDCE6 + 16 * league), 0x11, 3)
    if league < 5:
        m.write('232A:0283', pascal_text(str(m.byte(clubs_seg, other + 0x36))), 0x12, 0x11)
    venue = m.byte(cal_seg, entry + 2) & 0xF
    m.paint('232A:030C', 5, m.pascal(DS, 0xA244 + 8 * venue), 0x16, 0x11)


def history(m):                                                    # 1A67
    seg, off = m.far(0xDCBC)
    count = sum(1 for n in range(1, 31) if m.byte(seg, off + 0x3B * n - 0x23) != 0)
    if count == 0:
        m.call('24BC:0702', pascal_text('No history available until a full season is completed'))
        return
    cursor = 1
    while True:
        if len(m.calls) // len(m.ds):
            raise OverflowError('the screen does not end')
        m.screen(0x8324)
        m.call('0006:17DC', cursor)
        m.blit()
        m.key()
        if m.byte(DS, 0xDE88) == 2:
            name = m.answer('1B55:795A', b'')
            m.call('1B55:795A')
            file = pascal_bytes(bytes(name) + b'.' + two_digits((m.word(seg, off + 0x3B * cursor - 0x14) - 2) & 0xFFFF).encode())
            m.call('0006:14E2', file)
            m.put(DS, 0xDE88, m.answer('0006:14E2', 0))
        else:
            m.call('232A:0E60', count, cursor)
            cursor = m.answer('232A:0E60', cursor)
        if m.byte(DS, 0xDE88) == 1:
            return


def rule(name, args, state, script):
    m = Machine(state, script)
    if name == '02CA':
        fixtures(m, args[0])
    elif name == '0AA0':
        nationality(m, args[0])
    elif name == '0C1E':
        transfer_log(m, args[0])
    elif name == '10BF':
        configuration(m)
    elif name == '1197':
        left_panel(m)
    else:
        history(m)
    return m.calls, {'ds': m.ds, 'regions': m.regions}
