"""T651 (F646): the made-up league the new game is started on, and the named states of its screens.

Every name is invented here; no byte of the original's data files is used. A league file has the loader's blocks in the
loader's order (F03): the header, the division names, 176 clubs, the places, 1001 people, the 3920 players."""
import random
import struct

RETURN, ESC, TAB, UP, DOWN, LEFT, RIGHT, HOME, END, PGUP, PGDN, INS, SPACE = 2, 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 0x20
NO = ord('n')

ENGLAND, ITALY, SCOTLAND = 9, 16, 25
DIVISIONS = ('TOP FLIGHT', 'FIRST LEVEL', 'SECOND LEVEL', 'THIRD LEVEL', 'FOURTH LEVEL', 'OUTSIDE', 'CONTINENT')
_PARTS = ('Ash', 'Brack', 'Cald', 'Dun', 'Elm', 'Fern', 'Gorse', 'Holm', 'Ivel', 'Kest', 'Lark')
_ENDS = ('ford', 'ley', 'wick', 'mere', 'stow', 'by', 'don', 'ham', 'ton', 'field', 'gate', 'worth', 'combe', 'dale',
         'cote', 'sey')
CLUBS = tuple(a + b for b in _ENDS for a in _PARTS)            # 176 invented clubs, club c is CLUBS[c - 1]
_SYLLABLES = ('ba', 'co', 'de', 'fi', 'gu', 'ka', 'lo', 'me', 'ni', 'po', 'ru', 'sa', 'ti', 'vo', 'za', 'hu')
LEAGUE = 80                                                     # the places of the game's own country


