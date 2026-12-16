"""T265: the rule of the match engine's small geometry and side predicates (`0AB9:1C7E` ... `2304`) (a model, checked against the routines' machine code).

A routine is `rule(name, args, record, g, table_a, table_b, draws)`: `record` the bytes of the scene record the far pointer names, `g` the globals (`D09F`, `D0AC`, `D0AE`, `CF46`, `CF53`; `CF47` is the high byte of the word `CF46`), `table_a` the rows
`DS:D7BA` points at (8 bytes), `table_b` those `DS:D7BE` points at (15 bytes), `draws` the answers of the library's draw `24BC:0D1C(size)` (`random(size) = 1`, F187). It returns (value, the draws asked, the bytes
`DS:CD02 + 25 i` it wrote (a dict offset -> byte, for `1C7E`, whose value is not defined) or None): the value is the low byte for a predicate (the high byte of AX is stale) and the whole word for a routine that returns a word.
"""
DIRECTION = (255, 1)                     # DS:A338, A339: the direction of the actor's side (-1, +1)
SLOT = (11, 0)                           # DS:0D56, 0D57: the base of the slot a side's player takes
LIMIT = (2, 4)                           # DS:0A12, 0A13: the nearness the two rows of the pitch allow
SIDE_SPLIT = 12                          # the scene indexes 0 ... 11 are one side, 12 and above the other
NEAR = (33, 2)                           # `207F`: the distance along the pitch at least, across it at most
BOX = (25, 5)                            # `20C5`: the same for the box
FAR_LIMIT = 0x1C                         # `215D`: the distance beyond which the second limit holds
ROW_SPAN = 12                            # `215D`: the margin added to the row's byte +6
PLAYERS, STRIDE = 22, 25                 # `1C7E`: the 22 records of 25 bytes from `DS:CD02 + 25`


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def w16(b, offset):
    return b[offset] + 256 * b[offset + 1]


def below(record):
    """`1CBB`: the scene index (byte +7) is below 12."""
    return 1 if record[7] < SIDE_SPLIT else 0


def facing(g, record):
    """`1ECC`: the direction (255 or 1) of the record's side, turned round when the ball's distance `D0AE` is above the signed byte `D0AC`."""
    turned = 1 if g['D0AE'] > s8(g['D0AC']) else 0
    return DIRECTION[below(record) ^ turned]


def rule(name, args, record, g, table_a, table_b, draws):
    asked = []
    wrote = None
    d = facing(g, record) if name in ('1ECC', '1F33', '1F5E', '1FD3', '2029', '207F', '20F5', '2129', '215D') else None
    if name == '1C7E':
        wrote = {STRIDE * i: args[0] & 0xFF for i in range(1, PLAYERS + 1)}
        value = None
    elif name == '1CBB':
        value = below(record)
    elif name == '1CD6':
        value = 1 if g['D09F'] < SIDE_SPLIT else 0
    elif name == '1E4E':
        value = 1 if below(record) == (1 if g['D09F'] < SIDE_SPLIT else 0) else 0
    elif name == '1E71':
        row = (w16(record, 0xE) * 15) & 0xFFFF
        size = (0x21 - s8(table_b[(row + 8) & 0xFFFF])) & 0xFFFF
        asked.append(size)
        value = draws[0] & 0xFF
    elif name == '1ECC':
        value = d
    elif name == '1F0C':
        value = 1 if g['D09F'] == record[7] and g['CF53'] == 0 else 0
    elif name == '1F33':
        value = 1 if s8(d) * s8(record[1]) < 0 else 0
    elif name == '1F5E':
        a, b = args[0] & 0xFF, (args[0] >> 8) & 0xFF
        value = (((s8(b) * s8(d)) & 0xFF) << 8) | ((s8(a) * s8(d)) & 0xFF)
    elif name == '1F99':
        value = 1 if w16(record, 0) == w16(record, 8) else 0
    elif name == '1FB6':
        value = 1 if w16(record, 0) == g['CF46'] else 0
    elif name == '1FD3':
        value = 1 if s8(g['CF46'] >> 8) * s8(d) > args[0] + s8(d) * s8(record[1]) else 0
    elif name == '2029':
        value = 1 if args[0] + s8(g['CF46'] >> 8) * s8(d) < s8(d) * s8(record[1]) else 0
    elif name == '207F':
        along, across = s8(args[0] >> 8), s8(args[0])
        value = 1 if along * s8(d) <= -NEAR[0] and abs(across) <= NEAR[1] else 0
    elif name == '20C5':
        value = 1 if abs(s8(args[0] >> 8)) >= BOX[0] and abs(s8(args[0])) <= BOX[1] else 0
    elif name in ('20F5', '2129'):
        along = s8(args[0] >> 8) * s8(d)
        value = 1 if (along <= -BOX[0] if name == '20F5' else along >= BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0
    elif name == '215D':
        if rule('1F33', (), record, g, table_a, table_b, draws)[0] != 0:
            value = 0
        else:
            row = (w16(record, 0xE) << 3) & 0xFFFF
            reach = table_a[(row + 6) & 0xFFFF] + ROW_SPAN
            if abs(s8(record[1])) < reach:
                value = 0
            else:
                limit = LIMIT[1 if abs(s8(record[1])) > FAR_LIMIT else 0]
                value = 1 if abs(s8(record[0])) <= limit else 0
    elif name == '2304':
        value = (SLOT[below(record)] + args[0]) & 0xFFFF
    else:
        raise ValueError(name)
    return value, asked, wrote


WORD = ('1F5E', '2304')                 # the routines whose value is the whole word AX; the others give the low byte
