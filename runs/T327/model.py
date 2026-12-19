"""T327: the rule of the forced sale `1B55:378A(m)` and its worker `1B55:3714` (the human manager `m`, 1 or 2, is over his debt limit): a model, checked against the routines' machine code.

A state is a dict as in `sale_oracle.py`: `dcb9` ({m: club}), `clubs` ({club: the 62 bytes of its record}), `game` (the game record's bytes), `p8` ({id: the 8-byte record}), `p15` ({id: the 15-byte record}),
`screens` ({'dd58': (offset, segment), 'dd5c': (offset, segment)}, the display buffer and the working buffer `DS:DD58`, `DS:DD5C`).
`forced_sale` returns (the events the stubs would see, the ids marked in the order they were marked, the 15-byte records afterwards); a marked player's byte `+0xD` is 2.
"""
DS = 0x2864                      # the data segment's paragraph
ROW = 0xF00                      # the 25th row of a screen buffer: 24 rows of 160 bytes
ROW_BYTES = 0xA0
SECOND_LIST = 0x30               # `378A`'s second list: the game record's `0x28 * m + 0x30`, 20 words (F209: the human's second squad)
MARKED = 2                       # the sale mark in `p15[0xD]` (F187, F193)


def word(data, at):
    return data[at] | data[at + 1] << 8


def candidates(state, m):
    """The two lists `3714` walks, as the ids they hold (20 words each; `378A` 3793-37C0)."""
    record = state['clubs'][state['dcb9'][m]]
    game = state['game']
    base = 0x28 * m + SECOND_LIST
    return [[word(record, 2 * i) for i in range(20)], [word(game, base + 2 * i) for i in range(20)]]


def worker(state, ids, marked):
    """`1B55:3714`: for each of the 20 slots (an empty one is skipped, the loop goes on), mark the player when his age byte `p8[1]` is above 17, his contract byte `p15[0xC]` is not 0 and
    he is not marked already (`3722`-`3780`; the marks the first list made count for the second)."""
    for pid in ids:
        if pid == 0:
            continue                                                     # 372C-3731
        if state['p8'][pid][1] <= 0x11:
            continue                                                     # 374A-374F: unsigned
        record = state['p15'][pid]
        if record[0xC] == 0 or record[0xD] == MARKED:
            continue                                                     # 3766 and 376D
        record[0xD] = MARKED                                             # 3774
        marked.append(pid)                                               # 377C: the counter `[bp - 2]` of `378A`


def forced_sale(state, m):
    """`1B55:378A(m)`: (the events, the ids marked). Nothing is drawn when no player was marked (`37C3`-`37C9`)."""
    state = {**state, 'p15': {pid: bytearray(rec) for pid, rec in state['p15'].items()}}
    marked = []
    for ids in candidates(state, m):                                    # 3793-37C0: the club's first 20 words, then the manager's second list
        worker(state, ids, marked)
    if not marked:
        return [], marked, state['p15']
    (off58, seg58), (off5c, seg5c) = state['screens']['dd58'], state['screens']['dd5c']
    shown = (off58 + ROW, seg58)
    events = [('move', ROW_BYTES, 'stack', shown),                      # 37D0-37DF: the display's 25th row saved to the stack
              ('decode', (0xDD5C, DS), (0x2E6A, DS)),                    # 37E4-37EE: `232A:052F(DS:2E6A, DS:DD5C)`: the stored screen over the working buffer
              ('draw', 1, 0x19, state['dcb9'][m]),                       # 37F3-3802: `0EE3(1, 0x19, club)`
              ('move', ROW_BYTES, shown, (off5c + ROW, seg5c)),          # 3805-381C: the working buffer's 25th row onto the display
              ('set', 2, 'stack'),                                       # 3821-3829: `26C9:0D94`, the set of the one key
              ('wait', 'stack'),                                         # 382E: `232A:0795`
              ('move', ROW_BYTES, shown, 'stack')]                       # 3833-3846: the saved row back
    return events, marked, state['p15']
