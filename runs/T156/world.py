#!/usr/bin/env python3
"""T156: the world loader - every club and player of a One-Nil 96 save (F156).

Reads a save and its league file through F03's layouts (F05 confirmed the
save's 28 blocks byte for byte in memory after a load). Nothing here is fitted:
every offset is F03's and every rule cites the listing (findings/F156.md).

League file (F03 R01-R20, read in order; N is R04's word):
  R06 club names, 176 string[15] at 118
  R12 player-name pool, N+1 bytes; R13 3922 offset words (player k is
      pool[w[k]:w[k+1]] - the lookup 1B55:44DC reads [DS:D7A6]/[DS:D7A2])
  R14 one byte per player: the initial letter; R15 one byte per player
Save (F03 R24-R51, fixed offsets):
  R26 [DS:D7BA] 3921 x 8 at 3: byte 0 the club id, byte 7 the position group
      (0 = goalkeeper, F152)
  R27 [DS:D7BE] 3921 x 15 at 31371: byte 5 the count the top-scorers panel
      draws (sub_1C5B); word +2 incremented beside it (0AB9:50D6)
  R28 [DS:D7C2] 176 x 62 at 90186: words 0..19 the club's squad list,
      byte 0x37 the division
  R32 [DS:D7D2] the 247-byte game state at 144042: byte 0 the week;
      +0x58 and +0x80 twenty-word lists sub_4694 reads for the human clubs
  R33 DS:D7D6 at 144289: 176 club ids, sixteen per division block
  R37 DS:DCBA at 144577: the human club ids (DCBA, DCBB)
  R46 [DS:D7AA] at 171652: the initials as the save holds them
"""
import struct
from pathlib import Path

PLAYERS = 3921          # entry 0 unused (F03 item 4)
CLUBS = 176

SAVE_SIZE = 194426
R26, R27, R28 = 3, 31371, 90186
R32, R33, R37, R46 = 144042, 144289, 144577, 171652


class League:
    def __init__(self, data: bytes):
        self.data = data
        n = struct.unpack_from('<H', data, 4)[0]
        self.pool_at = 16299                       # R12: 6+112+2816+176+176+1001+11011+1001
        self.offsets_at = self.pool_at + n + 1      # R13
        self.initials_at = self.offsets_at + 2 * 3922  # R14
        self.offsets = struct.unpack_from('<3922H', data, self.offsets_at)

    def club_name(self, club: int) -> str:
        at = 118 + 16 * (club - 1)
        return self.data[at + 1:at + 1 + self.data[at]].decode('latin1')

    def surname(self, player: int) -> str:
        w = self.offsets
        return self.data[self.pool_at + w[player]:self.pool_at + w[player + 1]].decode('latin1')


class World:
    def __init__(self, save: bytes, league: League):
        if len(save) != SAVE_SIZE:
            raise ValueError(f'a 96 save is {SAVE_SIZE} bytes, not {len(save)}')
        self.save, self.league = save, league

    # --- the records -------------------------------------------------------
    def week(self) -> int:
        return self.save[R32]

    def club_of(self, p: int) -> int:
        return self.save[R26 + 8 * p]

    def group(self, p: int) -> int:
        return self.save[R26 + 8 * p + 7]

    def count(self, p: int) -> int:
        return self.save[R27 + 15 * p + 5]

    def initial(self, p: int) -> str:
        return chr(self.save[R46 + p])

    def name(self, p: int) -> str:
        return self.league.surname(p)

    def squad_list(self, c: int) -> list:
        return list(struct.unpack_from('<20H', self.save, R28 + 62 * (c - 1)))

    def division(self, c: int) -> int:
        return self.save[R28 + 62 * (c - 1) + 0x37]

    def humans(self) -> tuple:
        return self.save[R37], self.save[R37 + 1]

    def human_list(self, which: int) -> list:
        return list(struct.unpack_from('<20H', self.save, R32 + (0x58, 0x80)[which]))

    def members(self, c: int) -> set:
        return {p for p in range(1, PLAYERS) if self.club_of(p) == c}

    def players(self) -> list:
        return [p for p in range(1, PLAYERS) if self.club_of(p)]

    # --- the top-scorers table (sub_4694, 1B55:4694) -------------------------
    def top_scorers(self, block_start: int) -> tuple:
        """The division table sub_4694 builds for the sixteen clubs at D7D6
        positions block_start..block_start+15: each club's squad list (and,
        for a human club, its game-state list) pushed through sub_463B -
        nonzero ids whose group is not 0 - then sub_455D's quicksort,
        descending on the +5 count, and the first twenty copied to the
        division's row table (D5AC + division*40). Returns (division, ids)."""
        order = self.save[R33:R33 + CLUBS]
        human, human2 = self.humans()
        rows = [None]                                   # D1DA is 1-based

        def push(words):                                # sub_463B
            for p in words:
                if p and self.group(p) != 0:
                    rows.append(p)                      # sub_453D
        for i in range(block_start, block_start + 16):
            c = order[i - 1]
            push(self.squad_list(c))
            if c == human:
                push(self.human_list(0))
            elif c == human2:
                push(self.human_list(1))
        if len(rows) > 1:
            self._quicksort(rows, 1, len(rows) - 1)
        return self.division(order[block_start - 1]), rows[1:21]

    def _quicksort(self, a, lo, hi):                    # sub_455D
        i, j = lo, hi
        pivot = self.count(a[(lo + hi) >> 1])
        while True:
            while self.count(a[i]) > pivot:
                i += 1
            while self.count(a[j]) < pivot:
                j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1
            if i > j:
                break
        if lo < j:
            self._quicksort(a, lo, j)
        if i < hi:
            self._quicksort(a, i, hi)


def load(save_path: Path, league_path: Path) -> World:
    return World(Path(save_path).read_bytes(), League(Path(league_path).read_bytes()))
