"""T648 (F643): the made-up finance records the statement is drawn over, and the named states.

No name or byte of the original's data files is used: two invented clubs, two invented managers, invented numbers."""
import struct

# the name is at most 10 letters: the managers' rows are 11 bytes
MANAGERS = {1: ('J', 'JO INVENT'), 2: ('M', 'MAX MADEUP')}
# the finance record's fields: name -> (offset, size in bytes, signed); R is the record of manager m, 0x5E bytes
FIELDS = {'seats': (0x00, 2, False), 'work': (0x02, 2, False), 'staff': (0x04, 2, False), 'tv': (0x06, 4, True), 'radio': (0x0A, 4, True), 'sponsor': (0x0E, 4, True),
          'handout': (0x12, 4, True), 'sundries': (0x16, 4, True), 'gate_new': (0x1A, 4, True), 'gate': (0x1E, 4, True), 'prize_new': (0x22, 4, True), 'prize': (0x26, 4, True),
          'sold_new': (0x2A, 4, True), 'sold': (0x2E, 4, True), 'bought_new': (0x32, 4, True), 'bought': (0x36, 4, True), 'contracts_new': (0x3A, 4, True),
          'contracts': (0x3E, 4, True), 'interest': (0x42, 4, True), 'ground': (0x46, 4, True), 'salaries': (0x4A, 4, True), 'bonuses': (0x4E, 4, True),
          'funds': (0x52, 4, True), 'total_in': (0x56, 4, True), 'total_out': (0x5A, 4, True)}
RECORD = 0x5E
PRINTED_FIELDS = ('gate', 'prize', 'tv', 'radio', 'sold', 'sponsor', 'handout', 'total_in', 'salaries', 'bonuses', 'staff', 'ground', 'bought', 'contracts', 'interest',
                  'sundries', 'total_out', 'funds')

# the ordinary week: every printed field with a value of its own
ORDINARY = {'gate': 184250, 'prize': 12000, 'tv': 10000, 'radio': 1000, 'sold': 250000, 'sponsor': 38000, 'handout': 5000, 'total_in': 500250, 'salaries': 55670, 'bonuses': 11134,
            'staff': 9500, 'ground': 4200, 'bought': 370000, 'contracts': 37000, 'interest': 3, 'sundries': 1234, 'total_out': 488741, 'funds': 382027}


def every(value):
    """all the printed fields `value` (the staff word holds 16 bits of it)"""
    return {name: (value & 0xFFFF if name == 'staff' else value) for name in PRINTED_FIELDS}


def widths(sign=1):
    """one number of each width, 1 to 10 digits, over the printed fields"""
    values = (7, 42, 999, 1000, 54321, 100000, 1234567, 10000000, 987654321, 2000000000)
    out = {}
    for k, name in enumerate(PRINTED_FIELDS):
        value = sign * values[k % len(values)]
        out[name] = value & 0xFFFF if name == 'staff' else value
    return out


def world(*, manager=1, club=3, second=0, fields=None, other=None, name='INVENTED TOWN', other_name='MADEUP ROVERS', level=2, capacity=40,
          standing=100, youth=0, default_youth=60, staff_index=2, staff_byte=50):
    """A made-up world as data. `manager` is the one looking, `club` his or her club (0: none), `second` the other manager's club. `fields` are the finance record of `manager`
    (`ORDINARY` over zeros unless given), `other` the other manager's. The last five numbers make the overdraft (`35F5`): the club's bytes +0x33, +0x36 (0: the byte +5 of
    the player row the club's first word names, `default_youth`), its word +0x30 and the byte +2 of the staff row that word names."""
    mine = dict(ORDINARY if fields is None else fields)
    return {'manager': manager, 'clubs_of': {manager: club, 3 - manager: second}, 'fields': {manager: mine, 3 - manager: dict(other or {})}, 'name': name,
            'other_name': other_name, 'level': level, 'capacity': capacity, 'standing': standing, 'youth': youth, 'default_youth': default_youth,
            'staff_index': staff_index, 'staff_byte': staff_byte}


def record_bytes(fields):
    out = bytearray(RECORD)
    for name, value in fields.items():
        at, size, signed = FIELDS[name]
        out[at:at + size] = value.to_bytes(size, 'little', signed=signed)
    return bytes(out)


