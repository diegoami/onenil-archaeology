"""T643 (F638): the rules of the match view's board — the score, the clock, the commentary and the line on row 25 —
as a model of what the listed routines write. A screen is 4000 bytes (80 x 25 cells of character, attribute); rows and
columns count from 1. `ds` is the data segment's initial image (the program's own tables)."""

COMPETITION_AT, LABEL_ATTRIBUTE = (1, 42), 5
SCORE_ATTRIBUTE, SCORE_END = 0x70, 19
ATTENDANCE_AT, ATTENDANCE_ATTRIBUTE = (3, 27), 6
NAME_COLUMN, NAME_ROWS = 2, 0x0CDE
CLOCK_COLUMN = {'tens': 29, 'units': 35}                     # 0-based cell of row 1
SEGMENTS, OFFSETS = 0x08DC, 0x095A
BLANK_SEGMENT, BAR, UPPER, LOWER, DIGIT_ATTRIBUTE = 0, 0xDF, 0xDC, 0xDB, 3
TEMPLATES, TEMPLATE_SIZE = 0x0382, 21
NAME_CUT, LINE_WIDTH, LINE_COLUMN, BOTTOM_ROW = 10, 32, 42, 4
RING = 1700
FULL_TIME, HALF_TIME = 63, 64
SPEED_AT, SPEED_ATTRIBUTE, HANG_AT = (25, 23), 0x0E, (25, 30)


def put(screen, row, column, code, attribute):
    at = 160 * (row - 1) + 2 * (column - 1)
    screen[at:at + 2] = bytes([code, attribute])


def text(screen, row, column, string, attribute):
    for i, ch in enumerate(string.encode('cp437')):
        put(screen, row, column + i, ch, attribute)


def ending(screen, row, column, string, attribute):
    """A string that ends at `column` (`232A:030C`)."""
    text(screen, row, column - len(string) + 1, string, attribute)


def block(screen, cells):
    """A stored screen as its decoder writes it: `cells` are (cell, character, attribute)."""
    for cell, code, attribute in cells:
        screen[2 * cell:2 * cell + 2] = bytes([code, attribute])


def shirts(first, second):
    """The attributes of the two sides (`88DA`): `first`/`second` are the three bytes (outfield, spare, goalkeeper) of
    the club of side 0 and of side 1. Returns ([outfield of 0, of 1], [goalkeeper of 0, of 1])."""
    outfield, keeper = [first[0], second[0]], [first[2], second[2]]
    if outfield[1] == outfield[0]:
        outfield[0] = first[1]
    elif outfield[1] == keeper[0]:
        keeper[0] = first[1]
    if outfield[0] == keeper[1]:
        keeper[1] = second[1]
    return outfield, keeper


def score(screen, goals):
    """`1998:02DF`: `goals` = (side 0's, side 1's). Side 1 (the club of the fixture entry) stands above."""
    ending(screen, 2, SCORE_END, str(goals[1]), SCORE_ATTRIBUTE)
    ending(screen, 4, SCORE_END, str(goals[0]), SCORE_ATTRIBUTE)


def capitals(string):
    """`24BC:005A`: the small letters a to z made capitals."""
    return ''.join(chr(ord(c) - 32) if 'a' <= c <= 'z' else c for c in string)


def board(screen, ds, blocks, names, outfield, label, goals, attendance):
    """The view as `DA41` builds it: the three stored screens in order, then the printed parts."""
    for cells in blocks:
        block(screen, cells)
    for side in range(2):
        text(screen, ds[NAME_ROWS + side], NAME_COLUMN, capitals(names[side]), outfield[side])
    text(screen, *COMPETITION_AT, capitals(label), LABEL_ATTRIBUTE)
    score(screen, goals)
    ending(screen, *ATTENDANCE_AT, str(attendance), ATTENDANCE_ATTRIBUTE)


