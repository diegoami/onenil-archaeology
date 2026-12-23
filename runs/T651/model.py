"""T651 (F646): the keys and cursors of the new game's four screens, and the printed cells they move, as rules.
`check.py` compares them with what the machine code does (`comparison_problems`); `tools/model_probe.py` mutates every
comparison and number here.

A key is a code of the program's queue (F233). A screen's cursor is a tuple; `*_key` gives the cursor after a key and
what the key opens (`None`: the same screen again), `*_cells` what the cursor prints."""

RETURN, ESC, TAB, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, INS, SPACE = 2, 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 32

# ---- the season list: `(bar, top)`, from 1; `n` files --------------------------------------------------------------
SHOWN = 9
SEASON_START = (1, 1)


def season_key(cursor, key, n):
    bar, top = cursor
    here = top + bar - 1
    if key == DOWN and here < n:
        return ((bar, top + 1) if bar == SHOWN else (bar + 1, top)), None
    if key == UP and here > 1:
        return ((bar, top - 1) if bar == 1 else (bar - 1, top)), None
    if key == PGUP:
        if top <= 1:
            return (1, top), None
        return (bar, max(1, top - SHOWN)), None
    if key == PGDN:
        if top + SHOWN - 1 >= n:
            return (min(n, SHOWN), top), None
        return (bar, n - SHOWN + 1 if top + 2 * SHOWN > n else top + SHOWN), None
    if key == HOME:
        return SEASON_START, None
    if key == END:
        return (min(SHOWN, n), max(1, n - SHOWN + 1)), None
    if key == RETURN:
        return cursor, here                                     # the number of the file chosen, from 1
    return cursor, None                                         # `Esc` too


def season_text(year):
    return f'{year - 1}/{year % 100:02d}'


def season_cells(cursor, files, names):
    """`files` are `(country, year)`; `names[country]` the country's name. The nine rows from row 15: the name from
    column 28 (1Fh), the season from column 37 (17h, over the end of a long name); the other cells of the box are blank; the
    bar (70h) over 18 cells from column 27."""
    bar, top = cursor
    cells = {}
    for k in range(SHOWN):
        line = [(' ', None)] * 18                               # columns 27 ... 44
        if top - 1 + k < len(files):
            country, year = files[top - 1 + k]
            for i, char in enumerate(names[country]):
                line[1 + i] = (char, 0x1F)
            for i, char in enumerate(season_text(year)):
                line[10 + i] = (char, 0x17)
        for i, (char, attribute) in enumerate(line):
            cells[15 + k, 27 + i] = (ord(char), attribute)
    for column in range(27, 45):
        code, _ = cells.get((bar + 14, column), (None, None))
        cells[bar + 14, column] = (code, 0x70)
    return cells


# ---- the number of players: `sel` 1 (ONE) or 2 (TWO) ----------------------------------------------------------------
PLAYERS_START = 1
WORDS = {1: 'ONE', 2: 'TWO'}


def players_key(sel, key):
    if key in (LEFT, UP, RIGHT, DOWN):
        return 3 - sel, None
    if key in (HOME, PGUP):
        return 1, None
    if key in (END, PGDN):
        return 2, None
    if key == RETURN:
        return sel, sel                                         # the number of managers
    if key == ESC:
        return sel, 'exit'
    return sel, None


def players_cells(sel):
    """The word on row 24 from column 36 (attribute 5) and the bar over 7 cells of row 21."""
    cells = {(24, 36 + i): (ord(c), 5) for i, c in enumerate(WORDS[sel])}
    for column in range(33 if sel == 1 else 41, (33 if sel == 1 else 41) + 7):
        cells[21, column] = (None, 0x70)
    return cells


# ---- the club browser of a new game: `(page, cursor, view, win)` ----------------------------------------------------
ROWS = 16
LAST_PAGE = 65                                                  # the byte `DS:0002`: the fifth page
FIRST_PAGE_OF_A_NEW_MANAGER = 17                                # a manager with no club yet (`0685`)


def browser_start(view=3, win=3):
    return (FIRST_PAGE_OF_A_NEW_MANAGER, 1, view, win)


def browser_club(state):
    """The place under the bar; in mode 0 the places of the pages hold the clubs of the same number."""
    return state[0] + state[1] - 1


