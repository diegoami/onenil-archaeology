"""T681 (F676): the made-up season the league results and the fixture list are drawn in, on T649's (`runs/T649/states.py`): 176 clubs named by their number, five
divisions of sixteen (clubs 1 ... 80), a league round in each week given, scores and two attendance records made up here."""
import importlib.util
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t681_t649_states', ROOT / 'runs/T649/states.py')
T649 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T649)

DIVISIONS, SIZE_OF_DIVISION = 5, 16
HOME, AWAY, PLAYED = 1, 0, 0x20
CLUB_RECORD = 0x3E


def division(d):
    """The sixteen clubs of division d (0 ... 4)."""
    return [1 + d * SIZE_OF_DIVISION + i for i in range(SIZE_OF_DIVISION)]


def fixtures(week):
    """The week's league matches of a division: (home, away) by the club's place 0 ... 15 in it, turning with the week; the second half of a turn swaps the sides."""
    places = list(range(1, SIZE_OF_DIVISION))
    k = week % len(places)
    places = places[k:] + places[:k]
    line = [0] + places
    pairs = [(line[i], line[-1 - i]) for i in range(SIZE_OF_DIVISION // 2)]
    return pairs if (week // len(places)) % 2 == 0 else [(b, a) for a, b in pairs]


def goals(home, week):
    return ((home + week) % 4, (home + 2 * week) % 3)


def world(oracle, *, week=1, rounds=(), played=(), manager=3, marked=(), gates=(), viewer=0, idle=(), extra=(), cups=None):
    """`week` the game week's byte (game weeks passed); `rounds` the weeks that have a league round, `played` those with scores; `manager` the club of the human
    (0: none); `marked` clubs whose byte +0x3A is set; `gates` (record 1 or 2, week, club, attendance); `viewer` the byte `DS:8606`; `idle` (club, week) entries
    emptied: the club has no match that week; `extra` (club, week, kind, opponent, venue) entries written last. With `cups` (weeks of ties, T649's `ties`) the world
    is T649's own, for the cup screen, and only `week` and `viewer` apply."""
    if cups is not None:
        ds, regions = T649.world(oracle, week=week, matches=[t for args in cups for t in T649.ties(*args[:3], played=args[3])])
        ds = bytearray(ds)
        ds[0x8606] = viewer
        regions = {**regions, 'gate': bytes(oracle.SIZE)}
        return bytes(ds), {name: bytes(data) for name, data in regions.items()}
    ds, regions = T649.world(oracle, week=week)
    ds, regions = bytearray(ds), {name: bytearray(data) for name, data in regions.items()}
    regions['gate'] = bytearray(oracle.SIZE)
    cal, scores, clubs = regions['cal'], regions['scores'], regions['clubs']

    def entry(club, at, opponent, venue):
        cal[174 * (club - 1) + 3 * (at - 1):174 * (club - 1) + 3 * at] = bytes([0, opponent, venue])

    for d in range(DIVISIONS):
        clubs_of = division(d)
        for at in rounds:
            for h, a in fixtures(at):
                home, away = clubs_of[h], clubs_of[a]
                done = PLAYED if at in played else 0
                entry(home, at, away, done | HOME)
                entry(away, at, home, done | AWAY)
                if at in played:
                    x, y = goals(home, at)
                    scores[0x3A * home + at - 0x3B] = x + 16 * y      # the club's own goals in the low nibble
                    scores[0x3A * away + at - 0x3B] = y + 16 * x
    for d in range(DIVISIONS):
        for place, club in enumerate(division(d)):
            record = CLUB_RECORD * (club - 1)
            clubs[record + 0x37] = d
            clubs[record + 0x33] = d * SIZE_OF_DIVISION + place + 1          # the rank, 1 the best
            clubs[record + 0x3A] = 1 if club in marked else 0
            ds[0xD7D5 + d * SIZE_OF_DIVISION + place + 1] = club
    for place in range(DIVISIONS * SIZE_OF_DIVISION + 1, 177):      # the rest of the order: each club once
        ds[0xD7D5 + place] = place
        clubs[CLUB_RECORD * (place - 1) + 0x37] = DIVISIONS            # in no division: level 0 would put them in the first
    for d in range(DIVISIONS):                              # the divisions' names, pstrings at DS:DCE6 + 16 level
        name = f'DIVISION {d + 1}'.encode()
        ds[0xDCE6 + 16 * d:0xDCE6 + 16 * d + len(name) + 1] = bytes([len(name)]) + name
    for club, at in idle:
        cal[174 * (club - 1) + 3 * (at - 1):174 * (club - 1) + 3 * at] = bytes(3)
    for club, at, kind, opponent, venue in extra:
        cal[174 * (club - 1) + 3 * (at - 1):174 * (club - 1) + 3 * at] = bytes([kind, opponent, venue])
    for record, at, club, people in gates:
        place = 232 * (record - 1) + 4 * (at - 1)
        regions['gate'][place:place + 4] = struct.pack('<BHB', people // 1000, people % 1000, club)
    ds[0xDCBA] = manager
    ds[0x8606] = viewer
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


# the keys, as the browser's codes (`DS:A33F`)
ESC, RETURN, SPACE, UP, DOWN, LEFT, RIGHT, KEY_HOME, END, PGUP, PGDN, INS = 1, 2, 0x20, 5, 6, 7, 8, 9, 10, 11, 12, 13
ROUNDS = tuple(range(1, 57))
SEASON = {'week': 13, 'rounds': ROUNDS, 'played': tuple(range(1, 14)), 'gates': ((1, 3, 3, 30961),), 'marked': (3, 7), 'idle': ((3, 6),)}
FINISHED = {'week': 57, 'rounds': ROUNDS, 'played': ROUNDS, 'gates': ((1, 49, 3, 30961), (1, 51, 3, 118532))}
KINDS = tuple((3, 1 + k, k, 20 + k, HOME) for k in range(11))          # one entry of each kind 0 ... 10 in the club's weeks 1 ... 11
RESULTS = '01EF:3EE3'          # (week, flag): flag 0 is browsed, else one key ends it
LIST = '0006:07A1'             # (mode): 2, a club's own fixture list
CUPS = '01EF:48DB'

SCREENS = {
    'results': (RESULTS, [11, 0], False, {
        'every division, down': ({**SEASON}, [DOWN] * 5 + [ESC]),
        'up, left, right and Return': ({**SEASON}, [UP, UP, LEFT, RIGHT, RETURN, ESC]),
        'no scores yet': ({'week': 11, 'rounds': ROUNDS}, [ESC]),
        "the human's club in the third division": ({**SEASON, 'manager': 35}, [ESC]),
        'no club': ({**SEASON, 'manager': 0}, [DOWN, ESC]),
    }),
    'results-week': (RESULTS, [11, 1], False, {
        'the week just played: Insert draws it again, any other key ends': ({**SEASON}, [INS, DOWN]),
    }),
    'results-no-round': (RESULTS, [10, 1], False, {
        'a week with no league round': ({**SEASON, 'week': 10}, [ESC]),
    }),
    'fixtures': (LIST, [2], False, {
        'opened': ({**SEASON}, [ESC]),
        'the club bar: down, up, End, Home': ({**SEASON}, [DOWN, DOWN, UP, END, KEY_HOME, ESC]),
        'divisions': ({**SEASON}, [RIGHT, RIGHT, LEFT, LEFT, LEFT, ESC]),
        'pages of sixteen weeks': ({**SEASON}, [PGDN, PGDN, PGDN, PGDN, PGUP, PGUP, ESC]),
        "Return on the human's club": ({**SEASON}, [RETURN, ESC]),
        'the watch mark set and cleared on another club': ({**SEASON}, [DOWN, RETURN, RETURN, ESC]),
        'Insert': ({**SEASON}, [INS, ESC]),
        'before the first week': ({'week': 0, 'rounds': ROUNDS}, [ESC]),
        'the last week': ({**FINISHED}, [ESC]),
        'a match of every kind, and weeks without one': ({'week': 2, 'extra': KINDS}, [PGDN, ESC]),
        'two attendance records in one week': ({'week': 13, 'rounds': ROUNDS, 'played': (1, 2, 3), 'gates': ((1, 3, 3, 30961), (2, 3, 3, 118532))}, [ESC]),
        'no club': ({**SEASON, 'manager': 0}, [ESC]),
    }),
    # the same states with the viewer's flag `DS:8606` clear and set
    'viewer-fixtures': (LIST, [2], False, {
        'running': ({**FINISHED, 'viewer': 0}, [DOWN, RETURN, ESC]),
        'viewer': ({**FINISHED, 'viewer': 1}, [DOWN, RETURN, ESC]),
    }),
    'viewer-cups': (CUPS, [], False, {
        'running': ({'week': 57, 'cups': ((3, 8, 12, 12),), 'viewer': 0}, [ESC]),
        'viewer': ({'week': 57, 'cups': ((3, 8, 12, 12),), 'viewer': 1}, [ESC]),
    }),
}
