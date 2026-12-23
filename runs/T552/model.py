"""T552: the rules of six transfer routines of the segment `01EF` (a model, checked against the routines' machine code): the club's answer to a bid (`07CC`), the scout's result page (`0DB2`), the scout's
conditions screen (`1569`) and the staff's sack (`2DDA`), hire (`2E1C`) and pool draw (`2E68`).

`rule(name, args, state, script)` -> (the calls, the state after, AX's value or None); `args` are the words in the order pushed, `state` {'ds': bytes, SS: bytes, 'regions': {name: bytes},
'segments': {name: segment}}, `script` {stub: [answers]}."""

DS, SS = 0x2864, 0x9000


def signed8(v):
    return v - 0x100 if v & 0x80 else v


def at_least(a, b):
    """a >= b as signed longs: with the sign bits flipped, the order is the unsigned one."""
    return a ^ 0x80000000 >= b ^ 0x80000000


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.regions = {key: bytearray(v) for key, v in state['regions'].items()}
        self.mem = {state['segments'][key]: v for key, v in self.regions.items()}
        self.mem[DS] = self.ds
        self.ss = bytearray(state['ss'])
        self.mem[SS] = self.ss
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

    def put_long(self, seg, off, value):
        self.put_word(seg, off, value)
        self.put_word(seg, off + 2, value >> 16)

    def far(self, at):
        return self.word(DS, at + 2), self.word(DS, at)

    def pascal(self, seg, off):
        n = self.byte(seg, off)
        return bytes([n]) + bytes(self.byte(seg, off + 1 + i) for i in range(n))

    def call(self, name, *words):
        self.calls.append((name, *words))
        if len(self.calls) // len(self.ds):            # a runaway loop
            raise OverflowError('too many calls')

    def answer(self, name, default):
        queue = self.script.get(name)
        return queue.pop(0) if queue else default

    # ---- the callees that leave something behind

    def screen(self, source):                                      # 052F(source, DS:DD5C)
        self.call('232A:052F', DS, source, DS, 0xDD5C)

    def blit(self):                                                # 26C9:0A12(DD5C's pointer, DD58's, 4000 bytes)
        seg, off = self.far(0xDD5C)
        shown_seg, shown_off = self.far(0xDD58)
        self.call('26C9:0A12', seg, off, shown_seg, shown_off, 0xFA0)

    def key(self):                                                 # 099B leaves the key in DS:DE88
        self.put_word(DS, 0xDE88, self.answer('232A:099B', 1))
        self.call('232A:099B')

    def message(self, flag, text):                                 # 232A:0098(text, flag): shown when the flag is not 0, which it returns
        if flag != 0:
            self.call('24BC:0702', bytes([len(text)]) + text)
        return flag


# ---------------------------------------------------------------- 07CC: the club's answer to a bid (the parent is the bid screen 0B1F)

def find_slot(m, seg, off, pid):
    """1B55:5C6E (and, with pid 0, 5CA9): the first of the slots 1..20 of the list whose word is pid, else 0."""
    for slot in range(1, 21):
        if m.word(seg, off + 2 * slot - 2) == pid:
            return slot
    return 0


def club_at(off, club):
    return (off + 0x3E * club - 0x3E) & 0xFFFF


def arrive(m, pid, club, slot, seg, off):
    """06E8:2CEA(pid, club, slot, list)."""
    clubs_seg, clubs_off = m.far(0xD7C2)
    players_seg, players_off = m.far(0xD7BA)
    values_seg, values_off = m.far(0xD7BE)
    m.put_word(seg, off + 2 * slot - 2, pid)
    count = club_at(clubs_off, club) + 0x32
    m.put(clubs_seg, count, m.byte(clubs_seg, count) + 1)
    m.put(players_seg, players_off + 8 * pid, club)
    m.put_long(values_seg, values_off + 0xF * pid, 0)


