"""T649 (F644): the made-up season the cup screens are drawn in.

No name or byte of the original's data files is used: 176 clubs named by their number, a calendar, scores and group
tables made up here. The other data is what the listings' data segment holds."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t649_t629_states', ROOT / 'runs/T629/states.py')
T629 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T629)

CLUBS = 176
LEAGUE_CUP, FA_CUP, EUROPEAN, CUP_WINNERS, UEFA = 3, 4, 6, 7, 8          # the kind byte of a calendar entry
# the venue byte: the low nibble is the venue (F197: home 1, away 0, a neutral ground 2), the high nibble the state
# (1 drawn, 2 and above played, 8 marked with the tick)
AWAY, HOME, NEUTRAL = 0, 1, 2
DRAWN, PLAYED, TICK = 0x10, 0x20, 0x80


def order(k):
    """The club at position k (1 ... 176) of `DS:D7D5`: a fixed shuffle, so the screens' order is not the numbers'."""
    return 1 + (k * 37) % CLUBS


def pairs(count, skip=0):
    """`count` ties (home club, away club) of different clubs: the home clubs in the order of the table."""
    homes = [order(k) for k in range(1 + skip, 1 + skip + count)]
    aways = [order(k) for k in range(1 + skip + count, 1 + skip + 2 * count)]
    assert len(set(homes + aways)) == 2 * count
    return list(zip(homes, aways))


def tie(kind, week, home, away, second=0, *, score=None, back=None, neutral=False, mark=0):
    """One tie: (kind, week, home club, away club, week of the second leg or 0, the first leg's score (home, away),
    the second leg's (its home club is the away club), a neutral ground, the club marked through (1 home, 2 away))."""
    return (kind, week, home, away, second, score, back, neutral, mark)


def ties(kind, week, count, second=0, *, skip=0, played=0, both=0):
    """`count` ties; the first `played` have a first leg's score, the first `both` a second leg's and a winner."""
    out = []
    for i, (home, away) in enumerate(pairs(count, skip)):
        score = (i % 4, (i // 2) % 3) if i < played else None
        back = ((i + 1) % 3, (i % 2)) if second and i < both else None
        out.append(tie(kind, week, home, away, second, score=score, back=back,
                       mark=(1 + i % 2) if i < (both if second else played) else 0))
    return out


def world(oracle, *, week=0, matches=(), groups=None, draw=0):
    """`week` the game week; `matches` the ties of the calendar; `groups` the European Cup's two groups (eight clubs and
    their tables); `draw` the byte `DS:02D6`."""
    ds, regions = T629.world(oracle)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    cal = bytearray(oracle.CALENDAR_SIZE)

    def entry(club, at, kind, opponent, venue):
        cal[174 * (club - 1) + 3 * (at - 1):174 * (club - 1) + 3 * at] = bytes([kind, opponent, venue])

    def score(club, at, goals):
        regions['scores'][0x3A * club + at - 0x3B] = goals[0] + 16 * goals[1]

    def state(goals, marked):
        return TICK if marked else PLAYED if goals is not None else DRAWN

    for kind, at, home, away, second, first, back, neutral, mark in matches:
        # the tie is marked on the match that decides it: the second leg when there is one
        entry(home, at, kind, away, state(first, mark == 1 and not second) | (NEUTRAL if neutral else HOME))
        entry(away, at, kind, home, state(first, mark == 2 and not second) | (NEUTRAL if neutral else AWAY))
        if first is not None:
            score(home, at, first)
            score(away, at, first)
        if second:
            entry(away, second, kind, home, state(back, mark == 2) | HOME)
            entry(home, second, kind, away, state(back, mark == 1) | AWAY)
            if back is not None:
                score(away, second, back)
                score(home, second, back)
    regions['cal'] = cal
    for club in range(1, CLUBS + 1):
        name = f'CLUB {club:03d}'.encode()
        regions['clubnames'][16 * (club - 1):16 * (club - 1) + len(name) + 1] = bytes([len(name)]) + name
    for k in range(1, CLUBS + 1):
        ds[0xD7D5 + k] = order(k)
    ds[0x02D6] = draw
    if groups:
        for k, club in enumerate(groups, 1):                # DS:DCA6 ...: the clubs of group A, then of group B
            ds[0xDCA5 + k] = club
            ds[0xDCAD + k] = k                              # the table's order
            p, w, d = 6, 6 - (k - 1) % 4 - 1, (k % 3 == 0) * 1
            row = bytearray(12)
            row[0], row[1] = p, max(0, 2 * w + d)
            row[2], row[4], row[6] = w // 2, d, (p - w - d) // 2
            row[3], row[5], row[7] = w - w // 2, 0, p - w - d - (p - w - d) // 2
            row[8:10], row[10:12] = struct.pack('<H', 3 * w + 2), struct.pack('<H', 2 * k)
            regions['records'][12 * (k - 1):12 * k] = row
    game = regions['game']
    game[0] = week
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


# Keys (the queue's codes, F256): 1 Esc, 2 Return and 0Ch PgDn count as 6 Down; 0Bh PgUp, 0Eh and 0Fh as 5 Up; 7 left,
# 8 right, 9 Home, 0Ah End, 0Dh Insert; a letter is its character.
ESC, RETURN, UP, DOWN, LEFT, RIGHT, HOME_KEY, END, PGUP, PGDN, INS = 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13
L, F, U, C, E = (ord(x) for x in 'LFUCE')
SCREEN = '01EF:48DB'

# the first pages: the week's home ties of one kind (F257); name -> (world, keys)
FIRST = {
    'league-first': {
        'twelve ties': ({'matches': ties(LEAGUE_CUP, 8, 12)}, [ESC]),
        'twenty ties, two columns': ({'matches': ties(LEAGUE_CUP, 8, 20)}, [ESC]),
        'forty ties, rows written over': ({'matches': ties(LEAGUE_CUP, 8, 40)}, [ESC]),
        'played, with ticks': ({'matches': ties(LEAGUE_CUP, 8, 12, played=12)}, [ESC]),
        'no ties': ({}, [ESC]),
    },
    'fa-first': {
        'twenty ties': ({'matches': ties(FA_CUP, 23, 20, played=10)}, [F, ESC]),
        'forty ties, rows written over': ({'matches': ties(FA_CUP, 23, 40)}, [F, ESC]),
        'no ties': ({}, [F, ESC]),
    },
    'uefa-first': {
        'six ties, drawn': ({'matches': ties(UEFA, 10, 6, 12)}, [U, ESC]),
        'six ties, both legs': ({'matches': ties(UEFA, 10, 6, 12, played=6, both=6)}, [U, ESC]),
        'six ties, first legs': ({'matches': ties(UEFA, 10, 6, 12, played=6)}, [U, ESC]),
        'twelve ties, two columns': ({'matches': ties(UEFA, 10, 12, 12, played=12, both=6)}, [U, ESC]),
        'twenty ties, rows written over': ({'matches': ties(UEFA, 10, 20, 12)}, [U, ESC]),
    },
    'cwc-first': {
        'twelve ties': ({'matches': ties(CUP_WINNERS, 10, 12, 12, played=12, both=4)}, [C, ESC]),
        'no ties': ({}, [C, ESC]),
    },
    'european-first': {
        'twelve ties': ({'matches': ties(EUROPEAN, 10, 12, 12, played=12, both=4)}, [E, ESC]),
        'no ties': ({}, [E, ESC]),
    },
}
SCREENS = {name: (SCREEN, [], False, table) for name, table in FIRST.items()}
