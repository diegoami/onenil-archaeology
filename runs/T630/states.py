"""T630: the made-up records and the scenarios (every name and number is invented; none is the original's data). `build` makes the data segment and the regions."""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _load(name):
    spec = importlib.util.spec_from_file_location(f't630_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')

CLUBS = {3: (b'Northfield', 0), 9: (b'Eastvale', 4), 12: (b'Westmoor Town', 5), 20: (b'Southport Wanderers'[:15], 2)}          # club: (name, level byte)
MANAGERS = {7: (b'A', b'Sample'), 8: (b'B', b'Example'), 30: (b'C', b'Chairperson'[:10]), 31: (b'D', b'Secretary')}
CLUB_PERSON = {3: 30, 9: 31, 12: 30, 20: 31}          # the word +0x30 of the club's record
GAME_NAME = b'EXAMPLE.1-0'

# entries: (segment, offset, far, the words pushed)
OPENING = (0x1B55, 0x0CF2, True, ())
SAVE = (0x1B55, 0x0DE2, True, ())
LEAVING = lambda m: (0x01EF, 0x291E, False, (m,))
ASK = lambda i: (0x01EF, 0x3A21, False, (i, 0x8000))
ANNOUNCE = lambda i: (0x01EF, 0x39F7, False, (i, 0x8000))
WEEKLY = (0x01EF, 0x3A66, False, ())
# (segment, offset, name, bytes popped, near)
LOAD_SKIP = [(0x1B55, 0x0730, '0730', 2, False), (0x1B55, 0x0BA1, '0BA1', 0, True)]
LEAVING_SKIP = [(0x01EF, 0x368A, '368A', 2, False), (0x01EF, 0x23B9, '23B9', 2, True)]
WEEKLY_SKIP = [(0x01EF, 0x38C0, '38C0', 4, False)]


def put(d, at, value, n=1):
    for k in range(n):
        d[(at + k) & 0xFFFF] = value >> 8 * k & 0xFF


def pstr(d, at, text):
    put(d, at, len(text))
    d[at + 1:at + 1 + len(text)] = text


def base_data():
    """The data segment as the listing has it, with what the program's start sets: the screen's width, the message row's cell, the rows of the screen (`24BC:1A25`, `1A31`), and the game's name."""
    ds = bytearray(ORACLE.initial_data())
    put(ds, 0xE0DC, 80, 2)
    put(ds, 0xDE82, 0x0781, 2)
    put(ds, 0xF872, 25, 2)
    pstr(ds, 0xD731, GAME_NAME)
    pstr(ds, 0xD73E, GAME_NAME)
    return ds


def records(humans=(), managers=(), colour_club=None, offer=None, held=None):
    """(the data segment, the regions) with the made-up clubs and people.
    humans: {manager number: his club}; managers: {manager number: the person id}; colour_club: {person id: the club byte of his record}; offer: {manager number: the offered club}."""
    ds, r = base_data(), {k: bytearray(0x10000) for k in ORACLE.REGIONS}
    for m, club in dict(humans).items():
        put(ds, 0xDCB9 + m, club)
    for m, person in dict(managers).items():
        put(r['game'], 3 + 2 * m, person, 2)
    for m, club in dict(offer or {}).items():
        put(r['game'], 0x18 + m, club)
    for person, club in dict(colour_club or {}).items():
        put(r['staff'], 4 * person, club)
    for club, (name, level) in CLUBS.items():
        pstr(r['teams'], 16 * (club - 1), name)
        record = 62 * (club - 1)
        put(r['clubs'], record + 0x30, CLUB_PERSON[club], 2)
        put(r['clubs'], record + 0x37, level)
    for person, (initial, surname) in MANAGERS.items():
        put(r['initials'], person, initial[0])
        pstr(r['names'], 11 * person, surname)
    return ds, r


