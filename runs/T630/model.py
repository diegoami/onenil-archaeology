"""T630 (F625): what the manager's leaving screen, the job offer and the loading, saving and naming of a game print and take as keys, as a rule in plain Python (no guest, no listing).

A screen is a dict {(row, column): (code, attribute)} of the printed cells, 1-based; a code of None is an attribute put over a cell of a stored screen. A stored screen copied over the display empties
the dict there. The guards against a script that never ends are the case generator's: every flow takes a finite list of keys and stops when it is used up (`Waiting`)."""
ESC = 1
RETURN = 2
UP = 5
DOWN = 6
YES_NO = {ESC, ord('N'), ord('Y'), ord('n'), ord('y')}
# DOS codes with their own words (`24BC:0E82`); 2 puts the name before them
WORDS = {3: 'Path not found', 5: 'File access denied', 8: 'Not enough memory', 37: 'Write error'}
NOT_READY = 152


class Waiting(Exception):
    """a key is read and the script has none left"""


class Halted(Exception):
    """the program ends"""


def yes(key):
    return key in (ord('Y'), ord('y'))


# ---------------------------------------------------------------- colours and names (`1B55:0EA2`, `01EF:28E1`, `1B55:1EF4`, `0EE3`)

def club_colour(club, humans, level, table):
    """a club's colour: 15 for a human manager's club, else the table's byte for its level"""
    return 15 if club in humans else table[level]


def record_colour(club_byte, humans, levels, table):
    """the colour of a person on the leaving screen: 7 when his record names no club"""
    return club_colour(club_byte, humans, levels[club_byte], table) if club_byte else 7


def text(cells, row, col, chars, attr):
    for k, ch in enumerate(chars):
        cells[row, col + k] = (ch, attr)


def person(cells, row, col, initial, surname, attr):
    """the initial, and the surname two cells further on"""
    text(cells, row, col, bytes([initial]), attr)
    text(cells, row, col + 2, surname, attr)


def leaving(surname, colour):
    """what `291E` prints into the working buffer after its key: the surname at row 1, column 1"""
    cells = {}
    text(cells, 1, 1, surname, colour)
    return cells


def offer(announce, manager, club_name, colour, sender):
    """the printed cells of row 25: the manager, the club over fifteen hyphens and, in the announcement, the club's person (`sender`: initial, surname)"""
    cells = {}
    person(cells, 25, 4, *manager, 15)
    at = 52 if announce else 39
    text(cells, 25, at, b'-' * 15, 9)
    text(cells, 25, at, club_name, colour)
    if announce:
        person(cells, 25, 19, *sender, colour + 128)
    return cells


def closes(keys):
    """the announcement: how many keys are read until Escape, and whether one came"""
    for k, key in enumerate(keys):
        if key == ESC:
            return k + 1, True
    return len(keys), False


def answer(keys):
    """the question: (the keys read, 1 for yes, 0 for no, None while it still waits)"""
    for k, key in enumerate(keys):
        if key in (ord('N'), ord('Y'), ord('n'), ord('y')):
            return k + 1, int(yes(key))
    return len(keys), None


def pending(offers, keys):
    """`3A66` for managers with an offer pending: (the moves made as (manager, club), the managers whose offer is cleared, the keys read)"""
    moves, cleared, read = [], [], 0
    for manager, club in offers:
        used, said = answer(keys[read:])
        read += used
        if said is None:
            break
        if said:
            moves.append((manager, club))
        cleared.append(manager)
    return moves, cleared, read


# ---------------------------------------------------------------- the one-row messages

def message(chars):
    """`232A:0555`: the text between two blanks, centred, the rest filled with the small square; blinking when it holds `..`; the Y and N of `(Y/N)` in their own colour"""
    line = ' ' + chars + ' '
    left = (80 - len(line)) // 2
    line = '\xfe' * left + line + '\xfe' * (80 - len(line) - left)
    attr = 130 if '..' in line else 3
    cells = {(25, k + 1): (254 if ch == '\xfe' else ord(ch), attr) for k, ch in enumerate(line)}
    if '(Y/N)' in line:
        at = line.index('(Y/N)')
        for k in (at + 2, at + 4):
            cells[25, k] = (cells[25, k][0], 135)
    return cells


def box(chars, attr):
    """`24BC:05C8`: the text centred by blanks over the whole row"""
    left = (80 - len(chars)) // 2
    line = (' ' * left + chars).ljust(80)
    return {(25, k + 1): (ord(ch), attr) for k, ch in enumerate(line)}


