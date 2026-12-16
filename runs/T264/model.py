"""T264: the rule of the European Cup group tables page `01EF:487C` (with `47EE`, `44D1`, `06E8:0000`) (a model, checked against the routines' machine code).

`page(flag, clubs, orders, records, keys, base)` returns the events the stubs see (`screen`, `name`, `num`, `cell`, `copy`): `clubs` are the eight bytes of `DS:DCA5 + 1 ... 8`, `orders` the eight of
`DS:DCAD + 1 ... 8` (a position each), `records` the 12-byte records of the positions 0 ... 8 (`records[12 p:12 p + 12]`), `keys` the keys the reader gives, `base` the byte at `DS:DCA5`.
"""
STORED_PAGE, STORED_PROMPT = 0x5666, 0x4EDA            # the stored screens: the group tables' frame, the prompt row
ROW_A, ROW_B = 8, 17                                   # DS:02BD, DS:02BC: the first row of the group tables A (the group 1) and B (the group 5)
NAME_COLUMN = 7                                        # the column of a club's name
FIELDS = [(0, 1, 26), (2, 1, 31), (4, 1, 36), (6, 1, 41), (3, 1, 46), (5, 1, 51), (7, 1, 56), (8, 2, 62), (10, 2, 68), (1, 1, 74)]     # (the record's offset, its size, the column it ends on)
INSERT = 0xD                                           # the key that draws the page again


def row(events, record, club, row_number):
    """`44D1(record, club, row)`: the club's name at (row, 7), then the ten numbers, each right-aligned to its column."""
    events.append(('name', club, row_number, NAME_COLUMN))
    for offset, size, column in FIELDS:
        events.append(('num', record[offset] + 256 * record[offset + 1] if size == 2 else record[offset]))
        events.append(('cell', row_number & 0xFF, column))


def group(events, group_number, clubs, orders, records, base):
    """`47EE(group)`: the four clubs from the position `group_number` in the order of the array, one row each from the group's first row; nothing when the first club (`DS:DCA6`) is 0."""
    row_number = ROW_A if group_number == 1 else ROW_B
    if clubs[0] == 0:
        return
    for k in range(group_number, group_number + 4):
        position = orders[k - 1]
        row(events, records[12 * position:], base if position == 0 else clubs[position - 1], row_number)
        row_number += 1


def page(flag, clubs, orders, records, keys, base):
    keys = iter(keys)
    events = []
    while True:
        events.append(('screen', STORED_PAGE))
        group(events, 1, clubs, orders, records, base)
        group(events, 5, clubs, orders, records, base)
        if flag != 0:
            events.append(('screen', STORED_PROMPT))
        events.append(('copy',))
        if flag == 0:
            return events
        if next(keys) != INSERT:                                              # the translator `06E8:0000` maps 2, 0xC to 6 and 0xB, 0xE, 0xF to 5: never to 0xD
            return events