def memory(oracle, w):
    """The data segment and the far regions that hold the world, as `38EF` finds them."""
    ds = bytearray(oracle.LISTING.data_bytes(0, 0x10000))
    for _, (at, seg) in oracle.REGIONS.items():
        ds[at:at + 4] = struct.pack('<HH', 0, seg)
    reg = {name: bytearray(oracle.SIZE) for name in oracle.REGIONS}
    # the message row, as `runs/T629/states.py` sets it: the video pointer, its cell (row 25), 80 columns, 25 rows
    ds[0xDE1E:0xDE22] = struct.pack('<HH', 0, oracle.REGIONS['screen'][1])
    ds[0xDE82:0xDE84] = struct.pack('<H', 24 * 80 + 1)
    ds[0xE0DC:0xE0DE] = struct.pack('<H', 80)
    ds[0xF872:0xF874] = struct.pack('<H', 25)
    reg['game'][4] = w['manager']
    for who, club in w['clubs_of'].items():
        ds[0xDCB9 + who] = club
    for who, (initial, label) in MANAGERS.items():
        # the word `game + 2 who + 3` names the manager's row: the initial's byte and the 11-byte name
        reg['game'][2 * who + 3:2 * who + 5] = struct.pack('<H', who)
        reg['initials'][who] = ord(initial)
        reg['managers'][11 * who:11 * who + 1 + len(label)] = bytes([len(label)]) + label.encode('cp437')
    for who, fields in w['fields'].items():
        reg['money'][RECORD * (who - 1):RECORD * who] = record_bytes(fields)
    names = {w['clubs_of'][w['manager']]: w['name'], w['clubs_of'][3 - w['manager']]: w['other_name']}
    for club, label in names.items():
        if not club:
            continue
        text = label.encode('cp437')
        reg['clubnames'][16 * (club - 1):16 * (club - 1) + 1 + len(text)] = bytes([len(text)]) + text
        at = 62 * (club - 1)
        reg['clubs'][at:at + 2] = struct.pack('<H', club)
        reg['clubs'][at + 0x30:at + 0x32] = struct.pack('<H', w['staff_index'])
        reg['clubs'][at + 0x33] = w['standing']
        reg['clubs'][at + 0x36] = w['youth']
        reg['clubs'][at + 0x37] = w['level']
        reg['p8'][8 * club + 5] = w['default_youth']
        ds[0xD9E5 + club] = w['capacity']
    reg['staff'][4 * w['staff_index'] + 2] = w['staff_byte']
    return bytes(ds), {name: bytes(data) for name, data in reg.items()}


ESC, RETURN, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, INSERT, PRINT = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 0xCD
# every key code the program gives a name (F233), Tab, the space, a letter and the function keys but F5
EVERY_KEY = {'Esc': 1, 'Return': 2, 'Shift-Tab': 3, 'Tab': 4, 'Up': 5, 'Down': 6, 'Left': 7, 'Right': 8, 'Home': 9, 'End': 10, 'PgUp': 11, 'PgDn': 12, 'Insert': 13, 'Del': 14,
             'Backspace': 15, 'Space': 0x20, 'a letter': ord('x'), 'F1': 0xC9, 'F2': 0xCA, 'F3': 0xCB, 'F4': 0xCC, 'F6': 0xCE, 'F7': 0xCF, 'F8': 0xD0, 'F9': 0xD1, 'F10': 0xD2}
WORKING = dict(ORDINARY, work=5, seats=20)          # work in progress: 5 weeks left, 20 thousand seats
ENDING = dict(ORDINARY, work=1, seats=20)           # the last week of it


