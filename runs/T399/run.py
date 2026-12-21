#!/usr/bin/env python3
"""T399: the club browser of a new game as the original runs it, against F319's reading (the places' order, the choice) and F315's call order.

    python3 runs/T399/run.py --run [--set ID ...]    append one row per answer set not yet recorded (takes .cache/capture.lock, rule 18)
    python3 runs/T399/run.py --check                  the record's consistency (public; with the originals the first row repeated)

The harness is T323's (match.Week over guest.Guest from the pinned title state, keys only). At the club browser (mode 0 of `0006:07A1`) the row records the places the sort gave (`DS:D7D5 + i`, as club
names read through the names table `DS:D7B2`), the club the screen shows after each key, and after the choice the bytes `DS:DCB9 .. DCBD` and the game record's first byte. Nothing but names, numbers and digests
is recorded (rule 14).
"""
import argparse
import fcntl
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t323_run', ROOT / 'runs/T323/run.py')
T323 = importlib.util.module_from_spec(spec)
sys.modules['t323_run'] = T323
spec.loader.exec_module(T323)
RECORD = HERE / 'browser-r0001.jsonl'
SCHEMA = 'browser-oracle/1'
SETS = T323.SETS + [
    {"id": "D", "league": "ENGL-95.DAT", "season": "ENGLAND 1994/95", "players": "ONE", "division": "DIVISION TWO", "club": None, "manager": "default", "nationality": "ENGLAND"},
]


def club_name(g, number):
    base = g.far(0xD7B2)
    raw = g.mem(base + 16 * (number - 1), 16)
    return raw[1:1 + raw[0]].decode('latin-1')


def places(g):
    """The places the sort gave: the club number of each place (`DS:D7D5 + i`), names read through the names table; the list ends at the first zero."""
    out = []
    for i in range(1, 0xB1):
        n = g.rd(0xD7D5 + i, 1)
        if n == 0:
            break
        out.append(n)
    return out


class Browser(T323.NewGame):
    def play(self):
        d, g = self.declared, self.g
        if not g.run(max_steps=400_000_000):
            raise T323.RunError('the title state does not reach a key wait')
        sc = g.screen()
        sc = self.press('n', 'load question: no, a new game')
        sc = self.press('Return', 'game name: the default')
        sc = self.until(sc, self.highlighted_is(d['season']), 'Down', 'season list')
        sc = self.press('Return', 'season')
        sc = self.press('Return', 'players: ONE')
        self.expect(sc, 'Select your team, player 1', 'club browser')
        self.order = places(g)
        self.order_names = [club_name(g, n) for n in self.order]
        self.shown = [(T323.division_of(sc), T323.club_of(sc))]
        want = d['division']
        for _ in range(T323.MAX_PRESSES):
            if T323.division_of(sc) == want:
                break
            sc = self.press('Right', 'division')
            self.shown.append((T323.division_of(sc), T323.club_of(sc)))
        if d['club'] is None:                                  # a set with no declared club: the first club of the division
            d['club'] = T323.club_of(sc)
        for _ in range(T323.MAX_PRESSES):
            if T323.club_of(sc) == d['club']:
                break
            sc = self.press('Down', 'club')
            self.shown.append((T323.division_of(sc), T323.club_of(sc)))
        self.screen_club = T323.club_of(sc)
        self.before = bytes(g.mem(g.DS * 16 + 0xDCB9, 5))
        sc = self.press('Return', 'club: ' + d['club'])
        self.after = bytes(g.mem(g.DS * 16 + 0xDCB9, 5))
        self.game_bytes = list(g.mem(g.far(0xD7D2), 8))
        return sc


def run_set(declared):
    declared = dict(declared)
    ng = Browser(declared)
    ng.play()
    g = ng.g
    chosen = [n for n in ng.after if n]
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'declared': {k: declared[k] for k in ('id', 'season', 'division', 'club')}, 'start_state_sha256': T323.STATE,
            'places': ng.order, 'place_names': ng.order_names, 'shown': ng.shown, 'screen_club': ng.screen_club,
            'manager_clubs_before': list(ng.before), 'manager_clubs_after': list(ng.after), 'game_bytes_0_to_7': ng.game_bytes,
            'chosen_names': [club_name(g, n) for n in chosen]}


def recorded():
    return [json.loads(line) for line in RECORD.read_text().splitlines() if line.strip()] if RECORD.exists() else []


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--run', action='store_true')
    p.add_argument('--set', action='append')
    a = p.parse_args()
    if a.run:
        done = {r['declared']['id'] for r in recorded()}
        lock = T323.locked()
        try:
            for s in SETS:
                if (a.set and s['id'] not in a.set) or s['id'] in done:
                    continue
                row = run_set(s)
                with open(RECORD, 'a') as f:
                    f.write(json.dumps(row) + '\n')
                print('recorded', s['id'], row['screen_club'], row['manager_clubs_after'], row['chosen_names'], flush=True)
        finally:
            fcntl.flock(lock, fcntl.LOCK_UN)


if __name__ == '__main__':
    main()
