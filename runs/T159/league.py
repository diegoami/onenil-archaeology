#!/usr/bin/env python3
"""T159: the league state of a One-Nil 96 save - the table, the results, the form (F159).

On T156's world loader. Every offset is F03's; every rule cites the listing (findings/F159.md):

  R29 [DS:D7C6] 176 x 12 at 101098: the table row, written by 1B55:2301 and 1B55:223F:
      +0 played, +1 points, +2 home wins, +3 away wins, +4 home draws, +5 away draws,
      +6 home losses, +7 away losses, +8 word goals for, +10 word goals against
  R30 [DS:D7CA] 176 x 174 at 103210: the calendar, week w (1..58) at 3*(w-1): the kind
      (DS:A26A's), the opponent, and a byte whose low nibble is the venue (1 = the listed,
      home club; F158) and high nibble the status (4 = played, 0AB9:E6D7)
  R31 [DS:D7CE] 176 x 58 at 133834: week w's score byte at w-1, held by the listed club: low
      nibble its goals, high nibble the opponent's (1B55:2301 through 232A:01E3)
  R32 game state: the form rows, club at +0x2F + 4*division + row, count at +0x43 + ...
      (rows 1..4; F153, F158)
  R33 DS:D7D6: the table order, sixteen per division (F41); R28 byte 0x36 the position
  R40 [DS:DCC0] 176 x 46 at 146351: the form counters at +0xD (consecutive wins), +0xF
      (consecutive defeats), +0x11 (games without a win), +0x13 (games without defeat), and
      their season bests at +0xC, +0xE, +0x10, +0x12 (1B55:223F, 1B55:210F)
  R50 DS:DCE0 at 176389: the points a win adds (1B55:22C9)
"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'T156'))
import world  # noqa: E402

R28, R32, R33, R37 = world.R28, world.R32, world.R33, world.R37
R29, R30, R31, R40, R50 = 101098, 103210, 133834, 146351, 176389
WEEKS = 58
LEAGUE = 0                                   # the calendar kind of a league match (DS:0F30)
PLAYED = 4                                   # the status nibble after a match
ROW_FIELDS = ('P', 'Pts', 'HW', 'AW', 'HD', 'AD', 'HL', 'AL', 'F', 'A')
CATEGORIES = ('Consecutive wins', 'Consecutive defeats', 'Games without a win',
              'Games without defeat')        # the panel's order (F153); row 1..4
COUNTERS = (0xD, 0xF, 0x11, 0x13)            # in that order; the bests one byte below
FINALS = (37, 51, 57)                        # 01EF:4F56-4F60


def step_counters(c, gf, ga):
    """1B55:223F and the draw path 23D9-24A1: one league result on the four counters."""
    if gf > ga:
        return [c[0] + 1, 0, 0, c[3] + 1]
    if gf < ga:
        return [0, c[1] + 1, c[2] + 1, 0]
    return [0, 0, c[2] + 1, c[3] + 1]


def s8(x):
    """The signed low byte of a 16-bit difference (F41's comparator)."""
    x &= 0xFF
    return x - 256 if x > 127 else x


class State:
    def __init__(self, w: world.World):
        self.w, self.b = w, w.save

    # --- the records ---------------------------------------------------------
    def week(self):
        return self.w.week()

    def points_per_win(self):
        return self.b[R50]

    def row(self, c):
        o = R29 + 12 * (c - 1)
        return dict(zip(ROW_FIELDS, list(self.b[o:o + 8]) + list(struct.unpack_from('<2H', self.b, o + 8))))

    def entry(self, c, w):
        o = R30 + 174 * (c - 1) + 3 * (w - 1)
        kind, opp, v = self.b[o:o + 3]
        return kind, opp, v & 0x0F, v >> 4

    def score(self, c, w):
        return self.b[R31 + 58 * (c - 1) + w - 1]

    def counters(self, c):
        o = R40 + 46 * (c - 1)
        return [self.b[o + k] for k in COUNTERS]

    def bests(self, c):
        o = R40 + 46 * (c - 1)
        return [self.b[o + k - 1] for k in COUNTERS]

    def form_rows(self, division):
        g = R32
        return [(self.b[g + 0x2F + 4 * division + r], self.b[g + 0x43 + 4 * division + r])
                for r in range(1, 5)]

    def order(self):
        return list(self.b[R33:R33 + world.CLUBS])

    def position(self, c):
        return self.b[R28 + 62 * (c - 1) + 0x36]

    def division(self, c):
        return self.w.division(c)

    def humans(self):
        return {h for h in self.w.humans() if h}

    # --- derived from the records ----------------------------------------------
    def league_clubs(self):
        return [c for c in range(1, world.CLUBS + 1)
                if any(self.entry(c, w)[0] == LEAGUE and self.entry(c, w)[1] for w in range(1, WEEKS + 1))]

    def played(self, c, w):
        kind, opp, _, status = self.entry(c, w)
        return kind == LEAGUE and opp != 0 and status == PLAYED

    def result(self, c, w):
        """(goals for, goals against, home) of club c's league match in week w: the score byte
        is the listed club's (venue nibble 1), its low nibble the listed club's goals."""
        _, opp, venue, _ = self.entry(c, w)
        home = venue == 1
        s = self.score(c, w) if home else self.score(opp, w)
        lo, hi = s & 0x0F, s >> 4
        return (lo, hi, True) if home else (hi, lo, False)

    def league_rounds(self):
        return [w for w in range(1, self.week() + 1)
                if any(self.played(c, w) for c in self.league_clubs())]

    # --- the listing's rules ----------------------------------------------------
    def rebuild_row(self, c, before=WEEKS + 1, ppw=None, result=None):
        """1B55:2301/223F over every played league week before `before`."""
        ppw = self.points_per_win() if ppw is None else ppw
        result = result or self.result
        r = dict.fromkeys(ROW_FIELDS, 0)
        for w in range(1, before):
            if not self.played(c, w):
                continue
            gf, ga, home = result(c, w)
            r['P'] += 1
            r['F'] += gf
            r['A'] += ga
            if gf > ga:
                r['HW' if home else 'AW'] += 1
                r['Pts'] += ppw
            elif gf == ga:
                r['HD' if home else 'AD'] += 1
                r['Pts'] += 1
            else:
                r['HL' if home else 'AL'] += 1
        return r

    def rebuild_counters(self, c, before=WEEKS + 1, since=1):
        """The four counters and their season bests (1B55:210F's maxima) over the played
        league weeks since..before."""
        cnt, best = [0, 0, 0, 0], [0, 0, 0, 0]
        for w in range(since, before):
            if self.played(c, w):
                gf, ga, _ = self.result(c, w)
                cnt = step_counters(cnt, gf, ga)
                best = [max(a, b) for a, b in zip(best, cnt)]
        return cnt, best

    def sort_key(self, row):
        """F41: points, then the signed low byte of F-A, then F; descending."""
        return (row['Pts'], s8(row['F'] - row['A']), row['F'])

    def flagged(self, c, week):
        """Byte 0x3A as 01EF:4F00-4F7D sets it before week `week`: a human club, or a finalist
        of the week after (kind 3, 4 or 6 in a final week)."""
        if c in self.humans():
            return True
        nxt = week + 1
        return nxt in FINALS and self.entry(c, nxt)[0] in (3, 4, 6)

    def rebuild_form_rows(self, division, week, start_order=None, strict=True, counters_since=1,
                          reverse=False, away_first=False):
        """F158: the rows rebuilt during league round `week`, the fixtures processed in
        0AB9:EAB6's passes (flagged first), each in 1B55:421A's list order - the home clubs in
        the round-start D7D6 order - home club then away club, a row taken only by a strictly
        greater count (strict=False, reverse=True, away_first=True and counters_since=week are
        the alternatives the checker's mutations try). Without start_order the order is F41's on the table before the round;
        a row whose holder depends on equal sort keys is returned as undecided (None)."""
        clubs = [c for c in self.league_clubs() if self.division(c) == division]
        before = {c: self.rebuild_row(c, week) for c in clubs}
        if start_order is None:
            listed = sorted(clubs, key=lambda c: self.sort_key(before[c]), reverse=True)
            key_of = {c: self.sort_key(before[c]) for c in clubs}
        else:
            listed = [c for c in start_order if c in clubs]
            key_of = {c: i for i, c in enumerate(listed)}      # a known order: all distinct
        if reverse:
            listed = listed[::-1]
        fixtures = [(h, self.entry(h, week)[1]) for h in listed
                    if self.entry(h, week)[1] and self.entry(h, week)[2] == 1
                    and self.entry(h, week)[0] == LEAGUE]
        shown = [f for f in fixtures if self.flagged(f[0], week) or self.flagged(f[1], week)]
        passes = [shown, [f for f in fixtures if f not in shown]]
        cnt = {c: self.rebuild_counters(c, week, counters_since)[0] for c in clubs}
        rows, fixture_of = [(0, 0)] * 4, {}
        for p, fx in enumerate(passes):
            for h, a in fx:
                gf, ga, _ = self.result(h, week)
                cnt[h], cnt[a] = step_counters(cnt[h], gf, ga), step_counters(cnt[a], ga, gf)
                fixture_of[h] = fixture_of[a] = (p, h)
                for c in ((a, h) if away_first else (h, a)):
                    for i in range(4):
                        v = cnt[c][i]
                        if v > rows[i][1] or (not strict and v and v >= rows[i][1]):
                            rows[i] = (c, v)
        out = []
        for i in range(4):
            tied = {fixture_of[c] for c in clubs if c in fixture_of and cnt[c][i] == rows[i][1]}
            keys = [(p, key_of[h]) for p, h in tied]
            out.append(None if rows[i][1] and len(keys) != len(set(keys)) else rows[i])
        return out