def made_up():
    return {'clubs {number: [name, level byte]}': {str(k): [v[0].decode(), v[1]] for k, v in CLUBS.items()},
            'people {id: [initial, surname]}': {str(k): [v[0].decode(), v[1].decode()] for k, v in MANAGERS.items()},
            'club_person {club: id at +0x30}': {str(k): v for k, v in CLUB_PERSON.items()}, 'game_name': GAME_NAME.decode()}


# ---------------------------------------------------------------- the scenarios of the grid records
# leaving: (name, {manager: club}, {manager: person}, {person: club byte of his record}, manager who leaves)
LEAVINGS = [('the manager of a club of his own', {1: 9}, {1: 7}, {7: 9}, 1), ('his record names no club', {1: 9}, {1: 7}, {7: 0}, 1),
            ('his record names a computer club of level 5', {1: 9}, {1: 7}, {7: 12}, 1), ('the second manager', {1: 3, 2: 20}, {1: 7, 2: 8}, {8: 20}, 2)]
# offer: (name, 'ask' or 'announce', manager, {manager: club}, {manager: person}, offered club, keys)
OFFERS = [('announcement, a level 4 club', 'announce', 1, {}, {1: 7}, 9, [0x59, 0x0D, 1]), ('announcement, a level 5 club, a manager in a job', 'announce', 1, {1: 3}, {1: 7}, 12, [2, 0x4E, 1]),
          ('announcement, the second manager', 'announce', 2, {1: 3}, {1: 7, 2: 8}, 20, [1]), ('question, yes', 'ask', 1, {}, {1: 7}, 9, [1, 2, 0x20, 0x59]),
          ('question, no in lower case', 'ask', 1, {1: 3}, {1: 7}, 12, [0x6E]), ('question, the second manager, no', 'ask', 2, {1: 3}, {1: 7, 2: 8}, 20, [0x4E]),
          ('question, yes in lower case', 'ask', 1, {}, {1: 7}, 9, [0x79])]
# files: (name, 'opening' or 'save', keys, the disk's arguments)
ESC, RET, DOWN, UP = 1, 2, 6, 5
FILES = [
    ('opening Y, two saved games, move, Esc, Return', 'opening', [0x59, DOWN, ESC, RET], {'files': ['SAMPLE.1-0', 'EXAMPLE.1-0']}),
    ('opening Y, one saved game', 'opening', [0x59], {'files': ['EXAMPLE.1-0']}),
    ('opening Y, no saved game', 'opening', [0x59, ESC], {'files': []}),
    ('opening Esc: a new game, the name typed, Esc', 'opening', [ESC, 0x61, 0x62, ESC], {}),
    ('opening N: a new game, the default name, Return', 'opening', [0x4E, RET], {}),
    ('load, the file is missing, try again Y then N', 'opening', [0x59, ESC, 0x59, ESC, 0x4E], {'files': ['EXAMPLE.1-0'], 'missing': ['EXAMPLE.1-0']}),
    ('load, the file is missing, try again Esc', 'opening', [0x59, ESC, ESC], {'files': ['EXAMPLE.1-0'], 'missing': ['EXAMPLE.1-0']}),
    ('load, the file is gone at the second read, try again Y', 'opening', [0x59, RET, 0x59], {'files': ['EXAMPLE.1-0'], 'open_errors': [0, 2]}),
    ('save, no file yet', 'save', [], {}),
    ('save, the name exists already', 'save', [], {'files': ['EXAMPLE.1-0']}),
    ('save, the disk is full, try again Y then N', 'save', [0x59, 0x4E], {'room': 1000}),
    ('save, the disk is full, try again Esc', 'save', [ESC], {'room': 1000}),
    ('save, the create is refused, a key, try again Esc', 'save', [ESC, ESC], {'create_errors': [5]}),
    ('save, the drive is not ready: Esc, N, Y', 'save', [ESC, 0x4E, 0x59], {'create_errors': [0x98, 0x98, 0x98]}),
]
