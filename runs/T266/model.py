"""T266: the rule of the match engine's entity-record and pitch-map helpers (`1998:081B`, `084B`, `087B`, `0987`, `09A3`, `09E9`, `0B3F`, `0DD5`, `0E25`) (a model, checked against the routines' machine code).

`rule(name, args, record, map_a, map_b, rows, v, draws)` returns a dict: `value` (the low byte for a predicate, the word for a routine that returns a word, None for a procedure), the entity `record` (32 bytes),
the two maps, the 15-byte `rows` and `asked`, the sizes the routines asked of the runtime's `random(n)`. `v` holds the globals (`D074`, `0D32`, `0D2E`); `draws` the answers of `random`.
"""
DIRECTION = (255, 1)                     # DS:A338, A339 (`09A3`: the step of a tile's row)
CELLS = 0x90E                            # the first cell of a map; a row is 160 bytes, a cell 2
ROW_BYTES, CELL_BYTES = 0xA0, 2
FREE_TILES = (0xCFE, 0xEFE, 0xEAF, 0xEAE)        # `087B`: a tile that a moving entity gives back to the map beneath
FREE_KIND = 5                            # `087B`: or a cell whose byte +1 is 5
BOUNDS = {'081B': (9, 0x27), '084B': (8, 0x25)}      # |byte +0| at most, |byte +1| at most (the bytes of the word)
RATING = (8, 0x10, 0x18)                 # `0DD5`: the row's byte +6 below these gives 2, 1, 0 (else -1)
CLAMP = (1, 0x20)                        # `1998:0DAE`: the rating's range
START_TILE = 0xF07                       # `09E9`: the tile an entity starts with
ROW_SIZE = 15                            # the rows `DS:D7BE` points at
RATING_BYTE = 6


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


def s16(v):
    v &= 0xFFFF
    return v - 65536 if v >= 32768 else v


def w16(b, offset):
    return b[offset] + 256 * b[offset + 1]


def put16(b, offset, v):
    b[offset] = v & 0xFF
    b[offset + 1] = (v >> 8) & 0xFF


def cell(row, col):
    """The offset of the cell (row, col) (signed bytes) in a map."""
    return (s8(row) * ROW_BYTES + s8(col) * CELL_BYTES + CELLS) & 0xFFFF


def step(rows, index):
    """`0DD5`: 2, 1, 0 or -1 by the row's byte +6 (a signed byte)."""
    r = s8(rows[index * ROW_SIZE + RATING_BYTE])
    return 2 if r < RATING[0] else 1 if r < RATING[1] else 0 if r < RATING[2] else -1


def clamp(v):
    v = s8(v)
    return max(CLAMP[0], min(CLAMP[1], v))


def rule(name, args, record, map_a, map_b, rows, v, draws):
    rec, a, b, rw = bytearray(record), bytearray(map_a), bytearray(map_b), bytearray(rows)
    asked = []
    value = None
    script = list(draws)

    def draw(n):
        asked.append(n & 0xFFFF)
        return script.pop(0)

    if name in BOUNDS:
        value = 1 if abs(s8(args[0])) <= BOUNDS[name][0] and abs(s8(args[0] >> 8)) <= BOUNDS[name][1] else 0
    elif name == '087B':
        spot = cell(rec[2], rec[3])
        if a[spot + 1] == FREE_KIND or w16(a, spot) in FREE_TILES:          # (the routine tests that the cell changed first: with equal cells the tile written below overwrites the give-back)
            put16(a, spot, w16(b, spot))
        put16(rec, 2, w16(rec, 0))
        put16(a, cell(rec[0], rec[1]), w16(rec, 4))
    elif name == '0987':
        put16(rec, 0, v['0D32'])
        put16(rec, 2, w16(rec, 0))
        rec[6] = 0
    elif name == '09A3':
        tile, packed = args[0], args[1]
        put16(rec, 4, tile)
        rec[1] = (s8(packed >> 8) + s8(DIRECTION[0 if tile == 0xEAE else 1])) & 0xFF
        rec[0] = packed & 0xFF
        if v['D074'] == 0:
            return rule('087B', [], bytes(rec), bytes(a), bytes(b), bytes(rw), v, draws)
    elif name == '09E9':
        put16(rec, 0xB, 0)
        put16(rec, 4, START_TILE)
        rec[0xD] = rec[0xE] = 0
        put16(rec, 0, v['0D2E'])
        put16(rec, 2, w16(rec, 0))
    elif name == '0B3F':
        value = ((abs(s16(w16(rec, 7))) + abs(s16(w16(rec, 9)))) * w16(rec, 0xB)) & 0xFFFF
    elif name == '0DD5':
        value = step(rw, args[0]) & 0xFFFF
    elif name == '0E25':
        index, sign, spread, other = args[0], s16(args[1]), args[2], args[3]
        t = step(rw, index)
        base = s8(rw[index * ROW_SIZE + RATING_BYTE])
        if sign > 0:
            first, second = draw(2), draw(spread + 2)
            total = base + second - first + t
        elif sign < 0:
            first, second = draw(2), draw(spread + 2)
            total = base - second + first + t
        else:
            first, second = draw(spread + 2), draw(spread + 2)
            total = base + second - first + t
        rw[index * ROW_SIZE + RATING_BYTE] = clamp(total) & 0xFF
    else:
        raise ValueError(name)
    return {'value': value, 'record': bytes(rec), 'map_a': bytes(a), 'map_b': bytes(b), 'rows': bytes(rw), 'asked': asked}


WORD = ('0B3F', '0DD5')                 # the routines whose value is the whole word AX; the predicates give the low byte; the procedures none
