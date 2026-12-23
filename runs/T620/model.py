"""T620: a plain model of the store of a league result, `1B55:2301` with `223F`, `210F` and `20B1`.

A club `c` (1-based) has a 12-byte table row, a 46-byte form record and a 62-byte club record. A table row is: +0 played, +1 points, +2/+3 wins home/away,
+4/+5 draws home/away, +6/+7 losses home/away, +8 goals for (word), +10 goals against (word). A form record holds the running counters at +0xD (wins in a row),
+0xF (defeats in a row), +0x11 (games without a win), +0x13 (games without defeat), each with its season best one byte below.
"""
WINS, DEFEATS, NO_WIN, NO_DEFEAT = 0x0D, 0x0F, 0x11, 0x13


class World:
    def __init__(self, ds, regions):
        self.ds = bytearray(ds)
        self.r = {name: bytearray(data) for name, data in regions.items()}

    def get(self, region, at):
        return self.r[region][at & 0xFFFF]

    def put(self, region, at, value):
        self.r[region][at & 0xFFFF] = value & 0xFF

    def add(self, region, at, value):
        self.put(region, at, self.get(region, at) + value)

    def add_word(self, region, at, value):
        total = self.get(region, at) + 256 * self.get(region, at + 1) + value
        self.put(region, at, total)
        self.put(region, at + 1, total >> 8)


def row(club):
    return 12 * (club - 1)


def form(club):
    return 46 * (club - 1)


def club_record(club):
    return 62 * (club - 1)


def store_2301(w, club, week):
    score = w.get('results', 58 * (club - 1) + week - 1)
    home, away = score & 0x0F, score >> 4
    opponent = w.get('schedule', 174 * (club - 1) + 3 * (week - 1) + 1)
    for side in (club, opponent):
        w.add('table', row(side), 1)
    for side, scored, conceded in ((club, home, away), (opponent, away, home)):
        w.add_word('table', row(side) + 8, scored)
        w.add_word('table', row(side) + 10, conceded)
    if home == away:
        draw(w, club, opponent)
    else:           # the more goals first: (goals, the club, its venue 1 home or 2 away)
        winner, loser = sorted(((home, club, 1), (away, opponent, 2)), reverse=True)
        win_223f(w, winner[1], winner[2], loser[1], loser[2])
    for side in (club, opponent):
        records_210f(w, side)


def win_223f(w, winner, winner_venue, loser, loser_venue):
    w.add('form', form(winner) + WINS, 1)
    w.add('form', form(winner) + NO_DEFEAT, 1)
    w.put('form', form(winner) + NO_WIN, 0)
    w.put('form', form(winner) + DEFEATS, 0)
    w.add('form', form(loser) + DEFEATS, 1)
    w.add('form', form(loser) + NO_WIN, 1)
    w.put('form', form(loser) + WINS, 0)
    w.put('form', form(loser) + NO_DEFEAT, 0)
    w.add('table', row(winner) + 1 + winner_venue, 1)
    w.add('table', row(winner) + 1, w.ds[0xDCE0])
    w.add('clubs', club_record(winner) + 0x35, 2)
    w.add('table', row(loser) + 5 + loser_venue, 1)


def draw(w, club, opponent):
    for side, drawn_at in ((club, 4), (opponent, 5)):
        w.add('form', form(side) + NO_DEFEAT, 1)
        w.add('form', form(side) + NO_WIN, 1)
        w.put('form', form(side) + DEFEATS, 0)
        w.put('form', form(side) + WINS, 0)
        w.add('table', row(side) + drawn_at, 1)
        w.add('table', row(side) + 1, 1)
        w.add('clubs', club_record(side) + 0x35, 1)


def records_210f(w, club):
    for counter in (WINS, DEFEATS, NO_WIN, NO_DEFEAT):
        best = form(club) + counter - 1
        w.put('form', best, max(w.get('form', best), w.get('form', form(club) + counter)))
    division = w.get('clubs', club_record(club) + 0x37)
    division -= 256 * (division >> 7)               # a signed byte
    for slot, counter in enumerate((WINS, DEFEATS, NO_WIN, NO_DEFEAT)):
        value = w.get('form', form(club) + counter)
        if value > w.get('game', 0x44 + 4 * division + slot):
            w.put('game', 0x30 + 4 * division + slot, club)         # 20B1
            w.put('game', 0x44 + 4 * division + slot, value)