def bid_answer(m, frame):
    pid = m.word(SS, frame + 4)
    players_seg, players_off = m.far(0xD7BA)
    player = (players_off + 8 * pid) & 0xFFFF
    game_seg, game_off = m.far(0xD7D2)
    human = m.byte(game_seg, game_off + 4)
    other = m.byte(DS, 0x11F + human)
    if m.byte(players_seg, player) == m.byte(DS, 0xDCB9 + other):
        pool_seg, pool_off = m.far(0xDCCC)
        name = m.pascal(pool_seg, pool_off + 0xB * m.word(game_seg, game_off + 3 + 2 * other))[1:]
        text = b'Do you accept, ' + name
        m.call('232A:06E5', bytes([len(text)]) + text)
        accepted = m.answer('232A:06E5', 0)
        m.put(DS, 0xDE88, 0)
    else:
        accepted = int(at_least(m.long(SS, frame - 8), m.long(SS, frame - 4)))
        other = 0
    if accepted == 0:
        m.screen(0x171E)
    else:
        m.call('0AB9:C0A3', pid, m.word(SS, frame - 6), m.word(SS, frame - 8))
        accepted = m.answer('0AB9:C0A3', 0)
        m.put(SS, frame - 9, 1)                                   # the bid screen's done flag, whatever the contract screen answered
    if accepted != 0:
        transfer(m, pid, human, other, m.long(SS, frame - 8))
    return accepted


def transfer(m, pid, human, other, bid):
    players_seg, players_off = m.far(0xD7BA)
    club = m.byte(players_seg, players_off + 8 * pid)               # the seller's club
    m.call('1B55:6447', pid, club, 1, human, club)
    fin_seg, fin_off = m.far(0xDCC4)
    log_seg, log_off = m.far(0xDCE2)
    bought = fin_off + 0x5E * human - 0x2C
    m.put_long(fin_seg, bought, m.long(fin_seg, bought) + bid)
    m.put_long(log_seg, log_off + 0x233A * human - 0x2321, bid)
    if other != 0:
        sold = fin_off + 0x5E * other - 0x34
        m.put_long(fin_seg, sold, m.long(fin_seg, sold) + bid)
        m.call('1B55:6350', pid, m.byte(DS, 0xDCB9 + other), other, m.byte(DS, 0xDCB9 + human))
        m.put_long(log_seg, log_off + 0x233A * other - 0x2321, bid)
    clubs_seg, clubs_off = m.far(0xD7C2)
    game_seg, game_off = m.far(0xD7D2)
    own = (game_off + 0x28 * human + 0x30) & 0xFFFF                 # the buying manager's second list
    mine = m.byte(DS, 0xDCB9 + human)
    slot = find_slot(m, clubs_seg, club_at(clubs_off, mine), 0)
    if slot != 0:
        arrive(m, pid, mine, slot, clubs_seg, club_at(clubs_off, mine))
    else:
        arrive(m, pid, mine, find_slot(m, game_seg, own, 0), game_seg, own)
    if other == 0:
        m.call('06E8:2DC6', pid, club)
        return
    theirs = club_at(clubs_off, m.byte(DS, 0xDCB9 + other))
    slot = find_slot(m, clubs_seg, theirs, pid)
    if slot != 0:
        m.put_word(clubs_seg, theirs + 2 * slot - 2, 0)
    else:                                                            # the buyer's second list, not the seller's; slot 0 is the word before it
        m.put_word(game_seg, own + 2 * find_slot(m, game_seg, own, pid) - 2, 0)
    m.put(clubs_seg, theirs + 0x32, m.byte(clubs_seg, theirs + 0x32) - 1)


# ---------------------------------------------------------------- 0DB2: the scout's result page (the page, the panel, one key)

def result_page(m, top, row, kind, done_seg, done_off):
    m.call('01EF:0626', top, kind)
    last = (top + row - 1) & 0xFFFF
    count = m.word(DS, 0xD686)
    m.call('232A:0167', last, 1, count, 0x18, 0x3C)
    m.call('232A:0203', (row + 3) & 0xFFFF, 0x3B, 0xE)
    if count == 0:
        m.call('0AB9:95B3', 0)
    else:
        m.call('0AB9:95B3', m.word(DS, 0xD1DA + 2 * last))
    m.screen(0x24C4)
    if kind == 2:
        m.screen(0x2B5A)
        m.screen(0x2B64)
    m.blit()
    m.key()
    m.put(done_seg, done_off, m.byte(DS, 0xDE88) == 1)
    if m.byte(DS, 0xDE88) == 0x0D:
        m.put(DS, 0x9A2A, m.byte(DS, 0x9A2A) == 0)


