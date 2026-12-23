"""T647 (F642): the made-up leagues the table is drawn over, and the named states.

No name or byte of the original's data files is used: eighty invented clubs in five leagues of sixteen, their numbers
drawn from a seeded generator, two invented managers."""
import random
import struct

PAGES, ROWS, CLUBS = 5, 16, 80
LEAGUES = ['ALPHA LEAGUE', 'BETA LEAGUE', 'GAMMA DIVISION', 'DELTA DIV', 'EPSILON LEAGUE']
BEFORE = 0x100                  # the table's records start here in their segment: the record of club 0 lies before


def league(seed=0, *, manager=1, own=20, second=0, empty=(), mixed=False, values=None, names=None, leagues=None):
    """A made-up world as data. `own` and `second` are the two managers' clubs (0: none), `manager` the one looking;
    `empty` places of the order array hold no club; `mixed` shuffles the order across the leagues; `values` is 'zero' or
    'top' (every number 0, or as large as its field holds) instead of drawn ones; `names` 'long' (15 letters) or
    'short' (one letter); `leagues` overrides the league names."""
    rng = random.Random(seed)
    order = []
    for level in range(PAGES):
        block = list(range(level * ROWS + 1, level * ROWS + ROWS + 1))
        rng.shuffle(block)
        order += block
    if mixed:
        rng.shuffle(order)
    for place in empty:
        order[place - 1] = 0
    levels = {c: (c - 1) // ROWS for c in range(1, CLUBS + 1)}
    labels = {}
    for club in range(1, CLUBS + 1):
        text = f'CLUB {club:02d} ' + 'ABCDEFGH'[:rng.randrange(0, 8)]
        labels[club] = (text + 'QRSTUVWXYZ')[:15] if names == 'long' else chr(65 + club % 26) if names == 'short' else text.strip()
    records = {}
    for club in range(CLUBS + 1):
        small = [rng.choice((0, 1, 9, 10, 37, 99, 100, rng.randrange(256))) for _ in range(8)]
        words = [rng.choice((0, 9, 10, 99, 100, 999, 1000, 10000, rng.randrange(65536))) for _ in range(2)]
        if values == 'zero':
            small, words = [0] * 8, [0, 0]
        if values == 'top':
            small, words = [255] * 8, [65535, 65535]
        records[club] = bytes(small) + struct.pack('<HH', *words)
    return {'order': order, 'levels': levels, 'names': labels, 'records': records, 'leagues': list(leagues or LEAGUES),
            'manager': manager, 'clubs_of': {1: own, 2: second}}


def memory(oracle, world):
    """The data segment and the far regions that hold the world, as `4743` finds them."""
    ds = bytearray(oracle.LISTING.data_bytes(0, 0x10000))
    for _, (at, seg) in oracle.REGIONS.items():
        ds[at:at + 4] = struct.pack('<HH', 0, seg)
    ds[0xD7C6:0xD7CA] = struct.pack('<HH', BEFORE, oracle.REGIONS['table'][1])
    reg = {name: bytearray(oracle.SIZE) for name in oracle.REGIONS}
    # the message row, as `runs/T629/states.py` sets it: the video pointer, its cell (row 25), 80 columns, 25 rows
    ds[0xDE1E:0xDE22] = struct.pack('<HH', 0, oracle.REGIONS['screen'][1])
    ds[0xDE82:0xDE84] = struct.pack('<H', 24 * 80 + 1)
    ds[0xE0DC:0xE0DE] = struct.pack('<H', 80)
    ds[0xF872:0xF874] = struct.pack('<H', 25)
    for place, club in enumerate(world['order'], start=1):
        ds[0xD7D5 + place] = club
    for k, text in enumerate(world['leagues']):
        ds[0xDCE6 + 16 * k:0xDCE6 + 16 * k + 1 + len(text)] = bytes([len(text)]) + text.encode('cp437')
    reg['game'][4] = world['manager']
    for who, club in world['clubs_of'].items():
        ds[0xDCB9 + who] = club
    for club in range(1, CLUBS + 1):
        reg['clubs'][62 * (club - 1) + 0x37] = world['levels'][club]
        text = world['names'][club].encode('cp437')
        reg['clubnames'][16 * (club - 1):16 * (club - 1) + 1 + len(text)] = bytes([len(text)]) + text
    for club, record in world['records'].items():
        at = BEFORE + 12 * club - 12
        reg['table'][at:at + 12] = record
    return bytes(ds), {name: bytes(data) for name, data in reg.items()}


RETURN, ESC, TAB, SPACE, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, INS, DEL, BKSP, PRINT = (
    2, 1, 4, 0x20, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 0xCD)
MIDDLE = {'own': 40}                                    # the manager's club is in the third league: page 3
ONE_KEY = {'Return': RETURN, 'Down': DOWN, 'Right': RIGHT, 'PgDn': PGDN, 'Up': UP, 'Left': LEFT, 'PgUp': PGUP,
           'Del': DEL, 'Backspace': BKSP, 'Home': HOME, 'End': END, 'Insert': INS, 'Esc': ESC, 'Tab': TAB,
           'Space': SPACE, 'a letter': ord('x')}

# name -> (world arguments, the flag of 4743: 1 the table is browsed (the menu), 0 one look (the week's results), keys)
STATES = {
    'the second league': ({}, 1, []),
    'the first league': ({'own': 3}, 1, []),
    'the third league': (MIDDLE, 1, []),
    'the fourth league': ({'own': 50}, 1, []),
    'the fifth league': ({'own': 77}, 1, []),
    'no club': ({'own': 0}, 1, []),
    'two managers in one league, the second looking': ({'manager': 2, 'own': 20, 'second': 25}, 1, []),
    'two managers in two leagues, the second looking': ({'manager': 2, 'own': 3, 'second': 70}, 1, []),
    'two managers, the second without a club': ({'manager': 2, 'own': 20, 'second': 0}, 1, []),
    'every number 0': ({'values': 'zero', 'names': 'short'}, 1, []),
    'every number at its top, names of 15 letters': ({'values': 'top', 'names': 'long'}, 1, []),
    'clubs of several leagues on one page': ({'mixed': True, 'seed': 5}, 1, []),
    'places without a club': ({'empty': (19, 32)}, 1, []),
    'one look': ({}, 0, []),
    **{f'key {name}': (MIDDLE, 1, [key]) for name, key in ONE_KEY.items()},
    'down past the last page': ({'own': 77}, 1, [DOWN, DOWN, UP]),
    'up past the first page': ({'own': 3}, 1, [UP, UP, DOWN]),
    'all five pages': ({'own': 3}, 1, [RETURN, RETURN, RETURN, RETURN, RETURN, ESC]),
    **{f'one look, key {name}': (MIDDLE, 0, [ONE_KEY[name]]) for name in ('Return', 'Down', 'Up', 'Insert', 'Esc', 'a letter', 'End')},
    'print, another key, n': (MIDDLE, 1, [PRINT, ord('x'), ord('n'), DOWN]),
    'print, N': (MIDDLE, 1, [PRINT, ord('N')]),
    'print, Esc at the question': (MIDDLE, 1, [PRINT, ESC]),
    'print, y': (MIDDLE, 1, [PRINT, ord('y'), DOWN]),
    'print, Y': (MIDDLE, 1, [PRINT, ord('Y')]),
    'one look, print, n': (MIDDLE, 0, [PRINT, ord('n')]),
    'one look, print, y, then Return': (MIDDLE, 0, [PRINT, ord('y'), RETURN]),
}
