"""T687 (F682): a made-up world for the staff browser, the club browser with the job application, and Game configuration, on T629's (`runs/T629/states.py`).

176 clubs named by their number, club i at place i and rank i. Staff are numbers: the manager of club c is 800 + c, the free staff of a role are the 200 ids from its pool
base (assistants 201, physios 401, scouts 601), and some clubs employ one. The human manager is entry 1000 - the game record's word +5."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t687_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

CLUBS, RECORD = 176, 0x3E
HUMAN_ID = 999
POOL = {1: 200, 2: 400, 3: 600}          # the words DS:027E + 2 role of the program's own data
# the clubs that employ one of a role: (role, club, staff id, level)
EMPLOYED = ((1, 2, 20, 40), (1, 3, 21, 64), (1, 40, 22, 170), (2, 3, 23, 80), (2, 5, 24, 16), (3, 7, 25, 120), (1, 90, 26, 8))


def pstr(text):
    return bytes([len(text)]) + text


def world(oracle, *, club=3, free=200, employed=True, manager_level=64, club_managers=(), place36=(), flags=(0, 0, 0, 0, 0), cursor=1, viewer=0, previous=()):
    """`club` the human manager's club (0: none); `free` how many staff of each role's pool are free; `employed` whether clubs employ staff; `manager_level` the human
    manager's level; `club_managers` (club, level) pairs; `place36` (club, byte +0x36) pairs, else 10; `flags` the game record's bytes +F2h ... +F6h; `cursor` the byte
    `DS:0020`; `viewer` the byte `DS:8606`; `previous` (staff id, club) pairs."""
    ds, regions = T629.world(oracle)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    regions['country'], regions['initial'] = bytearray(oracle.SIZE), bytearray(oracle.SIZE)
    clubs, staff, names = regions['clubs'], regions['staff'], regions['managers']
    levels = dict(club_managers)
    places = dict(place36)

    def person(ident, team, level, role, name):
        staff[4 * ident:4 * ident + 4] = bytes([team, 0, level, role])
        names[11 * ident:11 * ident + len(name) + 1] = pstr(name)
        regions['country'][ident] = 1 + ident % 20
        regions['initial'][ident] = ord('A') + ident % 26

    for c in range(1, CLUBS + 1):
        name = f'CLUB {c:03d}'.encode()
        regions['clubnames'][16 * (c - 1):16 * (c - 1) + len(name) + 1] = pstr(name)
        at = RECORD * (c - 1)
        clubs[at:at + RECORD] = bytes(RECORD)
        clubs[at + 0x33], clubs[at + 0x36], clubs[at + 0x37] = c, places.get(c, 10), (c - 1) // 16 if c <= 80 else 5
        clubs[at + 0x28:at + 0x2A] = struct.pack('<H', 800 + c)
        person(800 + c, c, levels.get(c, 32), 0, f'BOSS{c:03d}'.encode())
        ds[0xD7D5 + c] = c
    for role, base in POOL.items():
        for k in range(1, 201):
            # a staff past the free ones has a team but no club names it: the browser lists it in neither way
            person(base + k, 0 if k <= free else 176, 8 + 8 * (k % 20), role, f'FREE{base + k}'.encode())
    if employed:
        for role, c, ident, level in EMPLOYED:
            person(ident, c, level, role, f'STAFF{ident:02d}'.encode())
            clubs[RECORD * (c - 1) + 0x28 + 2 * role:RECORD * (c - 1) + 0x2A + 2 * role] = struct.pack('<H', ident)
    for ident, team in previous:
        staff[4 * ident + 1] = team
    person(HUMAN_ID, club, manager_level, 0, b'TESTER')
    if club:
        clubs[RECORD * (club - 1) + 0x28:RECORD * (club - 1) + 0x2A] = struct.pack('<H', HUMAN_ID)
    game = regions['game']
    game[0], game[1], game[3], game[4] = 5, 1, 1, 1
    game[5:7] = struct.pack('<H', HUMAN_ID)
    game[0xF2:0xF7] = bytes(flags)
    ds[0xDCBA], ds[0xDCBB], ds[0x8606], ds[0x20] = club, 0, viewer, cursor
    ds[0xDCDA:0xDCDC] = struct.pack('<H', 1995)
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


# the keys, as the browser's codes (`DS:A33F`)
ESC, RETURN, UP, DOWN, LEFT, RIGHT, KEY_HOME, END, PGUP, PGDN, INS, DEL = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14
Y, N = ord('y'), ord('n')

STAFF, BROWSER, CONFIG = '01EF:3524', '0006:07A1', '0006:10BF'


def down(n):
    return [DOWN] * n


SCREENS = {
    # the assistants' list: the employed in their clubs' rank order (rows 1 to 3: clubs 2, 3, 40, then 90), then the free
    'staff': (STAFF, [], False, {
        'opened': ({}, [ESC]),
        'the cursor down and up': ({}, [DOWN, DOWN, DOWN, DOWN, UP, ESC]),
        'the next role, round to the first, and the previous': ({}, [INS, INS, INS, DEL, ESC]),
        'hire a free one: the question, no': ({}, down(5) + [RETURN, N, ESC]),
        'hire a free one: yes': ({}, down(5) + [RETURN, Y, ESC]),
        'hire from a smaller club: the question, no': ({}, down(2) + [RETURN, N, ESC]),
        'refused by one of a bigger club': ({}, [RETURN, RETURN, ESC]),
        'sack your own: the question, no': ({}, [DOWN, RETURN, N, ESC]),
        'sack your own: yes': ({}, [DOWN, RETURN, Y, ESC]),
        'refused, he left you before': ({'previous': ((203, 3),)}, down(6) + [RETURN, RETURN, ESC]),
    }),
    # fewer than twenty: three free of each role and no club employs one
    'staff-short': (STAFF, [], False, {
        'three in the list': ({'free': 3, 'employed': False}, [DOWN, DOWN, DOWN, DOWN, UP, ESC]),
    }),
    'other-teams': (BROWSER, [5], False, {
        'opened on the human club\'s page': ({'club': 3}, [ESC]),
        'rows, pages, divisions': ({}, [DOWN, DOWN, UP, RIGHT, DOWN, LEFT, END, KEY_HOME, ESC]),
        'Return on your own club': ({}, [RETURN, ESC]),
        'the job refused': ({'manager_level': 16}, [DOWN] * 4 + [RETURN, RETURN, ESC]),
        'the job offered, no': ({'manager_level': 64}, [DOWN] * 4 + [RETURN, N, ESC]),
        'the job taken': ({'manager_level': 64}, [DOWN] * 4 + [RETURN, Y]),
    }),
    'other-teams-viewer': (BROWSER, [5], False, {
        'the viewer: no job row, Return does nothing': ({'viewer': 1, 'manager_level': 64}, [DOWN] * 4 + [RETURN, ESC]),
    }),
    'configuration': (CONFIG, [], True, {
        'each row ticked and cleared': ({}, [RETURN, DOWN] * 5 + [UP] * 5 + [RETURN, DOWN] * 5 + [ESC]),
        'Return on the last row ends': ({'cursor': 6}, [RETURN]),
    }),
    'configuration-other-bytes': (CONFIG, [], True, {
        'flags that are neither 0 nor 1': ({'flags': (2, 255, 1, 0, 7), 'cursor': 3}, [RETURN, UP, RETURN, DOWN, DOWN, DOWN, DOWN, UP, ESC]),
    }),
}
