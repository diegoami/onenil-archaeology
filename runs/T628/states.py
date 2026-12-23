"""T628: the made-up states the menus are run over (every name and number is invented; none is the original's data).

A state is a small dict (`name`, `menu`, `club`, `turn`, `humans`, `offer`, ...); `build` makes the 64 KiB data segment and the regions its far pointers name."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f't628_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MENU_ENTRY = (0x0006, ORACLE.MENU, True, (), 0)
VIEWER_ENTRY = (0x0006, ORACLE.VIEWER, False, (ORACLE.DS_SEG, 0x9F00), 4)          # the far pointer to the file's name (a made-up one is put there)


def DECODE_ENTRY(at):
    """`232A:052F(block, buffer)`: the decoder on one stored screen."""
    return (0x232A, 0x052F, True, (ORACLE.DS_SEG, at, ORACLE.DS_SEG, 0xDD5C), 8)


BASE = {'name': '', 'menu': 'main', 'club': 5, 'turn': 1, 'humans': 1, 'offer': 0, 'week': 8, 'view': 1, 'cursor': 3, 'autosave': 0, 'money': 1234567, 'key': 0x20}
TEAMS = {5: b'Northfield', 9: b'Eastvale', 12: b'Westmoor Town'}
MANAGERS = {7: b'A.Sample', 8: b'B.Example', 9: b'C.Person'}
LEAGUES = (b'ALPHA LEAGUE', b'BETA LEAGUE', b'GAMMA LEAGUE', b'DELTA LEAGUE', b'EPSILON LEAGUE', b'FOREIGN')
COUNTRIES = (b'Freedonia', b'Sylvania', b'Ruritania')
CLUB_RECORDS = ((5, 1, 4, 7), (9, 2, 11, 8), (12, 1, 2, 9))      # (club, league level, place, the manager's index)
SEASON, GAME_NAME, VIEWER_NAME, SQUAD, STADIUM, FANS = 1995, b'EXAMPLE.1-0', b'EXAMPLE.95', 19, 30, 90
MATCHES = ((5, 12, 1), (9, 12, 0))          # (club, the next opponent, the venue)
CALL_STUBS = tuple(name for name in ORACLE.STUBS)           # a `calls` run: every routine of the table is a stub


def made_up():
    """The invented records every state shares, for the reader of a record."""
    return {'clubs': {str(k): v.decode() for k, v in TEAMS.items()}, 'manager_names': {str(k): v.decode() for k, v in MANAGERS.items()},
            'leagues': [x.decode() for x in LEAGUES], 'countries': [x.decode() for x in COUNTRIES],
            'club_records [club, league level, place, manager index]': [list(c) for c in CLUB_RECORDS], 'next_matches [club, opponent, venue byte]': [list(m) for m in MATCHES],
            'season_base': SEASON, 'season_number': 1, 'game_name': GAME_NAME.decode(), 'squad_size': SQUAD, 'stadium_byte': STADIUM, 'fans_byte': FANS,
            'other_manager_club_when_two': 9, 'manager_index_of_manager_1_and_2': [7, 8]}


def state(name, **changes):
    return {**BASE, 'name': name, **changes}


GRID_STATES = [state('main menu with a club', cursor=1), state('main menu without a club, no offer', cursor=1, club=0), state('main menu without a club, an offer', cursor=1, club=0, offer=12),
               state('main menu, first of two managers, with a club', cursor=1, humans=2), state('main menu, second of two managers, without a club', cursor=1, humans=2, turn=2, club=0),
               state('viewer with a club', menu='viewer', cursor=1, key=1), state('viewer without a club', menu='viewer', cursor=1, club=0, key=1)]


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def pstr(d, at, text):
    put(d, at, len(text))
    d[at + 1:at + 1 + len(text)] = text


def pointed(ds):
    ds = bytearray(ds)
    for key, at in ORACLE.POINTERS.items():
        ds[at:at + 4] = bytes(2) + ORACLE.REGIONS[key].to_bytes(2, 'little')
    return ds


def blank_regions():
    return {k: bytearray(0x10000) for k in ORACLE.REGIONS}


def stack(seed=0):
    """A 64 KiB segment of nonzero junk (a fresh copy)."""
    period = bytes((a * 37 + seed * 101) % 251 + 1 for a in range(251))
    return bytearray((period * 262)[:0x10000])


def build(s):
    """(the data segment, the regions) of a state."""
    ds, r = pointed(ORACLE.initial_data()), blank_regions()
    club, turn = s['club'], s['turn']
    ds[0xDCB9 + turn] = club
    if s['humans'] == 2:
        ds[0xDCB9 + 3 - turn] = 9
    ds[0x0D90] = s['view']
    ds[0x00E0] = s['cursor']
    ds[0x0028] = s['cursor']
    put(ds, 0xDCDA, SEASON, 2)
    pstr(ds, 0xD731, GAME_NAME)
    pstr(ds, 0x9F00, VIEWER_NAME)
    for k, word in enumerate(LEAGUES):
        pstr(ds, 0xDCE6 + 16 * k, word)
    for k, word in enumerate(COUNTRIES):
        pstr(ds, 0x9A2C + 16 * (k + 1), word)
    for c in TEAMS:
        pstr(r['teams'], 16 * (c - 1), TEAMS[c])
        put(r['lands'], c - 1, 2)
        ds[0xD9E6 + c - 1] = STADIUM
        ds[0xD936 + c - 1] = FANS
        for k in range(1, 4):
            ds[0xDA92 + 3 * c + k] = k
    for who, text in MANAGERS.items():
        pstr(r['names'], 11 * who, text)
    g = r['game']
    put(g, 0, s['week'])
    put(g, 1, 1)
    put(g, 3, s['humans'])
    put(g, 4, turn)
    put(g, 5, 7, 2)
    put(g, 7, 8, 2)
    put(g, 0x18 + turn, s['offer'])
    put(g, 0xF4, s['autosave'])
    for c, level, place, manager in CLUB_RECORDS:
        rec = 62 * (c - 1)
        put(r['clubs'], rec + 0x28, manager, 2)
        put(r['clubs'], rec + 0x30, 20 + c, 2)
        put(r['clubs'], rec + 0x32, SQUAD)
        put(r['clubs'], rec + 0x33, 100)
        put(r['clubs'], rec + 0x36, place)
        put(r['clubs'], rec + 0x37, level)
        put(r['staff'], 4 * (20 + c) + 2, 100)
    put(r['fin'], 0x5E * turn - 12, s['money'], 4)
    for c, opponent, venue in MATCHES:
        at = 174 * (c - 1) + 3 * s['week']
        r['cal'][at:at + 3] = bytes((0, opponent, venue))
    return ds, r
