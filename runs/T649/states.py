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

# the second pages (F258): the rounds of a cup from its own weeks, each round shown when the one before is due
LEAGUE_WEEKS, FA_WEEKS = (14, 18, 25, 31, 37), (29, 35, 41, 46, 51)
EUROPE_ROUNDS = ((20, 22, 8), (27, 33, 4), (39, 43, 2), (48, 53, 1))          # first leg, second leg, ties
GROUP_WEEKS = (27, 33, 39, 43, 48, 53)
GROUPS = [order(k) for k in (3, 20, 41, 66, 87, 104, 131, 158)]


def rounds(kind, weeks, counts, upto, scores=True):
    """The one-leg rounds of a domestic cup; the rounds before the week `upto` are played."""
    out = []
    for n, (at, count) in enumerate(zip(weeks, counts)):
        out += ties(kind, at, count, skip=20 * n, played=count if scores and at < upto else 0)
    return out


def europe(kind, upto, *, single_final=False):
    """The two-leg rounds of a European cup; a leg before the week `upto` is played."""
    out = []
    for n, (first, second, count) in enumerate(EUROPE_ROUNDS):
        leg2 = 0 if single_final and n == 3 else second
        out += ties(kind, first, count, leg2, skip=18 * n, played=count if first < upto else 0,
                    both=count if leg2 and second < upto else 0)
    return out


def group_games():
    """Home games of the two groups in the six group weeks: in each, two of the four clubs are at home."""
    out = []
    for n, at in enumerate(GROUP_WEEKS):
        for base in (0, 4):
            four = GROUPS[base:base + 4]
            pairing = ((0, 1, 2, 3), (2, 0, 3, 1), (0, 3, 1, 2), (1, 0, 3, 2), (0, 2, 1, 3), (3, 0, 2, 1))[n]
            for h, a in ((pairing[0], pairing[1]), (pairing[2], pairing[3])):
                out.append(tie(EUROPEAN, at, four[h], four[a], score=(n % 3, base % 3) if at < 45 else None))
    return out


def european(upto):
    out = ties(EUROPEAN, 20, 8, 22, played=8 if upto > 20 else 0, both=8 if upto > 22 else 0)
    out += group_games()
    if upto >= 53:
        out.append(tie(EUROPEAN, 57, GROUPS[0], GROUPS[4], neutral=True))
    return out


def league(upto):
    return rounds(LEAGUE_CUP, LEAGUE_WEEKS, (16, 8, 4, 2, 1), upto)


def fa(upto):
    return rounds(FA_CUP, FA_WEEKS, (16, 8, 4, 2, 1), upto)


SECOND = {
    'league-second': {
        'week 8, the first round': ({'week': 8, 'matches': league(8)}, [DOWN, ESC]),
        'week 25, three rounds': ({'week': 25, 'matches': league(25)}, [DOWN, ESC]),
        'week 45, all five': ({'week': 45, 'matches': league(45)}, [DOWN, ESC]),
    },
    'fa-second': {
        'week 23, the first round': ({'week': 23, 'matches': fa(23)}, [F, DOWN, ESC]),
        'week 55, all five': ({'week': 55, 'matches': fa(55)}, [F, DOWN, ESC]),
    },
    'uefa-second': {
        'week 12, one box': ({'week': 12, 'matches': europe(UEFA, 12)}, [U, DOWN, ESC]),
        'week 56, four boxes': ({'week': 56, 'matches': europe(UEFA, 56)}, [U, DOWN, ESC]),
    },
    'cwc-second': {
        'week 33, three boxes': ({'week': 33, 'matches': europe(CUP_WINNERS, 33, single_final=True)}, [C, DOWN, ESC]),
        'week 56, the final in one match': ({'week': 56, 'matches': europe(CUP_WINNERS, 56, single_final=True)},
                                            [C, DOWN, ESC]),
    },
    'european-second': {
        'week 12, before the groups': ({'week': 12, 'matches': european(12)}, [E, DOWN, ESC]),
        'week 33, a group week': ({'week': 33, 'matches': european(33), 'groups': GROUPS}, [E, DOWN, ESC]),
        'week 55, the groups and the final': ({'week': 55, 'matches': european(55), 'groups': GROUPS}, [E, DOWN, ESC]),
    },
    # page 11, from the week 22: End from page 1
    'tables': {
        'two groups': ({'week': 40, 'groups': GROUPS}, [END, ESC]),
        'no groups drawn': ({'week': 40}, [END, ESC]),
    },
}

# the walks through the pages: what Escape, the letters, the arrows and the pages not yet there do
WALKS = {
    'keys': {
        'week 56, down through the eleven': ({'week': 56}, [DOWN] * 11 + [ESC]),
        'week 56, the letters and the ends': ({'week': 56}, [F, U, C, E, L, END, HOME_KEY, UP, ESC]),
        'week 0, the pages that are there': ({}, [DOWN] * 5 + [END, UP, ESC]),
    },
}

SCREENS = {name: (SCREEN, [], False, table) for group in (FIRST, SECOND, WALKS) for name, table in group.items()}

# the screens at a draw (flag 1: a prompt row, and Insert draws the page again)
PROMPTS = {
    'league-draw': ('06E8:15E2', [8, LEAGUE_CUP, 1], False, {
        'the results prompt, INS ends it too': ({'week': 8, 'matches': ties(LEAGUE_CUP, 8, 12)}, [INS]),
    }),
    'uefa-draw': ('06E8:1615', [UEFA, 1], False, {
        'the results prompt, INS and a key': ({'week': 10, 'matches': ties(UEFA, 10, 6, 12)}, [INS, ESC]),
    }),
    'round-draw': ('06E8:1B31', [LEAGUE_CUP, 1], False, {
        'DS:02D6 set, the draw prompt': ({'week': 14, 'matches': ties(LEAGUE_CUP, 14, 16), 'draw': 1}, [INS, ESC]),
        'DS:02D6 clear, the results prompt': ({'week': 14, 'matches': ties(LEAGUE_CUP, 14, 16)}, [ESC]),
    }),
    'tables-draw': ('01EF:487C', [1], True, {
        'the prompt, INS and a key': ({'week': 22, 'groups': GROUPS}, [INS, ESC]),
    }),
}
SCREENS.update(PROMPTS)
