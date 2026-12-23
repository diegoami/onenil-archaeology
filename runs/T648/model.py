"""T648 (F643): the cash-flow screen as rules: its cells, the way it writes a number, and what each key does, through the stadium work the key is handed to (`1B55:2DB9`, `2B43`). `check.py` compares them with what the
machine code does; `tools/model_probe.py` mutates every comparison and number here.

A grid is `{(row, column): cell}`, rows and columns from 1; a cell is `('stored', address)`, left by the stored screen at that address of the data segment, or `(character, attribute)`, printed. A world is
`states.world`'s."""

ESC, RETURN, INSERT, PRINT = 1, 2, 13, 0xCD
UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN = 5, 6, 7, 8, 9, 10, 11, 12
NO, YES = (ESC, ord('n'), ord('N')), (ord('y'), ord('Y'))
ROWS_OF_SCREEN, COLUMNS = 25, 80
STATEMENT, NOTICE, PURCHASE = 0x7CC4, 0x32DA, 0x331E        # the stored screens: the statement, the work finished, the purchase
OWN, BARE, COMMA, CALM, FLASH, NOTICE_ATTRIBUTE = 15, 9, 7, 3, 0x87, 15
NAME_ROW, NAME_COLUMN, DASHES = 2, 21, 15
LEFT_END, RIGHT_END, PENNY = 38, 79, 23
FIRST_COLUMN, SECOND_COLUMN, BOTTOM = 0x70, 0x40, 0x50      # the attribute of the digits: the two columns, the bottom row
# the printed rows: (field, row, ending column, attribute)
NUMBERS = tuple((name, row, LEFT_END, FIRST_COLUMN) for name, row in
                (('gate', 6), ('prize', 8), ('tv', 10), ('radio', 12), ('sold', 14), ('sponsor', 16), ('handout', 18), ('total_in', 20))) + \
    tuple((name, row, RIGHT_END, SECOND_COLUMN) for name, row in
          (('salaries', 4), ('bonuses', 6), ('staff', 8), ('ground', 10), ('bought', 12), ('contracts', 14), ('interest', 16), ('sundries', 18), ('total_out', 20)))
MESSAGE_ROW = 25
# the fields of a finance record the screens read or write; one that a made-up record does not name is 0
FIELDS = tuple(name for name, *_ in NUMBERS) + ('funds', 'work', 'seats', 'sold_new', 'bought_new', 'contracts_new')
FILL, SIDE = b'\xfe', b' '
PRINTED_BYTES = 2 + 24 * (80 + 2) + 1
NOTICE_MARK, NOTICE_NAME = 1, 3                              # the columns of the manager's initial and name on the notice
FULL, SEAT_UNIT, UNIT_COST, WEEKS = 150, 1000, 500000, 29
COUNT_AT, COST_AT, PURCHASE_ATTRIBUTE = 16, 42, 0x0B


def signed32(value):
    return (value + 0x80000000) % 0x100000000 - 0x80000000


def put(grid, row, column, text, attribute):
    for k, byte in enumerate(text):
        grid[row, column + k] = (byte, attribute)


def number(grid, value, row, end, attribute):
    """`1B55:101E`: from the right, a digit (or the minus) every second column, a comma between two digits in the column
    after the digit that follows it, in attribute 7."""
    column = end
    for character in reversed(f'{value:,}'):
        if character == ',':
            grid[row, column + 1] = (ord(character), COMMA)
        else:
            grid[row, column] = (ord(character), attribute)
            column -= 2


def overdraft(world):
    """`1B55:364E`: twice ten thousand times half (towards zero) of the club's standing figure."""
    youth = world['youth'] or world['default_youth']
    total = 0xB1 - world['standing'] + 0x10 - youth + world['staff_byte']
    return int(total / 2) * 20000


def stored(at, first=1, last=ROWS_OF_SCREEN):
    return {(r, c): ('stored', at) for r in range(first, last + 1) for c in range(1, COLUMNS + 1)}


def statement(world, fields):
    m = world['manager']
    out = stored(STATEMENT)
    put(out, NAME_ROW, NAME_COLUMN, b'-' * DASHES, BARE)
    put(out, NAME_ROW, NAME_COLUMN, world['name'].encode('cp437'), OWN)     # the club is a manager's own: never the league's colour
    for name, row, end, attribute in NUMBERS:
        number(out, fields[name], row, end, attribute)
    number(out, overdraft(world), PENNY, RIGHT_END, BOTTOM)
    number(out, fields['funds'], PENNY, LEFT_END, BOTTOM)
    return out


def banner(shown, line, fill):
    """`line` centred on row 25 over `fill`, attribute 3."""
    before = (COLUMNS - len(line)) // 2
    out = dict(shown)
    put(out, MESSAGE_ROW, 1, fill * before + line + fill * (COLUMNS - len(line) - before), CALM)
    return out


def question(shown, text):
    """The print question; `text` is the program's own string."""
    out = banner(shown, SIDE + text + SIDE, FILL)
    mark = bytes(out[MESSAGE_ROW, c][0] for c in range(1, COLUMNS + 1)).index(b'? (') + 1
    for column in (mark + 3, mark + 5):
        out[MESSAGE_ROW, column] = (out[MESSAGE_ROW, column][0], FLASH)
    return out


