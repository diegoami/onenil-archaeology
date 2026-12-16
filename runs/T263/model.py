"""T263: the rule of the cups' second pages `06E8:1B31` (with `188E`, `192D`, `1AAA`, `1746`, `16EF`, `1650`, `19F3`, `1B55:1798`) (a model, checked against the routines' machine code).

`second_page(kind, flag, order, calendar, week, flag_02d6, groups, keys)` returns (events, calendar afterwards): the events the stubs see (`clear`, `line`, `second`, `label`, `text`,
`screen`, `copy`) and the calendar, a dict {(club, week): (kind, opponent, status)}, with the writes the routines make into it (`1746` clears the venue of a neutral tie's opponent,
`1650` writes it back).
"""
ROUNDS = {3: [0x0E, 0x12, 0x19, 0x1F, 0x25], 4: [0x1D, 0x23, 0x29, 0x2E, 0x33]}     # DS:033C (the League Cup) and DS:0342 (the FA Cup): the weeks of the five rounds
ROWS = [None, 2, 2, 0x0D, 0x15, 0x15]                  # DS:0347 + round: the row of a round's box (the ties start on the row after it)
COLUMNS = [None, 0x13, 0x3B, 0x3B, 0x13, 0x3B]          # DS:034D + round
BOX_ROW = {'a': 2, 'b': 0x0D, 'c': 0x15}                # DS:0348, 034A, 034B (rows used by `192D` and `1AAA`)
LEFT, RIGHT = 0x13, 0x3B                                # DS:034E, 034F
GROUP_WEEKS = [None, 0x1B, 0x21, 0x27, 0x2B, 0x30, 0x35]     # DS:A25B + round: the weeks of the European Cup's six group rounds
GROUP_ROW = {1: 0, 5: 0x0C}                             # DS:0354 + (group = 1): the row before a group's first line
CLASS_5 = 5                                             # DS:A26A + week: the class of a week (5: the European Cup's draw weeks)
SCREEN_DRAW, SCREEN_ASK = 0x4EAE, 0x4EF4                # the stored screens `1B31` decodes with `DS:02D6` / the flag
SCREEN_DUE = 0x59A6                                     # the stored screen `1AAA` decodes when the European Cup's draw is due


def nibble(entry):
    return entry[2] & 0xF if entry else 0


def box(state, kind, week, second, row, column, events):
    """`1746`: the ties of the kind in the week (a neutral tie only once), then the title; `1650` writes the neutral venues back."""
    calendar, order = state['calendar'], state['order']
    listed = False
    counter = row
    for club in order:
        entry = calendar.get((club, week))
        if not entry or entry[1] == 0 or entry[0] != kind or nibble(entry) == 0:
            continue
        listed = True
        counter += 1                                                          # 16EF: the row is increased before the line
        events.append(('line', club, week, counter, column))
        if second:
            events.append(('second', club, week, second, counter, column))
        if nibble(entry) == 2:                                                # 17DA-182F: the opponent's venue is cleared
            opponent = calendar.get((entry[1], week))
            if opponent:
                calendar[(entry[1], week)] = (opponent[0], opponent[1], opponent[2] & 0xF0)
    for club in order:                                                        # 1650: a neutral tie's opponent gets the venue 2 again
        entry = calendar.get((club, week))
        if nibble(entry) == 2:
            opponent = calendar.get((entry[1], week), (0, 0, 0))
            calendar[(entry[1], week)] = (opponent[0], opponent[1], (opponent[2] & 0xF0) + 2)
    if listed and (kind != 6 or week in (0x14, 0x39)):                        # 1844-1885
        events.append(('label', kind, week))
        events.append(('text', 7, (row - 1) & 0xFF, (column - 0x12) & 0xFF))


def group(state, g, events):
    """`19F3(g)`: the home games of a group's four clubs in the six group weeks."""
    clubs = state['groups']
    if clubs[g] == 0:
        return
    row = GROUP_ROW[g]
    for round_ in range(1, 7):                                                # 1A9D: the loop ends after the round 6
        for k in range(g, g + 4):
            entry = state['calendar'].get((clubs[k], GROUP_WEEKS[round_]))
            if nibble(entry) == 1:
                row += 1
                events.append(('line', clubs[k], GROUP_WEEKS[round_], row, RIGHT))


def page_188e(state, kind, events):
    weeks = ROUNDS[kind]
    for j in range(1, 6):
        if j == 1 or weeks[j - 2] <= state['week']:                           # 18DC-18F5: a round is shown when the one before has been played
            box(state, kind, weeks[j - 1], 0, ROWS[j], COLUMNS[j], events)


def page_192d(state, kind, events):
    week = state['week']
    if week >= 0x0C:
        box(state, kind, 0x14, 0x16, BOX_ROW['a'], LEFT, events)
    if week >= 0x16:
        box(state, kind, 0x1B, 0x21, BOX_ROW['a'], RIGHT, events)
    if week >= 0x21:
        box(state, kind, 0x27, 0x2B, BOX_ROW['b'], RIGHT, events)
    if week >= 0x2B:
        box(state, kind, 0x30, 0 if kind == 7 else 0x35, BOX_ROW['c'], RIGHT, events)


def page_1aaa(state, kind, flag, events):
    week = state['week']
    if flag == 0 and state['classes'][week] == CLASS_5 and 0x16 < week < 0x39:        # 1AC4-1AE8 with `1B55:1798`
        events.append(('screen', SCREEN_DUE))
    box(state, kind, 0x14, 0x16, BOX_ROW['a'], LEFT, events)
    group(state, 1, events)
    group(state, 5, events)
    if week >= 0x35:
        box(state, kind, 0x39, 0, 0x17, LEFT, events)


def second_page(kind, flag, order, calendar, week, flag_02d6, groups, classes, keys):
    state = {'calendar': dict(calendar), 'order': order, 'week': week, 'groups': [0] + list(groups) + [0] * (8 - len(groups)), 'classes': classes}
    keys = iter(keys)
    events = []
    while True:
        events.append(('clear', 0, 1, 80, 1, 24))
        if kind in (3, 4):
            page_188e(state, kind, events)
        elif kind == 6:
            page_1aaa(state, kind, flag, events)
        else:
            page_192d(state, kind, events)
        if flag_02d6 != 0:
            events.append(('screen', SCREEN_DRAW))                            # 1B5C-1B72
        elif flag != 0:
            events.append(('screen', SCREEN_ASK))
        events.append(('copy',))
        if flag == 0:
            return events, state['calendar']
        if next(keys) != 0xD:                                                 # 1B9D-1BAE: a key through the translator; Insert draws again (each pass takes a key)
            return events, state['calendar']
