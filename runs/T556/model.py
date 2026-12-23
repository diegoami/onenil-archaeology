"""T556: the rules of the offer for a human club's player (`06E8:36EA`), the season end's contract question (`30CB`), the club's history screen (`1E98`), the funds and debt test (`1B55:3673`, `36B5`) and the
fixtures screen (`42D7`): a model, checked against the routines' machine code.

`rule(name, args, state, script)` -> (the calls, the state after, the value returned); `args` are the words in the order pushed, `state` {'ds': bytes, 'ss': bytes, 'regions': {name: bytes}, 'segments': {name:
segment}}, `script` {stub: [answers]}."""

DS = 0x2864
MASK = 0xFFFFFFFF


class Machine:
    def __init__(self, state, script):
        self.ds = bytearray(state['ds'])
        self.ss = bytearray(state['ss'])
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

    def put_long(self, seg, off, value):
        self.put_word(seg, off, value)
        self.put_word(seg, off + 2, value >> 16)

    def far(self, at):
        return self.word(DS, at + 2), self.word(DS, at)

    def pascal(self, seg, off):
        n = self.byte(seg, off)
        return bytes([n]) + bytes(self.byte(seg, off + 1 + i) for i in range(n))

    def local(self, frame, back):                # a word of the caller's frame (in the stack segment)
        at = (frame - back) & 0xFFFF
        return self.ss[at] | self.ss[at + 1] << 8

    def set_local(self, frame, back, value):
        at = (frame - back) & 0xFFFF
        self.ss[at] = value & 0xFF
        self.ss[at + 1] = value >> 8 & 0xFF

    def copy(self, source, target, count):       # the runtime's copy of bytes between two far pointers
        data = [self.byte(source[0], source[1] + i) for i in range(count)]
        for i, b in enumerate(data):
            self.put(target[0], target[1] + i, b)

    def call(self, name, *words):
        self.calls.append((name, *words))

    def answer(self, name, default):
        queue = self.script.get(name)
        return queue.pop(0) if queue else default

    # ---- the stubbed callees that leave something behind

    def screen(self, source):                                      # 052F(source, DS:DD5C)
        self.call('232A:052F', DS, source, DS, 0xDD5C)

    def paint(self, proc, colour, text, row, column):
        self.call(proc, colour, text, row & 0xFF, column & 0xFF, DS, 0xDD5C)
        self.put_word(DS, 0xDD64, colour & 0xFF)

    def write(self, proc, text, row, column):
        self.call(proc, self.word(DS, 0xDD64), text, row & 0xFF, column & 0xFF, DS, 0xDD5C)

    def badge(self, name, *words):                                  # 0EE3, 1542: they leave a colour
        self.call(name, *words)
        self.put_word(DS, 0xDD64, self.answer(name, 0))

    def surname(self, pid):                                         # 44DC
        self.call('1B55:44DC', pid)
        return pascal_bytes(self.answer('1B55:44DC', b''))

    def position_colour(self, pid, position):                      # 724A
        self.call('1B55:724A', pid, position)
        return self.answer('1B55:724A', 0)


def pascal_bytes(data):
    return bytes([len(data)]) + bytes(data)


def pascal_text(text):
    return pascal_bytes(text.encode('latin-1'))


def signed8(value):
    return value - ((value & 0x80) << 1)


def signed32(value):
    value &= MASK
    return value - ((value >> 31) << 32)


def quotient(value, divisor):                                      # the runtime's signed division: towards zero (32-bit values: exact in a float)
    return int(value / divisor)


# ---------------------------------------------------------------- 3673, 36B5

def funds(m, manager):                                              # 3673
    seg, off = m.far(0xDCC4)
    base = off + 0x5E * manager - 0x5E
    return (m.long(seg, base + 0x52) - m.long(seg, base + 0x32) - m.long(seg, base + 0x3A) + m.long(seg, base + 0x2A)) & MASK


def facility(m, club):                                              # 35F5's sum: the club's byte of the table `DS:DCC8` and its place, as a 16-bit word
    clubs_seg, clubs_off = m.far(0xD7C2)
    region_seg, region_off = m.far(0xDCC8)
    m.call('1B55:265B', club)
    place = m.answer('1B55:265B', 1)
    row = m.word(clubs_seg, clubs_off + 0x3E * club - 0xE)
    return (m.byte(region_seg, region_off + 4 * row + 2) + place) & 0xFFFF


