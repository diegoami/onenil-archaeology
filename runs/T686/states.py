"""T686 (F681): the made-up market: 176 clubs; the first sixty-four have six players each, named by their number, in levels 0 to 3 (the byte `+37h`) by sixteens; the
human's club is of level 1. Nothing comes from the original's files."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t686_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

HUMAN, MANAGER, CLUB, SQUAD, FILLED = 20, 1, 62, 6, 64
CONDITIONS = 0x83 + 37 * MANAGER            # the manager's conditions record in the game state (F210)
EVERY = list(range(28)) + list(range(29, 37))          # every flag but the search's own (K[28])


def pid(club, place):
    return 1 + (club - 1) * SQUAD + place


def world(oracle, *, listed='both', scout=True, flags=(), employed=True):
    """`listed`: which halves of the market hold players ('both', 'first level only', 'none'); `flags`: the places of the conditions record that are set;
    `scout`: the club has one; `employed`: the manager has a club."""
    ds, regions = T629.world(oracle)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    for name in ('p8', 'p15', 'names', 'offsets', 'clubs', 'clubnames', 'nation', 'country', 'initials'):
        regions[name] = bytearray(oracle.SIZE)
    clubs, at = regions['clubs'], 0
    for place in range(1, 177):
        ds[0xD7D5 + place] = place
        clubs[CLUB * (place - 1) + 0x37] = (place - 1) // 16 if place <= FILLED else 6
    for club in range(1, FILLED + 1):
        record = CLUB * (club - 1)
        name = f'CLUB {club:03d}'.encode()
        regions['clubnames'][16 * (club - 1):16 * (club - 1) + len(name) + 1] = bytes([len(name)]) + name
        clubs[record + 0x32], clubs[record + 0x33] = SQUAD, 50
        level = (club - 1) // 16
        for k in range(SQUAD):
            n = pid(club, k)
            clubs[record + 2 * k:record + 2 * k + 2] = struct.pack('<H', n)
            label = f'PLAYER {n:03d}'.encode()
            regions['offsets'][2 * n:2 * n + 4] = struct.pack('<HH', at, at + len(label))
            regions['names'][at:at + len(label)] = label
            at += len(label)
            regions['initials'][n] = ord('A') + n % 26
            regions['nation'][n] = 9 if n % 3 else 1
            regions['p8'][8 * n:8 * n + 8] = bytes([club, 17 + n * 5 % 19, 100 + n % 60, 60 + n % 100, 70 + n % 130, n % 16, (n * 5) % 14, (n * 5) % 14])
            row = bytearray(15)
            row[6], row[7], row[8], row[9], row[0x0C] = 10 + n % 12, 6 + n % 8, 20, 60 + n % 100, 20
            # on the market: every third player of the levels 2 to 4 (one of them under 18 now and then), and in the first level only two
            on = (level and n % 3 == 0) or (not level and n % 41 == 0)
            if listed == 'none' or (listed == 'first level only' and level):
                on = False
            row[0x0D] = 2 if on else 0
            regions['p15'][15 * n:15 * n + 15] = row
    home = CLUB * (HUMAN - 1)
    clubs[home + 0x2E:home + 0x30] = struct.pack('<H', 1 if scout else 0)
    ds[0xDCB9 + MANAGER], ds[0xDCBA] = (HUMAN if employed else 0), (HUMAN if employed else 0)
    ds[0xDCD8] = 9
    regions['game'][4] = MANAGER
    for k in flags:
        regions['game'][CONDITIONS + k] = 1
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


ESC, RETURN, UP, DOWN, LEFT, RIGHT, KEY_HOME, END, PGUP, PGDN, INS = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13
MARKET, SCOUT = '01EF:0EA4', '01EF:1569'

TABLES = {
    'market': (MARKET, {
        'three pages: the list and its keys': ({}, [DOWN, PGDN, PGDN, PGUP, END, KEY_HOME, UP, INS, INS, RIGHT, LEFT, ESC]),
        'a half with nobody': ({'listed': 'first level only'}, [RETURN, DOWN, RIGHT, ESC]),
    }),
    'conditions': (SCOUT, {
        'as it opens: the cursor and a mark': ({}, [DOWN, RETURN, RIGHT, LEFT, UP, UP, KEY_HOME, END, ESC]),
        'a pair cannot be left off': ({}, [KEY_HOME, LEFT, RETURN, RETURN, ESC]),
    }),
    'found': (SCOUT, {
        'every condition set: the list': ({'flags': EVERY}, [RETURN, DOWN, PGDN, PGDN, INS, ESC, ESC]),
        'nobody fits': ({}, [RETURN, ESC, ESC]),
        'no scout': ({'scout': False}, [ESC]),
    }),
}
SCREENS = {name: (routine, [], False, table) for name, (routine, table) in TABLES.items()}          # T649's form
