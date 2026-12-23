"""T650 (F645): the made-up histories the season-end screens are drawn from.

No name or byte of the original's data files is used: clubs, divisions, seasons and the manager are made up here."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t650_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)


CLUBS = 40
DIVISIONS = (b'DIVISION A', b'DIVISION B', b'DIVISION C', b'DIVISION D', b'DIVISION E')
MOST = 30                                   # the records of the history block (F241 item 1)
LENGTH = 0x3B


def club_name(club):
    """Made up; every fourth one is short and ends in dashes, as a name can."""
    return f'CLUB {club:02d}'.encode() + (b'----' if club % 4 == 0 else b'')


def season(n, count, *, own=None, unplayed=False):
    """The record of the cursor `n` of `count` (1 is the newest). The layout is F246's: the cups' finalists at
    `2k + j - 6` (k = 3 ... 8, j = 0 the runner-up, 1 the winner) with their colours 12 bytes on, the champions of five
    divisions from 18h, the year word at 27h, and from 29h nine bytes for each of the two managers."""
    rec = bytearray(LENGTH)
    for k in (3, 4, 6, 7, 8):
        for j in (0, 1):
            rec[2 * k + j - 6] = 0 if unplayed else 1 + (3 * k + j + n) % CLUBS
            rec[2 * k + j + 6] = 12 + (k + j) % 4
    for d in range(5):
        for place in range(3):
            rec[0x18 + 3 * d + place] = 1 + (7 * d + 3 * place + n) % CLUBS
    rec[0x27:0x29] = struct.pack('<H', 1998 + count - n)
    for manager, entry in (own or {1: {}}).items():
        level, place = entry.get('level', 1), entry.get('place', 1 + n % 16)
        club = entry.get('club', 1 + (n + 9) % CLUBS)
        at = 0x20 + 9 * manager
        rec[at:at + 9] = bytes(9)
        rec[at], rec[at + 1], rec[at + 2] = level, place, club
        for k, value in entry.get('rounds', {3: 1 + n % 4, 4: 2}).items():
            rec[at + k] = value
        if 'wins' in entry:                  # the own club under `Winner` of these cups
            for k in entry['wins']:
                rec[2 * k + 1 - 6] = club
    return rec


def world(oracle, *, seasons=0, manager=1, own=None, unplayed=False, records=None):
    """`seasons` past seasons stored; `own` the managers' blocks of the newest record; `records` {cursor: keywords of
    `season`} for particular records."""
    ds, regions = T629.world(oracle)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    for club in range(1, CLUBS + 1):
        name = club_name(club)
        regions['clubnames'][16 * (club - 1):16 * (club - 1) + len(name) + 1] = bytes([len(name)]) + name
    for d, name in enumerate(DIVISIONS):
        ds[0xDCE6 + 16 * d:0xDCE6 + 16 * d + len(name) + 1] = bytes([len(name)]) + name
    ds[0xD731:0xD731 + 10] = bytes([9]) + b'SAVE1.1-0'
    regions['game'][4] = manager
    for n in range(1, seasons + 1):
        kw = dict((records or {}).get(n, {}))
        kw.setdefault('own', own)
        kw.setdefault('unplayed', unplayed)
        regions['history'][LENGTH * (n - 1):LENGTH * n] = season(n, seasons, **kw)
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


# Keys (the queue's codes, F241): 1 Esc, 2 Return; a letter is its character.
# Up 5 and Left 7 to a newer season, Down 6 and Right 8 to an older one, Home 9 and PageUp 0Bh, End 0Ah and PageDown 0Ch
ESC, RETURN, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12
Y, N, SMALL_Y, SMALL_N = (ord(c) for c in 'YNyn')

# the week-58 question `01EF:4E83`: `232A:06E5` with the string at `01EF:4CB6`, a far pointer pushed segment first
QUESTION = ('232A:06E5', [0x01EF, 0x4CB6], False, {
    'yes': ({}, [Y]),
    'yes, small': ({}, [SMALL_Y]),
    'no': ({}, [N]),
    'no, small': ({}, [SMALL_N]),
    'Escape is no': ({}, [ESC]),
    'other keys are not answers': ({}, [RETURN, ord('X'), ord(' '), N]),
})
# the list of past seasons `0006:1A67` (a near routine without arguments)
LIST = ('0006:1A67', [], True, {
    'no past season': ({'seasons': 0}, [RETURN]),
    'no past season, Escape': ({'seasons': 0}, [ESC]),
    'one season': ({'seasons': 1}, [UP, DOWN, HOME, END, ESC]),
    'three seasons, the keys': ({'seasons': 3}, [DOWN, DOWN, DOWN, UP, END, HOME, RIGHT, LEFT, PGDN, PGUP, ord('X'),
                                                  ord(' '), ESC]),
    'thirty seasons, the ends': ({'seasons': MOST}, [END, DOWN, HOME, UP, PGDN, ESC]),
    'full seasonal info': ({'seasons': 3}, [RETURN, DOWN, DOWN, RETURN, ESC]),
})
# one page each: what a record can show
PAGES = ('0006:1A67', [], True, {
    'the own club wins the League Cup and the FA Cup': (
        {'seasons': 1, 'own': {1: {'level': 0, 'place': 1, 'club': 7, 'rounds': {3: 6, 4: 6}, 'wins': (3, 4)}}}, [ESC]),
    'the own club runner-up, each round of Europe': (
        {'seasons': 1, 'own': {1: {'level': 0, 'place': 2, 'club': 8, 'rounds': {3: 6, 4: 1, 6: 5, 7: 9, 8: 7}}}},
         [ESC]),
    'the own club wins the three European cups': (
        {'seasons': 1, 'own': {1: {'level': 0, 'club': 9, 'rounds': {6: 7, 7: 9, 8: 9}, 'wins': (6, 7, 8)}}}, [ESC]),
    'round 1 to 3 and the quarter final, the fourth division': (
        {'seasons': 1, 'own': {1: {'level': 4, 'place': 16, 'club': 12, 'rounds': {3: 1, 4: 2, 6: 1, 7: 3, 8: 5}}}},
         [ESC]),
    'the second manager': (
        {'seasons': 1, 'manager': 2,
         'own': {1: {'club': 3, 'rounds': {3: 1}}, 2: {'level': 2, 'place': 5, 'club': 20, 'rounds': {4: 4}}}}, [ESC]),
    'no club of the manager: no own block': ({'seasons': 1, 'own': {1: {'club': 0}}}, [ESC]),
    'no cup played': ({'seasons': 1, 'unplayed': True, 'own': {1: {'rounds': {}}}}, [ESC]),
})
# the viewer's notice when the season's file is not there (`0006:1514-1519`): `232A:0098` with the flag 1 and the
# string at `0006:14B7`, pushed flag first, then the far pointer
MISSING = ('232A:0098', [1, 0x0006, 0x14B7], False, {'any key': ({}, [ord(' ')]), 'Escape too': ({}, [ESC])})
SCREENS = {'question': QUESTION, 'list': LIST, 'pages': PAGES, 'missing': MISSING}
