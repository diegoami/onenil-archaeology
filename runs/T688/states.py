"""T688 (F683): the squad behind Space in the club browser, on T629's made-up world (`runs/T629/states.py`): its two squads of invented players in clubs 3 (the
human manager's) and 5, 176 clubs named by their number, club i at place and rank i."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t688_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

CLUBS, RECORD = 176, 0x3E
HUMAN, OTHER = T629.HUMAN, T629.OTHER


def pstr(text):
    return bytes([len(text)]) + text


def world(oracle, *, manager=HUMAN, squad=16, gaps=(), view=1, row=1, viewer=0, seller=None):
    """`manager` the human manager's club (0: a new game, none yet); `squad` the players of clubs 3 and 5; `gaps` the slots of club 5 emptied; `view` the byte
    `DS:9A2A`; `row` the word `DS:037E`; `viewer` the byte `DS:8606`; `seller` the squad size the
    other club's record states (below the minimum of its level, 19 here, a player `doesn't want to join`)."""
    ds, regions = T629.world(oracle, squad=squad, seller=seller)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    clubs, names = regions['clubs'], regions['clubnames']
    for c in range(1, CLUBS + 1):
        name = f'CLUB {c:03d}'.encode()
        names[16 * (c - 1):16 * (c - 1) + len(name) + 1] = pstr(name)
        at = RECORD * (c - 1)
        clubs[at + 0x33], clubs[at + 0x36], clubs[at + 0x37] = c, 10, (c - 1) // 16 if c <= 80 else 5
        ds[0xD7D5 + c] = c
    for slot in gaps:
        clubs[RECORD * (OTHER - 1) + 2 * (slot - 1):RECORD * (OTHER - 1) + 2 * slot] = bytes(2)
        clubs[RECORD * (OTHER - 1) + 0x32] -= 1
    game = regions['game']
    game[0], game[1], game[3], game[4] = 5, 1, 1, 1
    ds[0xDCB9 + 1] = manager
    ds[0xDCBA], ds[0xDCBB], ds[0x8606], ds[0x9A2A] = manager, 0, viewer, view
    ds[0x037E:0x0380] = struct.pack('<H', row)
    ds[0xDCDA:0xDCDC] = struct.pack('<H', 1995)
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


# the keys, as the browser's codes (`DS:A33F`)
ESC, RETURN, SPACE, UP, DOWN, LEFT, RIGHT, KEY_HOME, END, PGUP, PGDN, INS = 1, 2, 0x20, 5, 6, 7, 8, 9, 10, 11, 12, 13
BROWSER = '0006:07A1'

# with a manager the browser starts on his club and two Downs reach club 5; in the new game (no club yet) it starts at club 17 and four Downs reach club 21.
TO_OTHER, TO_OWN, NEW_DOWN = [DOWN, DOWN, SPACE], [SPACE], [DOWN] * 4 + [SPACE]
ROWS = [DOWN, DOWN, UP, END, DOWN, KEY_HOME, UP, PGDN, PGDN, PGUP, LEFT, RIGHT]

SCREENS = {
    'other-club': (BROWSER, [5], False, {
        'opened, and back': ({}, TO_OTHER + [ESC, ESC]),
        'the cursor': ({}, TO_OTHER + ROWS + [ESC, ESC]),
        'the other page of the panel, kept after leaving': ({}, TO_OTHER + [INS, DOWN, ESC, SPACE, INS, ESC, ESC]),
        'Return on a player: the bid screen, and back': ({'seller': 19}, TO_OTHER + [DOWN, RETURN, ESC, ESC, ESC]),
        'Return on a player of a short squad: refused': ({}, TO_OTHER + [DOWN, RETURN, ESC, ESC, ESC]),
    }),
    'own-club': (BROWSER, [5], False, {
        'opened': ({}, TO_OWN + [DOWN, INS, ESC, ESC]),
        'Return on a player draws the squad again': ({}, TO_OWN + [DOWN, RETURN, ESC, ESC]),
    }),
    'new-game': (BROWSER, [0], False, {
        'opened': ({'manager': 0}, NEW_DOWN + [DOWN, INS, ESC, ESC]),
        'Return on a player goes back to the browser': ({'manager': 0}, NEW_DOWN + [DOWN, RETURN, ESC]),
    }),
    # the odd state: three players in a squad of twenty slots, the second slot empty
    'few-players': (BROWSER, [5], False, {
        'the empty rows, Return on one': ({'squad': 4, 'gaps': (2,)}, TO_OTHER + [DOWN, RETURN, DOWN, END, RETURN, INS, KEY_HOME, ESC, ESC]),
    }),
}