def browser_key(state, key, manager, other):
    """`manager` is the manager asked (1 or 2), `other` the first manager's club."""
    page, cursor, view, win = state
    if key == ESC:
        return state, 'exit'
    if key == PGUP:
        return (page, 1, view, win), None
    if key == PGDN:
        return (page, ROWS, view, win), None
    if key == UP:
        return (page, cursor - 1 or ROWS, view, win), None
    if key == DOWN:
        return (page, cursor % ROWS + 1, view, win), None
    if key == LEFT:
        return (LAST_PAGE if page == 1 else page - ROWS, cursor, view, win), None
    if key == RIGHT:
        return (1 if page == LAST_PAGE else page + ROWS, cursor, view, win), None
    if key == HOME:
        return (1, cursor, view, win), None
    if key == END:
        return (LAST_PAGE, cursor, view, win), None
    if key == INS:
        return (page, cursor, view % 3 + 1, win), None
    if key == TAB:
        return (page, cursor, view, 2 if win == 3 else 3), None
    if key == SPACE:
        return state, 'squad'
    if key == RETURN:
        club = browser_club(state)
        if manager == 2 and club == other:
            return state, 'taken'
        return state, ('club', club)
    return state, None


def browser_cells(state, clubs, division_of, divisions, manager):
    """The left list (the division of the page's first club on row 3, sixteen clubs from row 5, column 3), the bar
    (70h over 17 cells from column 2), the club under the bar in the middle box, and the manager's number."""
    page, cursor, view, _ = state
    cells = {}
    for i, char in enumerate(divisions[division_of(page)]):
        cells[3, 3 + i] = (ord(char), None)
    for k in range(ROWS):
        name = clubs[page + k - 1]
        for i, char in enumerate(name + '-' * (15 - len(name))):
            cells[5 + k, 3 + i] = (ord(char), None)
    for column in range(2, 19):
        code, _ = cells.get((cursor + 4, column), (None, None))
        cells[cursor + 4, column] = (code, 0x70)
    name = clubs[browser_club(state) - 1]
    dashed = name + '-' * (15 - len(name))
    if view == 3:                                               # the team: the name on the box's top border
        row, column, text = 1, 23, dashed
    elif view == 2:                                             # the staff: after `STAFF for`
        row, column, text = 2, 34, dashed
    else:                                                       # the club's facts: right-aligned to column 53
        row, column, text = 4, 39, '-' * (15 - len(name)) + name
    for i, char in enumerate(text):
        cells[row, column + i] = (ord(char), None)
    cells[25, 78] = (ord(str(manager)), 0x4F)
    return cells


# ---- the nationality list: `(start, row)` ---------------------------------------------------------------------------
NAMES_SHOWN = 16
LAST_START = 113


def nation_start(default):
    if default == 0:
        return (1, 1)
    row = (default - 1) % NAMES_SHOWN + 1
    return (default - row + 1, row)


def nation_key(cursor, key):
    start, row = cursor
    if key in (UP, LEFT):
        if row > 1:
            return (start, row - 1), None
        return ((start - NAMES_SHOWN, NAMES_SHOWN) if start != 1 else cursor), None
    if key in (DOWN, RIGHT):
        if row < NAMES_SHOWN:
            return (start, row + 1), None
        return ((start + NAMES_SHOWN, 1) if start < LAST_START else cursor), None
    if key == PGUP:
        return ((start - NAMES_SHOWN, row) if start != 1 else cursor), None
    if key == PGDN:
        return ((start + NAMES_SHOWN, row) if start < LAST_START else cursor), None
    if key == HOME:
        return (1, 1), None
    if key == END:
        return (LAST_START, NAMES_SHOWN), None
    if key == RETURN:
        return cursor, ('nationality', start + row - 1)
    return cursor, None                                         # `Esc` too


def nation_cells(cursor, names):
    """Sixteen names of the table from row 4, column 58; the bar (70h) over 17 cells from column 57."""
    start, row = cursor
    cells = {}
    for k in range(NAMES_SHOWN):
        for i, char in enumerate(names[start + k].ljust(16)):
            cells[4 + k, 58 + i] = (ord(char), None)
    for column in range(57, 74):
        code, _ = cells.get((row + 3, column), (None, None))
        cells[row + 3, column] = (code, 0x70)
    return cells


def nation_arrows(cursor):
    """Whether the up and the down arrow of row 21 (columns 58 and 59) are lit (0Eh): down is lit at every name (the
    routine puts it out from name 132 on, and the last is 128)."""
    number = cursor[0] + cursor[1] - 1
    return (number > 1, True)