def debt_test(m, manager):                                          # 36B5
    club = m.byte(DS, 0xDCB9 + manager)
    if club == 0:
        return 0
    balance = funds(m, manager)
    if signed32(balance) >= 0:
        return 0
    total = facility(m, club)
    if total >= 0x8000:             # a negative facility: every debt is over it (but the balance -2^31, whose size stays negative)
        return 0 if balance == 0x80000000 else 1
    limit = total // 2 * 10000 * 2                                  # 35F5 and 364E
    return 1 if signed32(-balance) > limit else 0


# ---------------------------------------------------------------- the sale's bookkeeping

def keep_record(m, entry, pid, value):                              # 6308
    p8_seg, p8_off = m.far(0xD7BA)
    nat_seg, nat_off = m.far(0xD7AA)
    seg, off = entry
    m.put(seg, off + 4, m.byte(nat_seg, nat_off + pid))
    m.put_word(seg, off, pid)
    m.put_word(seg, off + 2, value)
    m.put(seg, off + 5, m.byte(p8_seg, p8_off + 8 * pid + 7))


def log_transfer(m, pid, club, manager, buyer):                     # 6350
    p8_seg, p8_off = m.far(0xD7BA)
    p15_seg, p15_off = m.far(0xD7BE)
    log_seg, log_off = m.far(0xDCE2)
    game_seg, game_off = m.far(0xD7D2)
    nat_seg, nat_off = m.far(0xD7AA)
    block = log_off + 0x233A * manager - 0x233A
    m.copy((log_seg, block), (log_seg, block + 0x12), 0x2316)
    at = block + 0x12
    p8, p15 = p8_off + 8 * pid, p15_off + 15 * pid
    m.put(log_seg, at, m.byte(nat_seg, nat_off + pid))
    m.put_word(log_seg, at + 1, pid)
    m.put(log_seg, at + 3, m.byte(DS, 0xDCB9 + manager) == club)
    m.put(log_seg, at + 4, buyer)
    m.put(log_seg, at + 5, m.byte(p8_seg, p8 + 1))
    m.put_word(log_seg, at + 0xB, m.word(p15_seg, p15))
    m.put_word(log_seg, at + 0xD, m.word(p15_seg, p15 + 2))
    m.put(log_seg, at + 6, m.byte(p8_seg, p8 + 7))
    m.put_word(log_seg, at + 0xF, m.byte(game_seg, game_off + 1))
    m.put(log_seg, at + 0x11, m.byte(game_seg, game_off))


def record_player(m, pid, club, transfer):                          # 6447 (`transfer`: the manager and the buyer of a sale, or None)
    p8_seg, p8_off = m.far(0xD7BA)
    p15_seg, p15_off = m.far(0xD7BE)
    rec_seg, rec_off = m.far(0xDCC0)
    rec = rec_off + 0x2E * club - 0x2E
    p15 = p15_off + 15 * pid
    if m.word(p15_seg, p15) > m.word(rec_seg, rec + 0x2A):
        keep_record(m, (rec_seg, rec + 0x28), pid, m.word(p15_seg, p15))
    if transfer:
        log_transfer(m, pid, club, *transfer)
    if m.byte(p8_seg, p8_off + 8 * pid + 7) == 0:
        return
    if m.byte(p15_seg, p15 + 5) > m.word(rec_seg, rec + 0x1E):
        keep_record(m, (rec_seg, rec + 0x1C), pid, m.byte(p15_seg, p15 + 5))
    if m.word(p15_seg, p15 + 2) > m.word(rec_seg, rec + 0x24):
        keep_record(m, (rec_seg, rec + 0x22), pid, m.word(p15_seg, p15 + 2))


