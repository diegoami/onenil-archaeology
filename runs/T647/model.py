"""T647 (F642): the league table as rules: its cells and what each key does. `check.py` compares them with what the
machine code does (`comparison_problems`); `tools/model_probe.py` mutates every comparison and number here.

A grid is `{(row, column): cell}`, rows and columns from 1; a cell is `('stored', address)`, left by the stored screen at
that address of the data segment, or `(character, attribute)`, printed. `world` is `states.league`'s."""

ESC, INS, PRINT = 1, 13, 0xCD
AS_NEXT, AS_BEFORE = (2, 12), (11, 14, 15)      # Return and PgDn; PgUp, Delete and Backspace
BEFORE, NEXT, FIRST, LAST = (5, 7), (6, 8), 9, 10
NO = (ESC, ord('n'), ord('N'))
YES = (ord('y'), ord('Y'))
PAGES, ROWS, COLUMNS = 5, 16, 80
TABLE, BROWSE, ANY_KEY = 0x7766, 0x6C6C, 0x4EDA  # the stored screens: the table, its two bottom rows
COLOURS = (14, 3, 2, 12, 6)                      # `DS:A23C`: the league's colour, by its index
OWN, BARE = 15, 9                                # a manager's club; the dashed field, and a row without a club
DASHES = 15
TITLE_ROW, FIRST_ROW, NAME_COLUMN, PROMPT_ROW = 2, 4, 7, 25
# the ten numbers in the order printed: the record's offset and the column the number ends on; from `WORDS` a word
NUMBERS = ((0, 26), (2, 31), (4, 36), (6, 41), (3, 46), (5, 51), (7, 56), (8, 62), (10, 68), (1, 74))
WORDS = 8
FILL, SIDE, CALM, FLASH = 0xFE, ' ', 3, 0x87
PRINTED_BYTES = 2 + 24 * (80 + 2) + 1            # a start code, the rows 1 to 24 with their ends, an end code


def mapped(key):
    """The key as `06E8:0000` hands it back."""
    if key in AS_NEXT:
        return NEXT[0]
    if key in AS_BEFORE:
        return BEFORE[0]
    return key


def opening(world):
    """The page the table opens on: the league of the club of the manager looking, the first without one."""
    club = world['clubs_of'][world['manager']]
    return world['levels'][club] + 1 if club else 1


def step(page, key, browse):
    """After a key: `(the screen is drawn again, the page)`."""
    key = mapped(key)
    if key != INS and not browse:
        return False, page
    if key in BEFORE:
        page = page - 1 or PAGES
    elif key in NEXT:
        page = page % PAGES + 1
    elif key == FIRST:
        page = 1
    elif key == LAST:
        page = PAGES
    return key != ESC, page


def put(grid, row, column, text, attribute):
    for k, byte in enumerate(text):
        grid[row, column + k] = (byte, attribute)


def humans(world):
    return set(world['clubs_of'].values())


def grid(world, page, browse):
    out = {(r, c): ('stored', TABLE) for r in range(1, PROMPT_ROW) for c in range(1, COLUMNS + 1)}
    out.update({(PROMPT_ROW, c): ('stored', BROWSE if browse else ANY_KEY) for c in range(1, COLUMNS + 1)})
    start = (page - 1) * ROWS
    level = world['levels'][world['order'][start]]
    put(out, TITLE_ROW, NAME_COLUMN, world['leagues'][level].encode('cp437'), COLOURS[level])
    for k in range(ROWS):
        club, row = world['order'][start + k], FIRST_ROW + k
        put(out, row, NAME_COLUMN, b'-' * DASHES, BARE)
        attribute = BARE
        if club:
            attribute = OWN if club in humans(world) else COLOURS[world['levels'][club]]
            put(out, row, NAME_COLUMN, world['names'][club].encode('cp437'), attribute)
        record = world['records'][club]
        for offset, end in NUMBERS:
            size = 2 if offset >= WORDS else 1
            text = str(int.from_bytes(record[offset:offset + size], 'little')).encode()
            put(out, row, end - len(text) + 1, text, attribute)
    return out


def question(shown, text):
    """The print question over the bottom row; `text` is the program's own string."""
    line = text if text.startswith(SIDE.encode()) else SIDE.encode() + text
    line += SIDE.encode()
    before = (COLUMNS - len(line)) // 2
    whole = bytes([FILL]) * before + line + bytes([FILL]) * (COLUMNS - len(line) - before)
    out = dict(shown)
    put(out, PROMPT_ROW, 1, whole, CALM)
    mark = whole.index(b'? (') + 1               # the column of the question mark
    for column in (mark + 3, mark + 5):          # the letters of the answers
        out[PROMPT_ROW, column] = (out[PROMPT_ROW, column][0], FLASH)
    return out


def session(world, browse, keys, text):
    """What is seen at each key read and how it ends: `(shots, handed, printed, returned)`; a shot is `(page, grid)`."""
    page, keys = opening(world), list(keys)
    shots, handed, printed = [], [], 0
    while True:
        shown = grid(world, page, browse)
        while True:
            shots.append((page, shown))
            if not keys:
                return shots, handed, printed, False
            key = keys.pop(0)
            if key != PRINT:
                break
            answer = None
            while answer not in NO + YES:
                shots.append((page, question(shown, text)))
                if not keys:
                    return shots, handed, printed, False
                answer = keys.pop(0)
            if answer not in YES:
                key = 0                          # the question's box leaves no key behind
                break
            printed += PRINTED_BYTES
        handed.append(mapped(key))
        again, page = step(page, key, browse)
        if not again:
            return shots, handed, printed, True
