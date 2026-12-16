"""T262: the rule of the cup pages' round lists `06E8:14E6(week, flag, kind)` and of the first pages `15E2`, `1615` (a model, checked against the routines' machine code).

A page is a list of the events the stubs see: `('clear', 0, 1, 80, 1, 24)`, `('label', kind, week)`, `('text', 7, 2, 1)`, `('line', club, week, row, column)`,
`('second', club, week, flag, row, column)`, `('copy',)`, and for a first page called with a flag `('screen', 0x4EF4)` and the key reads.
"""
SCREEN = 0x4EF4                         # the stored screen `15E2` and `1615` decode over the page when their flag is set (press any key)
FIRST_ROW, FIRST_COLUMN = 5, 0x13       # 1521-152B: the row before the first tie (it is incremented first) and the first column
LAST_ROW, SECOND_COLUMN = 0x15, 0x3B    # 1575-1580: past the row 21 the ties go on from the row 6 in the column 59
HOME = 1                                # the low nibble of the calendar entry's byte 2 for a home game


def round_list(week, flag, kind, order, calendar):
    """`14E6`: the home ties of the kind in the game week, in the order of `DS:D7D5` (`order[i]` is the club of the position i + 1)."""
    events = [('clear', 0, 1, 80, 1, 24), ('label', kind, week), ('text', 7, 2, 1)]
    row, column = FIRST_ROW, FIRST_COLUMN
    for club in order:
        entry = calendar.get((club, week))
        if entry and entry[1] != 0 and entry[2] & 0xF == HOME and entry[0] == kind:         # 1559-1570: an opponent, a home game, the kind
            row += 1
            if row > LAST_ROW:
                row, column = 6, SECOND_COLUMN
            events.append(('line', club, week, row, column))                      # 1585-1598: `1B55:167D`
            if flag:
                events.append(('second', club, week, flag, row, column))          # 15A3-15BB: `1B55:18BB`, the second leg
    events.append(('copy',))                                                      # 15CA-15D9: the buffer to the display
    return events


def first_page_a(value, kind, flag, order, calendar, keys):
    """`15E2(value, kind, flag)` (the League Cup, the FA Cup): the list of the week `value`; with the flag the stored screen first and a key after."""
    keys = iter(keys)
    events = [('screen', SCREEN)] if flag else []
    events += round_list(value, 0, kind, order, calendar)
    if flag:
        next(keys)                                                                # 160C: `232A:099B`
    return events


def first_page_b(kind, flag, order, calendar, keys):
    """`1615(kind, flag)` (the other cups): the list of the week 10 with the second leg of the week 12; with the flag the stored screen and, after each page,
    a key through the translator `06E8:0000`: Insert (0xD) draws the page again, any other key ends it."""
    keys = iter(keys)
    events = [('screen', SCREEN)] if flag else []
    while True:
        events += round_list(10, 12, kind, order, calendar)
        if not flag:
            return events
        if next(keys) != 0xD:                                                     # 1641-164A
            return events
