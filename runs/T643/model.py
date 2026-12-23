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
            state['added'] -= 1                              # above 0 here
        if state['elapsed'] < 0x80:
            state['elapsed'] += 1
    state['wait'] = state['reload']
    mark = state['half'] if state['half'] < 0x80 else None                        # a signed byte: below 0, never met
    code = FULL_TIME if over else HALF_TIME if state['left'] == mark else None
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
            if ring.get(at) is not None:                      # the ring's places are 1 ... 1700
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


# ---------------------------------------------------------------- the pitch
# A position is (row offset, column offset) from the centre spot, two signed bytes of a record.
CENTRE_ROW, CENTRE_COLUMN = 15, 40
OFF = (11, 0)                          # `DS:0D2E`: not on the pitch, nothing is drawn
WAITING = (-9, 0)                      # `DS:0D32`: where an official or a marker is put away
KEEPERS = (1, 12)
DIRECTIONS, FIGURE_BASE, SIDE_LETTERS, ARROWS = 0xA338, 0x096A, 0x096C, 0x096E
POSITION_LETTERS = 0x8716
FIGURE_STEP, FIGURE_UP = 6, 2
KEEPER_CHAR, DIGITS_FROM, BALL_ATTRIBUTE, BALL_CHARS, OFFICIAL_ATTRIBUTE = 1, 0x2F, 0x0F, 0x0D70, 5
YELLOW_CARD, RED_CARD, FLAG_RIGHT, FLAG_LEFT = (0xFE, 0x0E), (0xFE, 0x0C), (0xAF, 0x0E), (0xAE, 0x0E)
MARKS = (YELLOW_CARD, RED_CARD, FLAG_RIGHT, FLAG_LEFT)
LINES, BOX_COLUMN, BOX_ROW = 8, 25, 5


def cell(position):
    """The screen row and column of a position."""
    return CENTRE_ROW + position[0], CENTRE_COLUMN + position[1]


def index(position):
    row, column = cell(position)
    return 160 * (row - 1) + 2 * (column - 1)


def restore(screen, background, position):
    """The background's cell back; `OFF` is beyond the 4000 bytes, so nothing changes there."""
    at = index(position)
    screen[at:at + 2] = background[at:at + 2]


def direction(ds, slot, first_half):
    """`1ECC`: the way the player's side attacks, +1 to the right. `first_half`: the clock is above the half's mark."""
    return 1 if ds[DIRECTIONS + ((slot < 12) != first_half)] == 1 else -1


def figure(ds, way, position, previous, toggle):
    """`0143`: the character of a running figure, and the toggle after it. `way` is the direction (+1 or -1)."""
    left = way == -1
    if previous[1] != position[1]:
        forward = max(position[1] * way, previous[1] * way) == position[1] * way
        base = ds[FIGURE_BASE + (forward == left)]
    elif previous[0] != position[0]:
        base = ds[FIGURE_BASE + 1] + FIGURE_UP
    else:
        base = ds[FIGURE_BASE + left]
    char = base + FIGURE_STEP + toggle
    if position != previous:
        toggle = 0 if toggle else 1
    return char, toggle


def glyph(ds, style, player, first_half, outfield, keeper):
    """`02D7`/`0207`: (character, attribute) of a player: `player` = {'slot', 'position', 'previous', 'toggle', 'role'}.
    Changes the toggle in the running-figure style."""
    slot = player['slot']
    side = int(slot < 12)
    if slot in KEEPERS:
        return KEEPER_CHAR, keeper[side]
    if style == 0:
        way = direction(ds, slot, first_half)
        char, player['toggle'] = figure(ds, way, player['position'], player['previous'], player['toggle'])
    elif style == 1:
        char = ds[POSITION_LETTERS + player['role']]
    elif style == 2:
        char = ds[ARROWS + (side != first_half)]
    elif style == 3:
        char = ds[SIDE_LETTERS + side]
    else:
        char = DIGITS_FROM + (slot - 1) % 11
    return char, outfield[side]


def ball_speed(vx, vy, time):
    """`1998:0B3F`: (|vx| + |vy|) times the word +0Bh, the low 16 bits of the product (`26C9:0A2A` multiplies;
    F261 item 4)."""
    return (abs(vx) + abs(vy)) * time & 0xFFFF