def surname(number):
    return (_SYLLABLES[number % 16] + _SYLLABLES[number // 16 % 16] + _SYLLABLES[number // 256 % 16]).capitalize()


def _pstr(text, width):
    return bytes([len(text)]) + text.encode('ascii').ljust(width, b'\0')


def league(country=ENGLAND, year=1994, win=3, seed=1):
    """A made-up league file whose header names `country`, `year` and `win` points for a win."""
    r = random.Random(seed)
    out = bytearray([country]) + struct.pack('<H', year) + bytes([win])
    pool, offsets = bytearray(b'\0'), [0, 1]
    for k in range(3920):
        pool += surname(k + 7).encode()
        offsets.append(len(pool))
    pool += b'x'
    out += struct.pack('<H', len(pool) - 1)
    out += b''.join(_pstr(name, 15) for name in DIVISIONS)
    out += b''.join(_pstr(name, 15) for name in CLUBS)
    out += bytes(country if k < LEAGUE else 30 + k % 40 for k in range(176))
    out += bytes(range(1, 177))                                 # place p holds club p
    out += bytes([0]) + bytes(65 + r.randrange(26) for _ in range(1000))
    out += _pstr('', 10) + b''.join(_pstr(surname(3000 + k), 10) for k in range(1000))
    out += bytes([0]) + bytes(r.randrange(1, 129) for _ in range(1000))
    out += pool
    out += struct.pack('<3922H', *offsets[:3922])
    out += bytes([0]) + bytes(65 + r.randrange(26) for _ in range(3920))             # the players' initials
    out += bytes([0]) + bytes(r.randrange(14) for _ in range(3920))
    out += bytes(r.randrange(1, 9) for _ in range(176))
    out += bytes(r.randrange(20, 200) for _ in range(176))
    out += bytes(r.randrange(1, 16) for _ in range(528))
    out += bytes(r.randrange(5, 60) for _ in range(176))
    for _ in range(3920):
        out += bytes([r.randrange(17, 34), r.randrange(10, 18)])
    return bytes(out)


FILE_NAMES = {ENGLAND: 'ENGL', ITALY: 'ITAL', SCOTLAND: 'SCOT'}


def file_name(country, year):
    return f'{FILE_NAMES[country]}-{year % 100:02d}.DAT'


# the folders of the states: the names of the files and what their first three bytes say (country, year)
FOUR = ((ENGLAND, 1994), (ENGLAND, 1995), (ITALY, 1994), (SCOTLAND, 1994))
TWELVE = FOUR + tuple((c, y) for y in (1996, 1997) for c in (ENGLAND, ITALY, SCOTLAND, ENGLAND))
FOLDERS = {
    'four': tuple((file_name(c, y), c, y) for c, y in FOUR),
    'one': ((file_name(ENGLAND, 1994), ENGLAND, 1994),),
    'none': (),
    'italy': ((file_name(ITALY, 1994), ITALY, 1994),),
    'scotland': ((file_name(SCOTLAND, 1994), SCOTLAND, 1994),),
    # twelve files, more than the nine the box shows; their names are made up except the four
    'twelve': tuple((f'MADE{k:02d}.DAT', c, y) for k, (c, y) in enumerate(TWELVE)),
}


def folder(name):
    return {file: league(country, year) for file, country, year in FOLDERS[name]}


OPENING = [NO, RETURN]                              # `N` to the saved game, Return for the game's name
TO_PLAYERS = OPENING + [RETURN]                     # ... the first season of the list
TO_BROWSER = TO_PLAYERS + [RETURN]                  # ... one player
TO_NAME = TO_BROWSER + [RETURN]                     # ... the club under the bar
TO_NATION = TO_NAME + [RETURN]                      # ... the manager's name as the editor opened with it
TWO = TO_PLAYERS + [RIGHT, RETURN]                  # ... two players
# manager 1 takes the club under the bar, name and nationality kept, and manager 2's browser opens
SECOND = TWO + [RETURN, RETURN, RETURN]

# name -> (folder, the keys before the first recorded screen, the keys given on the recorded screens)
SEASON = {
    'opens': ('four', OPENING, []),
    'down': ('four', OPENING, [DOWN, DOWN, DOWN, DOWN, UP]),
    'up at the top, the page keys on four files': ('four', OPENING, [UP, PGUP, PGDN, HOME, END]),
    'keys that change nothing': ('four', OPENING, [ESC, LEFT, RIGHT, SPACE, TAB, ord('x')]),
    'twelve files, down past the ninth': ('twelve', OPENING, [DOWN] * 12),
    'twelve files, the page keys': ('twelve', OPENING, [PGDN, PGDN, UP, PGUP, PGUP, END, HOME, DOWN, PGDN, PGUP]),
    'chosen: the third': ('four', OPENING, [DOWN, DOWN, RETURN]),
    'one file, no list': ('one', OPENING, []),
    'no file': ('none', OPENING, [ESC]),
}
PLAYERS = {
    'opens': ('four', TO_PLAYERS, []),
    'every arrow': ('four', TO_PLAYERS, [RIGHT, RIGHT, LEFT, LEFT, DOWN, DOWN, UP, UP]),
    'home, end, the page keys': ('four', TO_PLAYERS, [END, HOME, PGDN, PGUP]),
    'keys that change nothing': ('four', TO_PLAYERS, [SPACE, INS, ord('2'), TAB]),
    'two': ('four', TO_PLAYERS, [RIGHT, RETURN]),
    'Esc': ('four', TO_PLAYERS, [ESC]),
}
BROWSER = {
    'opens': ('four', TO_BROWSER, []),
    'the cursor': ('four', TO_BROWSER, [DOWN, DOWN, UP, UP, UP, DOWN]),
    'the ends of the page': ('four', TO_BROWSER, [END, HOME, PGDN, PGUP]),
    'the pages': ('four', TO_BROWSER, [LEFT, LEFT, LEFT, RIGHT, RIGHT, RIGHT, RIGHT, RIGHT, RIGHT]),
    'the cursor stays on a page change': ('four', TO_BROWSER, [DOWN, DOWN, DOWN, RIGHT]),
    'INS, the middle box': ('four', TO_BROWSER, [INS, DOWN, INS, INS]),
    'Tab, the points for a win': ('four', TO_BROWSER, [TAB, TAB]),
    'keys that do nothing': ('four', TO_BROWSER, [ord('s'), ord('m'), ord('y'), 3, 0x0E, 0x0F, 0xD2, 0xCB, 0xCF, ord('x')]),
    'Space, the squad, and back': ('four', TO_BROWSER, [DOWN, SPACE, ESC]),
    'Return, the club': ('four', TO_BROWSER, [DOWN, DOWN, RETURN]),
    'Esc': ('four', TO_BROWSER, [ESC]),
    "the second manager's": ('four', SECOND, []),
    "the second manager, the first's club": ('four', SECOND, [RETURN, SPACE]),
    'the second manager, another club': ('four', SECOND, [DOWN, RETURN]),
}
NATION = {
    'the name of the manager': ('four', TO_NAME, []),
    # a folder of one file opens no season list: N, the game's name, players, club, the manager's name
    'opens on England': ('four', TO_NATION, []),
    'opens on Italy': ('italy', OPENING + [RETURN, RETURN, RETURN], []),
    'opens on Scotland': ('scotland', OPENING + [RETURN, RETURN, RETURN], []),
    'the bar': ('four', TO_NATION, [DOWN, DOWN, UP, RIGHT, LEFT]),
    'over the page edge': ('four', TO_NATION, [DOWN] * 8 + [UP]),
    'the page keys': ('four', TO_NATION, [PGDN, PGUP, PGUP, END, DOWN, PGDN, HOME, UP, PGUP]),
    'keys that change nothing': ('four', TO_NATION, [ESC, SPACE, TAB, INS, ord('e')]),
    'chosen: the next': ('four', TO_NATION, [DOWN, RETURN]),
}
SCREENS = {'season': SEASON, 'players': PLAYERS, 'browser': BROWSER, 'nation': NATION}