def message_row(grid):
    return {cell: value for cell, value in grid.items() if cell[0] == MESSAGE_ROW}


class Over(Exception):
    """the script of keys is used up"""


class Screen:
    """The screen as the program holds it: what is shown, the row `24BC:0568` saved, the keys to come."""

    def __init__(self, keys, texts):
        self.shown, self.saved, self.keys, self.texts = {}, {}, list(keys), texts
        self.shots, self.printed = [], 0

    def key(self):
        self.shots.append(dict(self.shown))
        if not self.keys:
            raise Over
        return self.keys.pop(0)

    def read(self):
        """`232A:099B`: the next key; F5 asks to print the screen first."""
        while True:
            key = self.key()
            if key != PRINT:
                return key
            self.saved = message_row(self.shown)
            before = dict(self.shown)
            self.shown = question(self.shown, self.texts['question'])
            answer = self.key()
            while answer not in NO + YES:
                answer = self.key()
            self.shown = before
            if answer not in YES:
                return 0
            self.printed += PRINTED_BYTES

    def message(self, name, extra=b''):
        """`24BC:0702`: a message on row 25 until any key."""
        self.saved = message_row(self.shown)
        before = dict(self.shown)
        self.shown = banner(self.shown, self.texts[name] + extra + self.texts['any key'], SIDE)
        self.key()
        self.shown = before


def cash(fields):
    """`1B55:3673`: the funds with the week's purchases and contracts taken off and its sales added."""
    return signed32(fields['funds'] - fields['bought_new'] - fields['contracts_new'] + fields['sold_new'])


def turned(count, key, most):
    """the count after a key: Up is one more and Down one fewer, round the ends; so are Right and Left"""
    if key in (UP, RIGHT):
        return count + 1 if count < most else 1
    if key in (DOWN, LEFT):
        return count - 1 or most
    if key in (HOME, PGUP):
        return 1
    if key in (END, PGDN):
        return most
    return count


def purchase(screen, world, fields, capacity):
    """`1B55:2B43`: how many thousand seats; Return buys, Esc leaves."""
    most = FULL - capacity
    while signed32(cash(fields) - most * UNIT_COST) < -overdraft(world):
        most -= 1
    count = 1
    while True:
        row = stored(PURCHASE, MESSAGE_ROW, MESSAGE_ROW)
        put(row, MESSAGE_ROW, COUNT_AT, f'{count * SEAT_UNIT:,}'.encode(), PURCHASE_ATTRIBUTE)
        put(row, MESSAGE_ROW, COST_AT, f'{count * UNIT_COST:,}'.encode(), PURCHASE_ATTRIBUTE)
        screen.shown = {**screen.shown, **row}
        key = screen.read()
        count = turned(count, key, most)
        if key == ESC:
            return
        if key == RETURN:
            screen.message('bought')
            cost = count * UNIT_COST
            fields['seats'] = count
            fields['funds'] = signed32(fields['funds'] - cost)
            fields['ground'] = signed32(fields['ground'] + cost)
            fields['total_out'] = signed32(fields['total_out'] + cost)
            fields['work'] = WEEKS
            return


def stadium(screen, world, fields, key):
    """`1B55:2DB9`, after the statement's key: the work's week goes by, or (Insert) more seats are offered.
    Returns the capacity left."""
    m = world['manager']
    capacity = world['capacity']
    screen.saved = message_row(screen.shown)
    if fields['work']:
        fields['work'] -= 1
        if not fields['work']:
            row = stored(NOTICE, MESSAGE_ROW, MESSAGE_ROW)
            initial, name = screen.texts['managers'][m]
            put(row, MESSAGE_ROW, NOTICE_MARK, initial, NOTICE_ATTRIBUTE)
            put(row, MESSAGE_ROW, NOTICE_NAME, name, NOTICE_ATTRIBUTE)
            screen.shown = {**screen.shown, **row}
            while screen.read() != ESC:
                pass
            capacity = (capacity + fields['seats']) % 256
            fields['seats'] = 0
        elif key == INSERT:
            screen.message('ready', str(fields['work']).encode() + screen.texts['weeks'])
    elif key == INSERT:
        if capacity >= FULL:
            screen.message('full')
        elif signed32(cash(fields) - UNIT_COST) <= -overdraft(world):
            screen.message('no money')
        else:
            purchase(screen, world, fields, capacity)
    screen.shown = {**screen.shown, **screen.saved}
    return capacity


def session(world, keys, texts):
    """What is seen at each key read and what is left: `(screens, final screen, finance fields, capacity, bytes printed,
    returned)`. `texts` are the program's own strings and the managers' initials and names."""
    m = world['manager']
    fields = {**dict.fromkeys(FIELDS, 0), **world['fields'][m]}
    screen = Screen(keys, texts)
    capacity = world['capacity']
    try:
        if world['clubs_of'][m]:
            screen.shown = statement(world, fields)
            key = screen.read()
            capacity = stadium(screen, world, fields, key)
        returned = True
    except Over:
        returned = False
    return screen.shots, screen.shown, fields, capacity, screen.printed, returned