def digit(screen, ds, char, column):
    """One seven-segment digit of the clock, its left edge at cell `column` of row 1."""
    for segment in range(1, 8):
        if ds[SEGMENTS + 10 * segment + ord(char)] == BLANK_SEGMENT:
            continue
        offset = ds[OFFSETS + 2 * segment] + 256 * ds[OFFSETS + 2 * segment + 1]
        cell = column + offset
        if segment < 4:                                       # a bar: four cells
            block(screen, [(cell + i, BAR, DIGIT_ATTRIBUTE) for i in range(4)])
        else:                                                 # an upright: two cells, one under the other
            block(screen, [(cell - 1, UPPER, DIGIT_ATTRIBUTE), (cell + 79, LOWER, DIGIT_ATTRIBUTE)])


def clock(screen, ds, stored, value):
    """`00D6`: the clock's stored screen again, then the digits of the 16-bit `value`."""
    block(screen, stored)
    shown = str(value)
    if len(shown) == 2:
        digit(screen, ds, shown[0], CLOCK_COLUMN['tens'])
    digit(screen, ds, shown[-1], CLOCK_COLUMN['units'])


def clock_step(state):
    """`7B7B`, once each pass of the match loop, on `state` = {'runs', 'wait', 'left', 'added', 'half', 'elapsed',
    'reload'}. Returns (the value drawn or None, the commentary code or None)."""
    if not state['runs']:
        return None, None
    if state['wait']:
        state['wait'] -= 1
        return None, None
    over = (state['left'] + state['added']) % 0x10000 == 0
    if not over:
        if state['left']:
            state['left'] -= 1
        else:
            state['added'] = (state['added'] - 1) % 0x10000
        if state['elapsed'] < 0x80:
            state['elapsed'] += 1
    state['wait'] = state['reload']
    half = state['half'] - 0x100 if state['half'] >= 0x80 else state['half']      # a signed byte
    code = FULL_TIME if over else HALF_TIME if state['left'] == half else None
    return state['left'], code


def template(ds, code):
    at = TEMPLATES + TEMPLATE_SIZE * code
    return bytes(ds[at + 1:at + 1 + ds[at]])


def sentence(ds, code, first, second):
    """The line `09BD` prints: the template with the names (cut to ten letters), padded or cut to 32."""
    line, one, two = template(ds, code), first[:NAME_CUT].encode('cp437'), second[:NAME_CUT].encode('cp437')
    if line[:1] == b'\x01':
        line = one + b' ' + line[1:]
    if line[-1:] == b'\x01':
        line = line[:-1] + b' ' + one
    if line[-1:] == b'\x02':
        line = line[:-1] + b' ' + two
    return line[:LINE_WIDTH].ljust(LINE_WIDTH).decode('cp437')


def follows(index):
    return index % RING + 1


def record(ring, index, entry):
    """`0E45`: `ring` maps 1 ... 1700 to (code, first player, second player, side). The same entry as the newest one is
    not taken again. Returns (the new index, whether it was taken)."""
    if index and ring.get(index) == entry:
        return index, False
    index = follows(index)
    ring[index] = entry
    ring[follows(index)] = None                               # the end mark
    return index, True


def say(screen, ds, ring, index, entry, name, outfield):
    """`0F94`: take the entry and, if it was taken, draw the newest three, the newest on row 4."""
    index, taken = record(ring, index, entry)
    if taken:
        for back in range(3):
            at = index - back
            if at > 0 and ring.get(at) is not None:
                code, first, second, side = ring[at]
                text(screen, BOTTOM_ROW - back, LINE_COLUMN, sentence(ds, code, name(first), name(second)),
                     outfield[side])
    return index


def speed(screen, number):
    """The number on row 25 (`78B7`), from the game record's byte +2."""
    text(screen, *SPEED_AT, 'turbo' if not number else f'{30 - number}    ', SPEED_ATTRIBUTE)


def hang_on(screen, state):
    """`DB68`: `state` = {'D074', 'left', 'D0B9', 'runs', 'D1CC'}. The word on row 25 when the result is asked for with
    the clock stopped. Returns True when the statistics are shown instead (the match loop is then skipped)."""
    if state['D074'] or not state['left'] or state['D0B9']:
        return False
    if state['runs']:
        state['D074'], state['D1CC'] = 1, 0
        return True
    if not state['D1CC']:
        text(screen, *HANG_AT, 'HANG ON ', SPEED_ATTRIBUTE)
    state['D1CC'] = 1
    return False