def news_line(m, pid, frame):                                       # 346F (the frame of the week's pass `3A1D`)
    p8_seg, p8_off = m.far(0xD7BA)
    nat_seg, nat_off = m.far(0xD7AA)
    count = (m.local(frame, 0xE) + 1) & 0xFFFF
    m.set_local(frame, 0xE, count)
    if count == 1:
        m.screen(0x2706)
        m.screen(0x4EDA)
        for row in range(3, 15):
            m.badge('1B55:0EE3', 0, row, 0x21)
            m.badge('1B55:0EE3', 0, row, 0x36)
        m.set_local(frame, 2, 2)
    if m.local(frame, 2) >= 14:
        return
    m.set_local(frame, 2, m.local(frame, 2) + 1)
    colour = m.position_colour(pid, m.byte(p8_seg, p8_off + 8 * pid + 7))
    letter = m.byte(nat_seg, nat_off + pid)
    row = m.local(frame, 2) & 0xFF
    m.paint('232A:041B', colour, bytes([1, letter]), row, 0xC)
    m.write('232A:039D', m.surname(pid), row, 0xE)
    m.badge('1B55:0EE3', m.local(frame, 8), m.local(frame, 2), 0x21)
    m.badge('1B55:0EE3', m.local(frame, 6), m.local(frame, 2), 0x36)


def join_club(m, pid, buyer, index, list_at):                       # 2CEA
    clubs_seg, clubs_off = m.far(0xD7C2)
    p8_seg, p8_off = m.far(0xD7BA)
    p15_seg, p15_off = m.far(0xD7BE)
    record = clubs_off + 0x3E * buyer - 0x3E
    m.put_word(clubs_seg, list_at + 2 * index - 2, pid)
    m.put(clubs_seg, record + 0x32, m.byte(clubs_seg, record + 0x32) + 1)
    m.put(p8_seg, p8_off + 8 * pid, buyer)
    m.put_long(p15_seg, p15_off + 15 * pid, 0)


def mark_rival(m, pid):                                             # 3378
    clubs_seg, clubs_off = m.far(0xD7C2)
    p8_seg, p8_off = m.far(0xD7BA)
    p15_seg, p15_off = m.far(0xD7BE)
    record = clubs_off + 0x3E * m.byte(p8_seg, p8_off + 8 * pid) - 0x3E
    for i in range(m.byte(clubs_seg, record + 0x32), 0, -1):
        other = m.word(clubs_seg, record + 2 * i - 2)
        if other != 0 and other != pid and m.byte(p8_seg, p8_off + 8 * other + 7) == m.byte(p8_seg, p8_off + 8 * pid + 7):
            m.put(p15_seg, p15_off + 15 * other + 0xD, 2)
            return


def arrive(m, pid, frame):                                          # 3576
    clubs_seg, clubs_off = m.far(0xD7C2)
    p8_seg, p8_off = m.far(0xD7BA)
    m.set_local(frame, 8, m.byte(p8_seg, p8_off + 8 * pid))
    news_line(m, pid, frame)
    buyer = m.local(frame, 6)
    index = (m.byte(clubs_seg, clubs_off + 0x3E * buyer - 0xC) + 1) & 0xFFFF
    join_club(m, pid, buyer, index, clubs_off + 0x3E * buyer - 0x3E)
    m.call('1B55:6557', pid)
    goalkeeper = m.byte(p8_seg, p8_off + 8 * pid + 7) == 0
    if not goalkeeper:
        m.call('24BC:0D3F')
        if m.answer('24BC:0D3F', 0) == 0:
            return
    mark_rival(m, pid)


def slot_of(m, seg, list_at, pid):                                  # 5C6E: the first of twenty words that is the player, else 0
    for i in range(1, 21):
        if m.word(seg, list_at + 2 * i - 2) == pid:
            return i
    return 0


# ---------------------------------------------------------------- 36EA with 35FB and 342F

def offer_amount(m, pid, has_contract):                             # 35FB after its first screen: the value and the contract's or the tribunal's factor
    p15_seg, p15_off = m.far(0xD7BE)
    p8_seg, p8_off = m.far(0xD7BA)
    m.call('1B55:485D', pid, m.byte(p8_seg, p8_off + 8 * pid + 4))
    value = m.answer('1B55:485D', 0)
    if has_contract:
        if m.byte(p15_seg, p15_off + 15 * pid + 0xD) == 0:
            value = quotient(signed32(value * 4), 3) & MASK
        return value
    m.call('232A:076D', 3)
    drawn = m.answer('232A:076D', 1)
    return quotient(signed32(value * m.byte(DS, 0x379 + drawn)), 10) & MASK


