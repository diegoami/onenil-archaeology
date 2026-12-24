"""T684 (F679): the made-up season the statistics and history screens are drawn in, on T649's (`runs/T649/states.py`): 176 clubs named by their number, five
divisions of sixteen (clubs 1 ... 80) with eleven players each named by their number, a league table, goals, club history records and a transfer log made up here."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t684_t649_states', ROOT / 'runs/T649/states.py')
T649 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T649)

DIVISIONS, CLUBS_OF, SQUAD, CLUB_RECORD = 5, 16, 11, 0x3E
PLAYERS = DIVISIONS * CLUBS_OF * SQUAD


def pid(club, place):
    """The id of the player at `place` (0 ... 10) of `club` (1 ... 80)."""
    return 1 + (club - 1) * SQUAD + place


def entry(n, club, *, sold=False, age=24, position=6, fee=1250000, games=30, goals=7, season=1, week=9):
    """One line of the transfer log: the player `n`, the other club, whether the human sold, age, position, fee, the two counters, the season and the week."""
    return struct.pack('<BHBBBBIHHHB', ord('A') + n % 26, n, int(sold), club, age, position, fee, games, goals, season, week)


def log(count):
    """`count` entries, the newest first: bought and sold by turns, keepers among them."""
    return [entry(1 + 7 * i % PLAYERS, 1 + (13 * i + 2) % 80, sold=bool(i % 2), age=17 + i % 18, position=0 if i % 5 == 0 else 1 + i % 13,
                  fee=0 if i % 11 == 10 else 25000 * (1 + i * i % 90), games=3 * i % 200, goals=i % 40, season=1 + i // 20, week=1 + i % 50) for i in range(count)]


def world(oracle, *, week=20, played=10, manager=3, entries=0, records=True):
    """`week` the game week's byte; `played` league games behind the table, the goals and the scorers (0: none); `manager` the human's club (0: none); `entries` the
    transfer log (a count: `log(count)`; or one `[player, club, age]` a line); `records` whether the clubs' history records hold anything."""
    ds, regions = T649.world(oracle, week=week)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    for name in ('history', 'league', 'initials', 'finance', 'p8', 'p15', 'names', 'offsets'):
        regions[name] = bytearray(oracle.SIZE)
    clubs = regions['clubs']
    at = 0
    for n in range(1, PLAYERS + 1):
        label = f'PLAYER {n:03d}'.encode()
        regions['offsets'][2 * n:2 * n + 4] = struct.pack('<HH', at, at + len(label))
        regions['names'][at:at + len(label)] = label
        regions['initials'][n] = ord('A') + n % 26
        at += len(label)
    for d in range(DIVISIONS):
        name = f'DIVISION {d + 1}'.encode()
        ds[0xDCE6 + 16 * d:0xDCE6 + 16 * d + len(name) + 1] = bytes([len(name)]) + name
        for place in range(CLUBS_OF):
            club = 1 + d * CLUBS_OF + place
            ds[0xD7D5 + club] = club
            record = CLUB_RECORD * (club - 1)
            clubs[record + 0x37], clubs[record + 0x33] = d, club
            for k in range(20):
                clubs[record + 2 * k:record + 2 * k + 2] = struct.pack('<H', pid(club, k) if k < SQUAD else 0)
            clubs[record + 0x32] = SQUAD
            for k in range(SQUAD):
                n = pid(club, k)
                regions['p8'][8 * n:8 * n + 8] = bytes([club, 20 + n % 12, 100, 100 + n % 150, 100, 8, 0 if k == 0 else 1 + k, 0 if k == 0 else 1 + k])
                regions['p15'][15 * n + 4] = played
                regions['p15'][15 * n + 5] = (n * 7 % 23) * played // 30 if k else 0
                regions['p15'][15 * n + 8] = 30
            won, lost = (club * 5) % (played + 1), (club * 3) % (played + 1)
            goals_for, goals_against = (club * 11) % (3 * played + 1), (club * 7) % (3 * played + 1)
            regions['league'][12 * (club - 1):12 * club] = struct.pack('<BBBBBBBBHH', played, played - won, won - won // 3, won // 3, 0, 0, lost // 3, lost - lost // 3,
                                                                       goals_for, goals_against)
            if records:
                h = 46 * (club - 1)
                for k in range(5):
                    regions['history'][h + k] = (club + k) % 4
    for place in range(DIVISIONS * CLUBS_OF + 1, 177):
        ds[0xD7D5 + place] = place
        clubs[CLUB_RECORD * (place - 1) + 0x37] = DIVISIONS
    lines = log(entries) if isinstance(entries, int) else [entry(n, club, age=age) for n, club, age in entries]
    for i, line in enumerate(lines, start=1):
        regions['finance'][18 * i:18 * i + 18] = line
    ds[0xDCBA] = manager
    ds[0xDCDA:0xDCDC] = struct.pack('<H', 1995)
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


ESC, RETURN, UP, DOWN, LEFT, RIGHT, KEY_HOME, END, PGUP, PGDN = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12
STATISTICS = '01EF:1D7A'
HISTORY = '0006:0F7B'
EARLY, LATE = {'week': 9, 'played': 3}, {'week': 50, 'played': 30}

MANAGER = 36          # a club of the third division
LATE['manager'] = EARLY['manager'] = MANAGER

SCREENS = {
    'statistics': (STATISTICS, [], False, {
        'late in a season, every division': ({**LATE}, [RETURN] * 5 + [UP, ESC]),
        'the first week it opens': ({**EARLY}, [ESC]),
        'the other keys': ({**LATE}, [KEY_HOME, END, PGUP, PGDN, LEFT, RIGHT, 14, 15, ESC]),
        'nothing played': ({'week': 9, 'played': 0}, [ESC]),
        'no club': ({**LATE, 'manager': 0}, [ESC]),
    }),
    'statistics-locked': (STATISTICS, [], False, {
        'before league match 4': ({'week': 8, 'played': 3}, [ESC]),
    }),
    'history': (HISTORY, [], True, {
        'no entries': ({**EARLY, 'entries': 0}, [ESC]),
        'three entries': ({**EARLY, 'entries': 3}, [DOWN, ESC]),
        'ages 14 and 15': ({**EARLY, 'entries': [[1, 2, 14], [2, 3, 15], [3, 4, 16]]}, [ESC]),
        'forty entries: the keys': ({**LATE, 'entries': 40}, [DOWN, DOWN, UP, PGDN, PGDN, PGUP, END, KEY_HOME, ESC]),
        'no club': ({**LATE, 'manager': 0, 'entries': 9}, [ESC]),
    }),
    'team-histories': (HISTORY, [], True, {
        'the list, then the page: its keys': ({**LATE, 'entries': 9}, [RETURN, DOWN, UP, PGDN, PGUP, RIGHT, LEFT, END, KEY_HOME, RETURN, ESC]),
        'no records yet': ({**EARLY, 'records': False}, [RETURN, ESC]),
        'no club': ({**LATE, 'manager': 0}, [RETURN, ESC]),
    }),
}
