"""T649 (F644): the rules of the cup screens' keys, as read from the listings (F256, F257, F258, F259).

`01EF:48DB` with the translator `06E8:0000`, the chooser `232A:0EC4` and the pages that exist only from a week; and
the keys of the screens at a draw. `runs/T649/check.py` compares every rule with the machine code."""

PAGES, FIRST_PAGE, LAST_PAGE = 11, 1, 11
# the first game week each page can be shown in (`DS:02BD + page`)
FROM_WEEK = {1: 0, 2: 8, 3: 0, 4: 23, 5: 0, 6: 12, 7: 0, 8: 12, 9: 0, 10: 12, 11: 22}
ESC, INSERT = 1, 13
TRANSLATED = {2: 6, 12: 6, 11: 5, 14: 5, 15: 5}             # Return, PgDn to Down; PgUp, 0Eh, 0Fh to Up
LETTERS = {'L': 1, 'F': 3, 'U': 5, 'C': 7, 'E': 9}
BACK, ON, HOME, END = (5, 7), (6, 8), 9, 10


def next_page(page, code, week):
    """The page drawn after `code` on `page` in the game week `week`; None when the screen ends."""
    code = TRANSLATED.get(code, code)
    if code == ESC:
        return None
    letter = chr(code).upper() if ord('a') <= code <= ord('z') else chr(code)
    page = LETTERS.get(letter, page)
    step = -1 if code in BACK else 1 if code in ON else 0
    if code == HOME:
        return FIRST_PAGE
    if code == END:
        return LAST_PAGE if week >= FROM_WEEK[LAST_PAGE] else FIRST_PAGE
    page = (page - 1 + step) % PAGES + 1
    while week < FROM_WEEK[page]:
        page = (page - 1 + step) % PAGES + 1
    return page


def walk(keys, week):
    """The pages drawn for a run of keys: the first page, then one for each key that does not end the screen."""
    pages, page = [FIRST_PAGE], FIRST_PAGE
    for code in keys:
        page = next_page(page, code, week)
        if page is None:
            break
        pages.append(page)
    return pages


def draws_again(routine, code):
    """A screen at a draw: whether `code` draws it again (else it ends). The League and FA Cups' first page takes any
    key to end; the others draw again on Insert."""
    return routine != '06E8:15E2' and code == INSERT