# ---------------------------------------------------------------- 1569: the scout's conditions screen and the list loop (its frame is at START - 6)

def paint(m, attribute, text, row, column):
    m.call('232A:041B', attribute, text, row & 0xFF, column & 0xFF, DS, 0xDD5C)


def cell(m, value, row_index, column):
    """A flag cell: the mark character and attribute of the flag's value (DS:0122, DS:0124), at the row DS:0125[row_index]."""
    v = signed8(value)
    paint(m, m.byte(DS, 0x124 + v), bytes([1, m.byte(DS, 0x122 + v)]), m.byte(DS, 0x125 + row_index), column)


def conditions_page(m, rec_seg, rec):
    m.screen(0x3EBC)
    for i in range(14):
        paint(m, m.byte(DS, 0x8708 + i), m.pascal(DS, 0x8724 + 0x13 * i), m.byte(DS, 0x125 + i + 9), m.byte(DS, 0x197 + i + 9) + 1)
    for i in range(1, 9):
        cell(m, m.byte(rec_seg, rec + i + 0x1C), i + 0x1D, 0x4E)
    for i in range(14):
        cell(m, m.byte(rec_seg, rec + i + 8), i + 9, 0x31)
    for i in range(1, 9):
        cell(m, m.byte(rec_seg, rec + i - 1), i, 0x1A)
    for i in range(1, 7):
        cell(m, m.byte(rec_seg, rec + i + 0x15), i + 0x16, 0x3D)
    cursor = m.byte(DS, 0x1E3)
    m.call('232A:0203', m.byte(DS, 0x125 + cursor), m.byte(DS, 0x197 + cursor), m.byte(DS, 0x1BD + cursor))
    m.blit()
    m.key()


def press(m, rec_seg, rec):
    """Return flips the flag under the cursor; in a pair cell (ids 0x1E..0x25) a dark first flag of the pair switches the other on."""
    cursor = m.byte(DS, 0x1E3)
    m.put(rec_seg, rec + cursor - 1, m.byte(rec_seg, rec + cursor - 1) == 0)
    if 0x1E <= cursor <= 0x25:
        if m.byte(rec_seg, rec + cursor - cursor % 2 - 1) == 0:
            step = signed8(m.byte(DS, 0xA338 + 1 - cursor % 2))
            m.put(rec_seg, rec + cursor + step - 1, 1)


def walk(m, frame):                                                 # 13BD(bp), stubbed
    m.call('01EF:13BD', frame)
    count, players = m.answer('01EF:13BD', (0, []))
    m.put_word(DS, 0xD686, count)
    for i, pid in enumerate(players):
        m.put_word(DS, 0xD1DA + 2 * (i + 1), pid)
    m.put_word(SS, frame - 6, 1)
    m.put(DS, 0x1E3, 1)


def result_list(m, frame):
    """The list the search built: a page, a key; Return opens the bid; Escape ends it."""
    while True:
        result_page(m, m.word(SS, frame - 6), m.byte(DS, 0x1E3), 2, SS, frame - 0xB)
        count = m.word(DS, 0xD686)
        if m.byte(DS, 0xDE88) != 2:
            m.call('232A:0FD7', DS, 0x1E3, SS, frame - 6, 0x14, count)
            moved = m.answer('232A:0FD7', None)
            if moved is not None:
                m.put(DS, 0x1E3, moved[0])
                m.put_word(SS, frame - 6, moved[1])
        elif count != 0:
            pid = m.word(DS, 0xD1DA + 2 * ((m.byte(DS, 0x1E3) + m.word(SS, frame - 6) - 1) & 0xFFFF))
            m.call('01EF:0D49', pid)
            players_seg, players_off = m.far(0xD7BA)
            club = m.answer('01EF:0D49', None)
            if club is not None:
                m.put(players_seg, players_off + 8 * pid, club)
            game_seg, game_off = m.far(0xD7D2)
            if m.byte(players_seg, players_off + 8 * pid) == m.byte(DS, 0xDCB9 + m.byte(game_seg, game_off + 4)):
                walk(m, frame)
        if m.byte(SS, frame - 0xB) != 0:
            return