def _states():
    out = {}

    def add(label, keys=(RETURN,), **spec):
        assert label not in out, label
        out[label] = (spec, list(keys))

    add('the ordinary statement')
    add('every number 0', fields=every(0))
    add('every number -1', fields=every(-1))
    add('one number of each width', fields=widths())
    add('one negative number of each width', fields=widths(-1))
    add('every number at the top of 32 bits', fields=every(2 ** 31 - 1))
    add('every number at the bottom of 32 bits', fields=every(-2 ** 31))
    add('numbers around a comma', fields=dict(every(999), prize=1000, tv=-999, radio=-1000, sold=999999, sponsor=1000000, handout=-999999, total_in=-1000000))
    add('the second manager', manager=2, club=5, second=3, fields=dict(ORDINARY, funds=-5000, interest=7), other=every(1))
    add('the first manager of two', club=3, second=5, other=every(1))
    add('a manager without a club', club=0)
    add('the second manager without a club', manager=2, club=0, second=3)
    add('a short club name', name='A')
    add('a club name of 15 letters', name='FIFTEEN LETTERS')
    for level in (0, 4):
        add(f'a club of league {level}', level=level)
    add('a negative overdraft', standing=255, youth=255, staff_byte=0)
    add('the largest overdraft', standing=0, youth=1, staff_byte=255)
    for key_name, key in EVERY_KEY.items():
        add(f'key {key_name}', [key])
    for key_name, key in (('Return', RETURN), ('Esc', ESC), ('a letter', ord('x'))):
        add(f'work in progress, key {key_name}', [key], fields=WORKING)
        add(f'the last week of work, key {key_name}', [key, ESC], fields=ENDING)
    add('work in progress, Insert', [INSERT, ord('x')], fields=WORKING)
    add('work in progress, Insert, F5 closes the message', [INSERT, PRINT], fields=WORKING)
    add('two weeks of work left, Insert', [INSERT, ESC], fields=dict(WORKING, work=2))
    add('the last week of work, only Esc leaves the notice', [INSERT, RETURN, INSERT, ord('x'), ESC], fields=ENDING)
    add('the last week of work, the second manager', [RETURN, ESC], manager=2, club=5, second=3, fields=ENDING)
    add('the last week of work, capacity past a byte', [RETURN, ESC], fields=dict(ENDING, seats=250), capacity=40)
    add('the last week of work, F5 then n in the notice', [RETURN, PRINT, ord('n'), ESC], fields=ENDING)
    add('the last week of work, F5 then y in the notice', [RETURN, PRINT, ord('y'), ESC], fields=ENDING)
    add('Insert, the stadium is full', [INSERT, ord('x')], capacity=150)
    add('Insert, the stadium is past full', [INSERT, ord('x')], capacity=200)
    add('Insert, no money', [INSERT, ord('x')], fields=dict(ORDINARY, funds=-400000))
    add('Insert, money for nothing more, to the pound', [INSERT, ord('x')], fields=dict(ORDINARY, funds=500000 - 820000), standing=100, staff_byte=50)
    add('Insert, one pound above that', [INSERT, ESC], fields=dict(ORDINARY, funds=500001 - 820000))
    add('Insert, then Esc', [INSERT, ESC])
    add('Insert, then Return buys', [INSERT, RETURN, ord('x')])
    add('Insert, Up three times, then buy', [INSERT, UP, UP, UP, RETURN, ord('x')], fields=dict(ORDINARY, funds=5_000_000))
    add('Insert, the arrows and Home and End', [INSERT, UP, DOWN, DOWN, LEFT, RIGHT, RIGHT, END, HOME, PGDN, PGUP, ord('x'), ESC], fields=dict(ORDINARY, funds=2_000_000))
    add('Insert, End, then buy the whole stadium', [INSERT, END, RETURN, ord('x')], fields=dict(ORDINARY, funds=2_000_000_000), capacity=0)
    add('Insert, pending postings count in the cash', [INSERT, END, RETURN, ord('x')], fields=dict(ORDINARY, funds=0, sold_new=3_000_000, bought_new=500_000, contracts_new=100_000))
    add('Insert, the second manager buys', [INSERT, RETURN, ord('x')], manager=2, club=5, second=3)
    add('Insert, F5 then n in the purchase', [INSERT, UP, PRINT, ord('n'), ESC])
    add('Insert, F5 then y in the purchase', [INSERT, PRINT, ord('y'), ESC])
    add('F5 then n', [PRINT, ord('n')])
    add('F5 then N', [PRINT, ord('N')])
    add('F5 then Esc', [PRINT, ESC])
    add('F5 then y, then a key', [PRINT, ord('y'), RETURN])
    add('F5 then Y, then a key', [PRINT, ord('Y'), RETURN])
    add('F5, other keys leave the question standing', [PRINT, RETURN, INSERT, ord('x'), ord('n')])
    add('F5 then y then Insert', [PRINT, ord('y'), INSERT, ESC])
    add('F5 then n with work in progress', [PRINT, ord('n')], fields=WORKING)
    add('Insert, F5 then n in the purchase, then buy', [INSERT, PRINT, ord('n'), RETURN, ord('x')])
    return out


STATES = _states()