def ball_draw(screen, background, ball, ds):
    """`0A16`: `ball` = {'position', 'previous', 'airborne', 'speed'}. The ball is drawn only on a free cell."""
    if ball['previous'] != OFF and ball['previous'] != ball['position']:
        if screen[index(ball['previous'])] in (ds[BALL_CHARS], ds[BALL_CHARS + 1]):
            restore(screen, background, ball['previous'])
    ball['previous'] = ball['position']
    high = bool(ball['airborne'] and ball['speed'] > 2)
    if ball['position'] != OFF:
        at = index(ball['position'])
        if screen[at:at + 2] == background[at:at + 2]:
            screen[at:at + 2] = bytes([ds[BALL_CHARS + high], BALL_ATTRIBUTE])


def in_own_box(position, way):
    """`20F5`/`20C5`: in the penalty area of the end the side defends."""
    return way * position[1] <= -BOX_COLUMN and abs(position[0]) <= BOX_ROW


def carried(position, way, heading):
    """Where the ball goes beside its carrier: `heading` 1 up, 2 down, 3 left, 4 right, 5 standing."""
    row, column = position
    column += {3: -1, 4: 1}.get(heading, way)
    if column == 38:
        column = 36
    if column == -38:
        column = -36
    return row, column


def player_draw(screen, background, ds, style, player, game, outfield, keeper):
    """`6E28`: erase the player's old cell, draw him on the new one; with the ball at his feet, draw it too.
    `game` = {'first_half', 'carrier', 'loose', 'ball'}."""
    code, attribute = glyph(ds, style, player, game['first_half'], outfield, keeper)
    if player['previous'] != player['position']:
        restore(screen, background, player['previous'])
    player['previous'] = player['position']
    if player['position'] != OFF:
        if code == KEEPER_CHAR and game['carrier'] == player['slot']:
            code += 1
        at = index(player['position'])
        screen[at:at + 2] = bytes([code, attribute])
    if game['carrier'] == player['slot'] and not game['loose']:
        ball, way = game['ball'], direction(ds, player['slot'], game['first_half'])
        ball['position'] = player['position']
        if not (player['slot'] in KEEPERS and in_own_box(player['position'], way)):
            ball['position'] = carried(player['position'], way, player['heading'])
        ball_draw(screen, background, ball, ds)


def official_draw(screen, background, mark):
    """`087B`: `mark` = {'position', 'previous', 'glyph'} (an official, or a card or flag). The old cell is restored only
    while it still shows an official or a mark."""
    if mark['previous'] != mark['position']:
        at = index(mark['previous'])
        if screen[at + 1] == OFFICIAL_ATTRIBUTE or (screen[at], screen[at + 1]) in MARKS:
            restore(screen, background, mark['previous'])
    mark['previous'] = mark['position']
    at = index(mark['position'])
    screen[at:at + 2] = bytes(mark['glyph'])


def put_away(screen, background, mark):
    """`093F`: the official or mark leaves the pitch."""
    mark['position'] = WAITING
    official_draw(screen, background, mark)
    restore(screen, background, WAITING)


def mark_beside(screen, background, ds, mark, position, shape):
    """`09A3`: a card or a linesman's flag beside `position`: a column to the right, the left flag to the left."""
    mark['glyph'] = shape
    mark['position'] = (position[0], position[1] + (-1 if shape == FLAG_LEFT else 1))
    official_draw(screen, background, mark)


def official_glyphs(ds, officials, keeper, first_half):
    """`033E`: the two linesmen and the referee as running figures, attribute 5; `keeper` is the goalkeeper record of
    the side on the ball, whose direction and toggle they use."""
    way = direction(ds, keeper['slot'], first_half)
    for official in officials:
        char, keeper['toggle'] = figure(ds, way, official['position'], official['previous'], keeper['toggle'])
        official['glyph'] = (char, OFFICIAL_ATTRIBUTE)


def offside_column(way, columns):
    """`760C`: the column of a side's linesman: level with the side's outfield player furthest back (`way` is the side's
    direction), never past the halfway line."""
    return way * min([0] + [way * column for column in columns])


def linesman_row(way):
    """`759A`: the linesmen stand on the touch lines."""
    return LINES * way