def upper(key):
    return key - 0x20 if 0x61 <= key <= 0x7A else key


def offer(m, pid, frame):                                           # 36EA
    p8_seg, p8_off = m.far(0xD7BA)
    p15_seg, p15_off = m.far(0xD7BE)
    nat_seg, nat_off = m.far(0xD7AA)
    p8, p15 = p8_off + 8 * pid, p15_off + 15 * pid
    screen, saved, shown = m.far(0xDD5C), m.far(0xDD60), m.far(0xDD58)
    m.copy(screen, saved, 0xFA0)
    manager = 1 if m.byte(p8_seg, p8) == m.byte(DS, 0xDCBA) else 2
    has_contract = m.byte(p15_seg, p15 + 0xC) != 0
    sell = not has_contract
    code = m.byte(p8_seg, p8 + 4)
    m.call('1B55:49D7', pid)
    m.put(p8_seg, p8 + 4, m.answer('1B55:49D7', 0))
    m.screen(0x2030 if has_contract else 0x2060)
    amount = offer_amount(m, pid, has_contract)
    colour = m.position_colour(pid, m.byte(p8_seg, p8 + 6))
    m.paint('232A:041B', colour, m.surname(pid), 0x19, 0x16 if has_contract else 1)
    m.put(p8_seg, p8 + 4, code)
    while True:
        if len(m.calls) // len(m.ds):
            raise OverflowError('the offer does not end')
        m.call('0AB9:95B3', pid)
        drawn = m.answer('0AB9:95B3', None)          # the player's panel is drawn into the buffer (the stub writes one byte)
        if drawn is not None:
            m.put(screen[0], screen[1] + drawn[0], drawn[1])
        m.screen(0x2828)
        m.badge('1B55:0EE3', m.local(frame, 6), 4, 0x3D)
        if not has_contract:
            m.screen(0x2004)
            m.paint('232A:041B', 0xB, pascal_text(' PAY '), 7, 0x42)
        colour = m.position_colour(pid, m.byte(p8_seg, p8 + 6))
        m.paint('232A:041B', colour, bytes([1, m.byte(nat_seg, nat_off + pid)]), 0x12, 0x43)
        m.write('232A:039D', m.surname(pid), 0x12, 0x45)
        m.put_word(DS, 0xDD64, 0x70)
        m.call('1B55:101E', amount >> 16, amount & 0xFFFF, 0xC, 0x4C)
        m.copy(screen, shown, 0xFA0)
        m.call('232A:099B')
        key = upper(m.answer('232A:099B', 1))
        m.put(DS, 0xDE88, key)
        toggle = key == 0x0D
        ends = not toggle and (not has_contract or m.byte(DS, 0xA2CA + key // 8) >> key % 8 & 1 == 1)
        if toggle:
            m.put(DS, 0x9A2A, m.byte(DS, 0x9A2A) == 0)
        elif key == 0x59:
            sell = True
        elif key in (0x4E, 1) and has_contract:
            overruled = debt_test(m, manager)
            if overruled:
                m.call('24BC:0702', pascal_text('Your chairman overrules you'))
            sell = overruled == 1
        if ends:
            break
    m.copy(saved, screen, 0xFA0)
    if sell:
        sale(m, pid, frame, manager, amount)


def sale(m, pid, frame, manager, amount):                           # 36EA from 3913
    p8_seg, p8_off = m.far(0xD7BA)
    clubs_seg, clubs_off = m.far(0xD7C2)
    game_seg, game_off = m.far(0xD7D2)
    fin_seg, fin_off = m.far(0xDCC4)
    log_seg, log_off = m.far(0xDCE2)
    record_player(m, pid, m.byte(p8_seg, p8_off + 8 * pid), (manager, m.local(frame, 6)))
    arrive(m, pid, frame)
    seller = m.local(frame, 8)
    record = clubs_off + 0x3E * seller - 0x3E
    slot = slot_of(m, clubs_seg, record, pid)
    if slot != 0:
        m.put_word(clubs_seg, record + 2 * slot - 2, 0)
    else:
        second = game_off + 0x28 * manager + 0x30
        m.put_word(game_seg, second + 2 * slot_of(m, game_seg, second, pid) - 2, 0)
    m.put(clubs_seg, record + 0x32, m.byte(clubs_seg, record + 0x32) - 1)
    account = fin_off + 0x5E * manager - 0x34
    m.put_long(fin_seg, account, m.long(fin_seg, account) + amount)
    m.put_long(log_seg, log_off + 0x233A * manager - 0x2321, amount)
    m.put(p8_seg, p8_off + 8 * pid + 6, m.byte(p8_seg, p8_off + 8 * pid + 7))


# ---------------------------------------------------------------- 30CB

def season_contract(m, club, pid, list_seg, list_off, slot):        # 30CB
    clubs_seg, clubs_off = m.far(0xD7C2)
    p15_seg, p15_off = m.far(0xD7BE)
    m.call('06E8:3082', DS, 0x211A, DS, 0x222E, pid)
    if m.answer('06E8:3082', 0) == 0:
        m.call('1B55:67BD', list_seg, list_off, slot)
        count = clubs_off + 0x3E * club - 0xC
        m.put(clubs_seg, count, m.byte(clubs_seg, count) - 1)
        return
    m.call('0AB9:C0A3', pid, 0, 0)
    if m.answer('0AB9:C0A3', 0) == 0:
        m.put(p15_seg, p15_off + 15 * pid + 0xD, 2)


# ---------------------------------------------------------------- 1E98

def cup_line(m, entry, row):                                        # 1D94
    seg, off = entry
    if m.byte(seg, off) == 0:
        return
    m.badge('1B55:0EE3', 0, row, 0x3D)
    names_seg, names_off = m.far(0xD7B2)
    venue = signed8(m.byte(seg, off + 1))
    m.paint('232A:041B', m.byte(DS, 0xA23C + venue), m.pascal(names_seg, names_off + 16 * m.byte(seg, off) - 16), row, 0x3D)
    m.badge('1B55:1542', m.byte(seg, off + 2), row, 0x38)


def player_line(m, entry, row):                                     # 1E05
    seg, off = entry
    if m.word(seg, off + 2) == 0:
        return
    name = bytes([m.byte(seg, off + 4)]) + b' ' + m.surname(m.word(seg, off))[1:]
    m.paint('232A:041B', m.byte(DS, 0x8708 + m.byte(seg, off + 5)), pascal_bytes(name), row, 0x31)
    m.write('232A:0283', pascal_text(str(m.word(seg, off + 2))), row, 0x42)


def offer_squad(m, club, seg, list_at):                             # 1D4F
    for i in range(20):
        pid = m.word(seg, list_at + 2 * i)
        if pid != 0:
            record_player(m, pid, club, None)


def history_screen(m, club):                                        # 1E98
    rec_seg, rec_off = m.far(0xDCC0)
    rec = rec_off + 0x2E * club - 0x2E
    m.screen(0x72DE)
    m.screen(0x6322)
    for i in range(5):
        m.paint('232A:041B', m.byte(DS, 0xA23C + i), m.pascal(DS, 0xDCE6 + 16 * i), i + 4, 0x1A)
        m.write('232A:0283', pascal_text(str(m.byte(rec_seg, rec + i))), i + 4, 0x2E)
    m.badge('1B55:0EE3', club, 0xE, 0x3F)
    for i in range(2):
        m.write('232A:0283', pascal_text(str(m.byte(rec_seg, rec + 5 + i))), 3, m.byte(DS, 0x356 + i))
        m.write('232A:0283', pascal_text(str(m.byte(rec_seg, rec + 7 + i))), 4, m.byte(DS, 0x356 + i))
    m.write('232A:0283', pascal_text(str(m.byte(rec_seg, rec + 9))), 0xB, 0x33)
    m.write('232A:0283', pascal_text(str(m.word(rec_seg, rec + 0xA))), 0xC, 0x33)
    for i in range(2):
        for k, field in enumerate((0xC, 0xE, 0x10, 0x12)):
            m.write('232A:0283', pascal_text(str(m.byte(rec_seg, rec + field + i))), 0xD + k, m.byte(DS, 0x358 + i))
    cup_line(m, (rec_seg, rec + 0x14), 7)
    cup_line(m, (rec_seg, rec + 0x18), 0xA)
    saved = [rec + entry + field for entry in (0x1C, 0x22, 0x28) for field in (0, 1, 2, 3, 4, 5)]          # three entries of six bytes
    kept = [m.byte(rec_seg, at) for at in saved]
    clubs_seg, clubs_off = m.far(0xD7C2)
    offer_squad(m, club, clubs_seg, clubs_off + 0x3E * club - 0x3E)
    if club in (m.byte(DS, 0xDCBA), m.byte(DS, 0xDCBB)):
        manager = 1 if m.byte(DS, 0xDCBA) == club else 2
        game_seg, game_off = m.far(0xD7D2)
        offer_squad(m, club, game_seg, game_off + 0x28 * manager + 0x30)
    for k, row in enumerate((0x13, 0x14, 0x15)):
        player_line(m, (rec_seg, rec + 0x1C + 6 * k), row)
    for at, b in zip(saved, kept):
        m.put(rec_seg, at, b)


# ---------------------------------------------------------------- 42D7

def fixtures_screen(m, week):                                       # 42D7
    if ((week + 1) & 0xFFFF) > 0x3A:
        return
    m.call('1B55:421A' if m.byte(DS, 0xA26A + week) != 0 else '1B55:791E', week)
    listed = m.answer('1B55:421A' if m.byte(DS, 0xA26A + week) != 0 else '1B55:791E', [])
    m.put_word(DS, 0xD686, len(listed))
    for i, b in enumerate(listed):
        m.put(DS, 0xD4FC + i, b)
    if m.word(DS, 0xD686) == 0:
        return
    top, cursor = 1, 1
    while True:
        if len(m.calls) // len(m.ds):
            raise OverflowError('the screen does not end')
        m.screen(0x2906)
        m.screen(0x4342)
        m.paint('232A:030C', 0xB, pascal_text(str(week)), 2, 0x18)
        selected = (cursor + top - 1) & 0xFFFF
        row = 6
        for index in range(top, top + 0x10):          # (a top above 0xFFF0 lists nothing either way: no list is that long)
            if index > m.word(DS, 0xD686):
                continue
            m.paint('232A:030C', 5, pascal_text(str(index)), row, 0x11)
            club = m.byte(DS, 0xD4FB + index)
            cal_seg, cal_off = m.far(0xD7CA)
            entry = cal_off + 0xAE * club + 3 * week - 0xB1
            clubs_seg, clubs_off = m.far(0xD7C2)
            if m.byte(clubs_seg, clubs_off + 0x3E * club - 4) != 0:
                m.paint('232A:041B', 0xE, bytes([1, 0xFB]), row, 0x13)
            m.call('1B55:167D', club, week, row, 0x27)
            m.call('1B55:142B', m.byte(cal_seg, entry), week & 0xFF)
            label = pascal_bytes(m.answer('1B55:142B', b''))
            m.paint('232A:041B', 5, label, row, 0x3E)
            row += 1
        m.screen(0x1CFC)
        seg, off = m.far(0xDD5C)
        m.put(seg, off + 0xA0 * (cursor + 5) + 2 * 0x13 - 0xA1, 0x70)
        m.call('232A:0167', selected, 1, m.word(DS, 0xD686), 0x17, 0x16)
        m.copy((seg, off), m.far(0xDD58), 0xFA0)
        m.call('232A:099B')
        m.put(DS, 0xDE88, m.answer('232A:099B', 1))
        if m.byte(DS, 0xDE88) == 2:
            m.call('1B55:4119', m.byte(DS, 0xD4FB + selected))
        else:
            m.call('232A:0FD7', cursor, top, 0x10, m.word(DS, 0xD686))
            cursor, top = m.answer('232A:0FD7', (cursor, top))
        if m.byte(DS, 0xDE88) == 1:
            return


def rule(name, args, state, script):
    m = Machine(state, script)
    value = None
    if name == '36EA':
        offer(m, args[0], args[1])
    elif name == '30CB':
        season_contract(m, args[0], args[1], args[2], args[3], args[4])
    elif name == '1E98':
        history_screen(m, args[0])
    elif name == '3673':
        value = funds(m, args[0])
    elif name == '36B5':
        value = debt_test(m, args[0])
    else:
        fixtures_screen(m, args[0])
    return m.calls, {'ds': m.ds, 'regions': m.regions, 'ss': m.ss}, value