def scout_screen(m, frame):
    game_seg, game_off = m.far(0xD7D2)
    human = m.byte(game_seg, game_off + 4)
    rec = (game_off + 0x25 * human + 0x83) & 0xFFFF
    club = m.byte(DS, 0xDCB9 + human)
    if club == 0:
        return
    clubs_seg, clubs_off = m.far(0xD7C2)
    if m.message(int(m.word(clubs_seg, club_at(clubs_off, club) + 0x2E) == 0), b"You don't have a scout") != 0:
        return
    while True:
        m.put(DS, 0x1E3, 0x1D)
        m.put(game_seg, rec + 0x1C, 0)
        m.screen(0x6322)
        while m.byte(game_seg, rec + 0x1C) == 0:
            conditions_page(m, game_seg, rec)
            cursor = m.byte(DS, 0x1E3)
            key = m.byte(DS, 0xDE88)
            if key == 7:
                m.put(DS, 0x1E3, m.byte(DS, 0x14B + cursor))
            elif key == 8:
                m.put(DS, 0x1E3, m.byte(DS, 0x171 + cursor))
            elif key == 1:
                return
            else:
                m.call('232A:0EC4', DS, 0x1E3, 0x25)
                moved = m.answer('232A:0EC4', None)
                if moved is not None:
                    m.put(DS, 0x1E3, moved)
            if m.byte(DS, 0xDE88) == 2:
                press(m, game_seg, rec)
        walk(m, frame)
        if m.message(int(m.word(DS, 0xD686) == 0), b'There are no players fitting these conditions') == 0:
            result_list(m, frame)


# ---------------------------------------------------------------- the staff routines

def staff_entry(m, entry):
    seg, off = m.far(0xDCC8)
    return seg, (off + 4 * entry) & 0xFFFF


def club_staff_word(m, club, kind):
    seg, off = m.far(0xD7C2)
    return seg, (off + 0x3E * club - 0x16 + 2 * signed8(kind)) & 0xFFFF


def sack(m, entry, club):
    if entry == 0:
        return
    seg, rec = staff_entry(m, entry)
    m.put(seg, rec + 1, m.byte(seg, rec))
    m.put(seg, rec, 0)
    m.put_word(*club_staff_word(m, club, m.byte(seg, rec + 3)), 0)


def hire(m, entry, club):
    seg, rec = staff_entry(m, entry)
    if m.byte(seg, rec) != 0:
        m.put(seg, rec + 1, m.byte(seg, rec))
    m.put(seg, rec, club)
    m.put_word(*club_staff_word(m, club, m.byte(seg, rec + 3)), entry)


def draw_free(m, kind):
    """The first free staff entry from a random place of the kind's window of 200, wrapping, skipping the two human managers' entries."""
    m.call('232A:076D', 0xC7)
    drawn = m.answer('232A:076D', 1)
    base = m.word(DS, 0x272 + 2 * signed8(kind & 0xFF))
    entry = (base + drawn - 1) & 0xFFFF
    game_seg, game_off = m.far(0xD7D2)
    seen = []
    while True:
        seg, off = m.far(0xDCC8)
        taken = m.byte(seg, off + ((4 * entry) & 0xFFFF)) != 0
        if not taken and entry != m.word(game_seg, game_off + 5) and entry != m.word(game_seg, game_off + 7):
            return entry
        entry = (entry + 1) & 0xFFFF
        if (base + 0xC7) & 0xFFFF < entry:
            entry = base
        seen.append(entry)
        if len(seen) // len(m.ds):
            raise OverflowError('no free entry')


def rule(name, args, state, script):
    """(the calls, the state after, AX's low byte for 07CC, AX for 2E68, else None)."""
    m = Machine(state, script)
    value = None
    if name == '07CC':
        value = bid_answer(m, args[0])
    elif name == '0DB2':
        top, row, kind, done_seg, done_off = args
        result_page(m, top, row, kind, SS, done_off)
    elif name == '1569':
        scout_screen(m, state['frame'])
    elif name == '2DDA':
        sack(m, args[0], args[1])
    elif name == '2E1C':
        hire(m, args[0], args[1])
    else:
        value = draw_free(m, args[0])
    return m.calls, {'ds': m.ds, 'ss': m.ss, 'regions': m.regions}, value
