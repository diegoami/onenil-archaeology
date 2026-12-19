"""T307: the rule of the match engine's timer and status-line leaves `1998:0096`, `00AB`, `0338`, `039A`, `03DB` (a model, checked against the routines' machine code).

A routine is `rule(name, args, rec, ds, rows, table3, teams, table2, script)`: `args` the words the routine takes (`0096`: [the divisor]; `03DB`: [the row, the unused word]; the others none), `rec` the bytes of the record
the far pointer of `03DB` names (a pair of words: the two counts), `ds` the 64 KiB data segment (not changed: the routines write only through the stubs), `rows` (not read), `table3` the table `DS:D7CE` points
at, `teams` (not read), `table2` the table `DS:D7D2` points at (its byte 0 is read), `script` (not used: no stub answers). It returns (None, the calls made in order, rec, ds, table3): a call is
`('out', port, byte)` for a write to a port, `(name, ...)` for the stubs: the library's string and number routines `232A:052F`, `07C9`, `030C`, `039D`, the screen fill `24BC:034B`, `1B55:1542` and the
interrupt setter `26B8:0094`, with their arguments.
"""
SPEAKER = 0x43                               # the timer's control port
TIMER = 0x40                                 # the timer's counter port
MODE = 0x36                                  # the control byte (counter 0, two bytes, mode 3)
FORCED = 0xFFFF                              # `00AB`: the divisor it sets
TICK = 0x1C                                  # `0058`: the interrupt vector
TICK_WORDS = (0xD1D0, 0xD1D2)                # the saved vector (offset, segment)
STATUS = (0xD0C7, 0xD0C6)                    # `0338`: the bytes it prints (the first below 0xFF)
UNSET = 0xFF
SCREEN_VAR = 0xDD5C                          # the string / buffer variable the routines print into
SOURCES = (0x1B10, 0x1CDC)                   # the string literals `0338` and `039A` copy first
NUMBER_COLUMNS = (0xE, 0x10)                 # `0338`: the columns of the two numbers
NUMBER_WIDTH = 6                             # `0338`: the width of both
NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}      # `022B`: a position index -> a column
NAME_STALE = 0                               # `022B`: any other word leaves its local unset (the stack's stale word: 0 here)
TEAM_ROW = 0x3A                              # `039A`: the size of a team's row of the table `DS:D7CE`
TEAM_WORD = 0xD6E6
ROW_BACK = 0x3B
STATUS_ID = 0x4B                             # `039A`: the arguments of `1B55:1542`
STATUS_FLAG = 6
BAR = (0xD0C9, 0xD0C8)                       # `03DB`: the two attribute bytes of the bar
BAR_LENGTH = 0x18                            # `03DB`: the bar's cells
ROW_BYTES = 0xA0
LEFT_BACK = 0x5C                             # `03DB`: the offsets from the row's start of the two fills
RIGHT_BACK = 0xA2
RIGHT_START = 0x23


def w16(b, offset):
    return b[offset & 0xFFFF] + 256 * b[(offset + 1) & 0xFFFF]


def rule(name, args, rec, ds, rows, table3, teams, table2, script):
    calls = []

    def out(port, value):
        calls.append(('out', port, value & 0xFF))

    def divisor(word):                        # `0096(word)`
        out(SPEAKER, MODE)
        out(TIMER, word & 0xFF)
        out(TIMER, (word >> 8) & 0xFF)

    def column(word):                         # `022B(word)`
        return NAMES.get(word & 0xFFFF, NAME_STALE)

    if name == '0096':
        divisor(args[0])
    elif name == '00AB':
        divisor(FORCED)
        calls.append(('0094', w16(ds, TICK_WORDS[0]), w16(ds, TICK_WORDS[1]), TICK))      # `0058(0)`: the saved vector is set again
    elif name == '0338':
        if ds[STATUS[0]] < UNSET:
            calls.append(('052F', SCREEN_VAR, SOURCES[0]))
            calls.append(('07C9', ds[STATUS[0]], 0))
            calls.append(('030C', SCREEN_VAR, NUMBER_COLUMNS[0], NUMBER_WIDTH))
            calls.append(('07C9', ds[STATUS[1]], 0))
            calls.append(('039D', SCREEN_VAR, NUMBER_COLUMNS[1], NUMBER_WIDTH))
    elif name == '039A':
        calls.append(('052F', SCREEN_VAR, SOURCES[1]))
        at = (w16(ds, TEAM_WORD) * TEAM_ROW + column(table2[0]) - ROW_BACK) & 0xFFFF
        calls.append(('1542', STATUS_ID, STATUS_FLAG, table3[at]))
    elif name == '03DB':
        first, second = w16(rec, 0), w16(rec, 2)
        total = (first + second) & 0xFFFF
        if total != 0:
            cells = ((second * BAR_LENGTH) & 0xFFFF) // total
            row = args[0]
            calls.append(('034B', cells, ds[BAR[0]], ('screen', (row * ROW_BYTES - LEFT_BACK) & 0xFFFF)))
            calls.append(('034B', (BAR_LENGTH - cells) & 0xFFFF, ds[BAR[1]], ('screen', (row * ROW_BYTES + 2 * (cells + RIGHT_START) - RIGHT_BACK) & 0xFFFF)))
    else:
        raise ValueError(name)
    return None, calls, bytes(rec), bytearray(ds), bytes(table3)
