#!/usr/bin/env python3
"""T160: the differential oracle - the original's week from any One-Nil 96 save (F160).

    from oracle import Oracle
    o = Oracle(save_bytes)          # the save loaded into the pinned post-load state
    image, info = o.week()          # one week of the original; image is the state as a save

The load, as the listing gives it (1B55:0CF2): 0C3A(1,1) reads the save; 0730(0) reads the league
file it names (F03 R01-R20); 0C3A(1,0) reads the save's 28 blocks again (1B55:091D's sequence,
tools/data/save.py BLOCKS). After it, memory is the league file overlaid by the save's blocks;
nothing is derived from them (0BA1 runs only for a new game). So a save is loaded by writing its
blocks over the state of a game the original loaded with the same league file: START, the end
savestate of T04-load-r0001 (F04; it loaded the shipped SAVE1.1-0 with ENGL-95.DAT). Every 96 save
of the corpus names ENGL-95.DAT (F156); a save naming another league file is refused.

A week is match.Week's loop (F06, F08): PLAY NEXT GAME, Continue and No through to the main menu
after the week. F08: a week is a function of the game state - three DOSBox-X sessions from one
state played identical weeks - so the oracle's week is the original's for that state and those
inputs. Captures take the capture lock (CLAUDE.md rule 18): the caller holds .cache/capture.lock.

The images hold original bytes: they stay under .cache (rule 14); records hold digests.
"""
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tools" / "data"))
import match  # noqa: E402
import save  # noqa: E402

# Screens on which the original waits for an input match.Week does not give (a team change): the
# oracle stops there rather than loop. T160's chain: league-one-verified's week 7, where the
# pre-match screen answers PLAY GAME with this line and returns.
NEEDS_INPUT = ("has an ineligible player in the first team", "has insufficient players")

# match.Week's default of 60 key waits is too few for a match in which an injured player of the
# human club stays on: the original offers a SUBSTITUTION OPPORTUNITY every few minutes, and the
# oracle (which does not substitute) answers each with a key (T160: league10's week 24).
MAX_KEY_WAITS = 600

START = "cf7eb2d04211ba883219dc2418b60410ff0fdd473eeb5d40698288414905779f"   # T04-load-r0001's end
LEAGUE_HEADER = 3            # R24/R25: the save's first three bytes name the league file (F03, F156)
WEEK = 144042                # the game state's byte 0 in the file (R32)


class NeedsInput(Exception):
    """The original waits for an input the oracle does not give (NEEDS_INPUT): the human acts here."""


def sha(b):
    return hashlib.sha256(b).hexdigest()


class Oracle:
    def __init__(self, save_bytes, start=None, team_policy=None):
        if team_policy not in (None, "first-eligible-remaining-v1", "first-eligible-remaining-v2"):
            raise ValueError(f"unknown declared team policy: {team_policy}")
        self.team_policy = team_policy
        if len(save_bytes) != save.SIZE:
            raise ValueError(f"a 96 save is {save.SIZE} bytes, not {len(save_bytes)}")
        path, data = match.find_state(START)
        if sha(data) != START:
            raise ValueError(f"{path} is not the pinned start state")
        self.w = match.Week(data)
        self.g = self.w.g
        league = self.w.files_at_start["ENGL-95.DAT"]
        loaded = self.image()
        if loaded[:LEAGUE_HEADER] != save_bytes[:LEAGUE_HEADER]:
            raise ValueError("the save names another league file than the start state's "
                             f"({save_bytes[:LEAGUE_HEADER].hex()} != {loaded[:LEAGUE_HEADER].hex()})")
        if league[:LEAGUE_HEADER] != loaded[:LEAGUE_HEADER]:
            raise ValueError("the game folder's ENGL-95.DAT is not the league file the state loaded")
        self.inject(save_bytes)
        if self.image() != bytes(save_bytes):
            raise ValueError("the injected state does not read back as the save")
        self.draws_before = 0

    def _addr(self, dest):
        off = int(dest.strip("[]").split(":")[1], 16)
        return self.g.far(off) if dest.startswith("[") else self.g.DS * 16 + off

    def inject(self, raw):
        o = 0
        for dest, size in save.BLOCKS:
            self.g.put(self._addr(dest), bytes(raw[o:o + size]))
            o += size

    def image(self):
        """The state as a save: the 28 blocks in 1B55:091D's order, as F7 would write them."""
        return b"".join(bytes(self.g.mem(self._addr(d), s)) for d, s in save.BLOCKS)

    def week(self):
        """Play one week to the main menu after it; return (image, info)."""
        w = self.w
        w.started = w.finished = False
        w.board = None
        w.screen_i = w.run_on = 0
        start = len(w.events)
        def stop_on_input(week):
            text = week.g.screen().text()
            for line in text.splitlines():
                if any(m in line for m in NEEDS_INPUT):
                    raise NeedsInput(line.strip())
        selections = []
        while True:
            try:
                w.play(max_screens=MAX_KEY_WAITS, on_boundary=stop_on_input)
                break
            except NeedsInput as error:
                if self.team_policy is None:
                    raise
                import team_selection
                selections.append(team_selection.repair(self, str(error)))
        img = self.image()
        screens = [e for e in w.events[start:] if e["kind"] == "screen"]
        info = {"week": img[WEEK], "draws": w.draws - self.draws_before, "key_waits": len(screens),
                "actions": [e.get("action") for e in screens],
                "result": match.result(w.board) if w.board else None,
                "unsupported": len(self.g.unsupported), "image_sha256": sha(img),
                "team_selections": selections}
        self.draws_before = w.draws
        return img, info