class Run:
    """the display, the keys and the disk of one case"""

    def __init__(self, keys, files, missing, open_errors, create_errors, room):
        self.keys, self.files, self.missing = list(keys), list(files), set(missing)
        self.open_errors, self.create_errors, self.room = list(open_errors), list(create_errors), room
        self.screen, self.waits, self.dos, self.selected = {}, [], [], 1

    def row(self, cells):
        self.screen = {at: v for at, v in self.screen.items() if at[0] != 25}
        self.screen.update(cells)

    def key(self):
        self.waits.append(dict(self.screen))
        if not self.keys:
            raise Waiting
        return self.keys.pop(0)

    def over(self, cells, accept):
        """a row drawn over the 25th, keys read until `accept` takes one, the row put back (`24BC:0568`, `0598`)"""
        kept = {at: v for at, v in self.screen.items() if at[0] == 25}
        self.row(cells)
        key = self.key()
        while not accept(key):
            key = self.key()
        self.row(kept)
        return key

    def ask(self, question):
        return yes(self.over(message(question + '? (Y/N)'), YES_NO.__contains__))

    # -------- the files (`232A:121C`, `1250`, `24BC:10A4`)
    def dos_call(self, create, name):
        queue = self.create_errors if create else self.open_errors
        code = queue.pop(0) if queue else 2 if not create and name in self.missing else 0
        self.dos.append(('create' if create else 'open', name, code))
        return code

    def file(self, create, name):
        """the open or create of a game's file: True when it worked"""
        while True:
            self.row(box(f'seeking {name}', 3))
            code = self.dos_call(create, name)
            if code != NOT_READY:
                break
            again = yes(self.over(box('Drive not ready : Retry disk access? (Y/N)', 14), YES_NO.__contains__))
            if not again and not create:            # a new file is asked for again whatever the answer
                return False
        if code:
            words = f'{name} not found' if code == 2 else WORDS.get(code, f'Dos error {code}')
            self.over(box('ERROR: ' + words, 79), lambda key: True)
        return not code

    # -------- loading (`1B55:0CF2`, `0C3A`, `03A5`)
    def choose(self):
        """the list of saved games; the file chosen"""
        self.row(message('Looking for saved games...'))
        self.dos.append(('find', '*.1-0'))
        if not self.files:
            self.over(box('Cannot find any saved games : hit any key', 3), lambda key: True)
            raise Halted
        if len(self.files) == 1:
            return self.files[0]
        while True:
            self.screen = {}
            for k, name in enumerate(self.files):
                text(self.screen, 15 + k, 28, name.split('.')[0].encode('cp437'), 31)
            for col in range(27, 45):
                at = 14 + self.selected, col
                self.screen[at] = (self.screen.get(at, (None,))[0], 112)
            key = self.key()
            if key == RETURN:
                return self.files[self.selected - 1]
            if key == DOWN:
                self.selected = min(self.selected + 1, len(self.files))
            if key == UP:
                self.selected = max(self.selected - 1, 1)

    def load(self, game):
        name = game
        for listed in (True, False):
            while True:
                if listed:
                    name = self.choose()
                if self.file(False, name):
                    self.row(message('Loading.....'))
                    break
                if not self.ask('try again'):
                    raise Halted

    def save(self, name):
        """F7: (there is no look for the name first)"""
        while True:
            if self.file(True, name):
                self.row(message('Saving.....'))
                if self.room is None or self.room >= 194426:
                    return
            if not self.ask('try again'):
                return

    def field(self, name):
        """the game-name prompt: the row is the stored one and the field's nine cells are printed"""
        self.row({})
        for k in range(9):
            self.screen[25, 36 + k] = (ord(name[k]) if k < len(name) else 177, 6)

    def opening(self, game):
        key = self.over(message('Do you want to load a saved game? (Y/N)'), YES_NO.__contains__)
        if yes(key):
            self.load(game)
            return
        stem = game.split('.')[0]
        self.field(stem)
        while self.key() not in (ESC, RETURN):
            pass
        self.field(stem)


def flow(entry, game, keys, files=(), missing=(), open_errors=(), create_errors=(), room=None):
    """`entry` 'opening' or 'save': (the display at every wait, the DOS calls, how it ends, the display at the end)"""
    run = Run(keys, files, missing, open_errors, create_errors, room)
    try:
        (run.opening if entry == 'opening' else run.save)(game)
        end = 'returned'
    except Halted:
        end = 'halt'
    except Waiting:
        end = 'waiting'
    return run.waits, run.dos, end, run.screen
