"""T650 (F645): the rules of the season-end screens' keys, as read from the listings (F240, F241, F246).

`runs/T650/check.py` compares every rule with the machine code."""

ESC, RETURN = 1, 2
NEWER, OLDER = (5, 7), (6, 8)                   # Up and Left; Down and Right
FIRST, LAST = (9, 11), (10, 12)                 # Home and PageUp; End and PageDown
# the question's keys (`232A:06E5`, the set at `DS:A2CA`): the answer each gives; any other key is not one
ANSWERS = {ord('Y'): True, ord('y'): True, ord('N'): False, ord('n'): False, ESC: False}


def answer(code):
    """True (yes), False (no) or None (the question still waits)."""
    return ANSWERS.get(code)


def year_of(count, cursor):
    """The year word of the made-up record `cursor` of `count` (the newest is 1)."""
    return 1998 + count - cursor


def label(year):
    """`YEAR : ` as drawn: the year less 3, a slash, two digits of the year less 2."""
    return f'{year - 3}/{(year - 2) % 100:02d}'


def file_name(game, year):
    """The file the viewer is given: the game's name before its first point, a point, two digits of the year less 2."""
    return f"{game.split('.')[0]}.{(year - 2) % 100:02d}"


def step(count, cursor, code):
    """The cursor after `code` on the list of `count` records. There is no wrap."""
    if code in NEWER:
        return max(1, cursor - 1)
    if code in OLDER:
        return min(count, cursor + 1)
    if code in FIRST:
        return 1
    if code in LAST:
        return count
    return cursor


def walk(count, keys, game='SAVE1.1-0'):
    """(the cursor of each page drawn, the files the viewer is asked for) for a run of keys on the list."""
    if count == 0:
        return [], []
    cursor, pages, opened = 1, [1], []
    for code in keys:
        if code == ESC:
            break
        if code == RETURN:
            opened.append(file_name(game, year_of(count, cursor)))
        else:
            cursor = step(count, cursor, code)
        pages.append(cursor)
    return pages, opened
