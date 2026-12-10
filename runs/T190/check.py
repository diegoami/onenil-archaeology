#!/usr/bin/env python3
"""T190: the formation row of a new game's players is the league file's club_block_c byte (F187 limit; F03 R16, F178).

    python3 runs/T190/check.py --check       the offset rule, then (with .cache) the week-4 save against the league file
    python3 runs/T190/check.py --record      write rows-r0001.json (append-only: refuses to overwrite)

F03 gives R16 at 58028 in ENGL-94. In ENGL-95 (66954 bytes, 30 more than ENGL-94's 66924: a longer player-name pool) the block
is the file's tail at `len - 8896` = 58058. For each club c, the formation row `DS:D885[c]` of `56E7` (T189's `position`) is the
byte there: T189's unique row inferred from the saved first eleven positions equals it for all 176 clubs, and every
non-transferred player's saved position byte +7 follows `position(row, k)` for slot `k` (week 4: all of them).
Records hold digests and counts (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t189_check', ROOT / 'runs/T189/check.py')
T189 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T189)

RECORD = HERE / 'rows-r0001.json'
SAVE = ROOT / '.cache/saves/interrupted-week-file/SAVE1.1-0'
LEAGUES = {'ENGL-94.DAT': 66924, 'ENGL-95.DAT': 66954}


def block_start(size):
    """The start of club_block_c: the tail of the file after the player pool (F03 R16 is at 58028 in the 66924-byte ENGL-94)."""
    return size - (66924 - 58028)


def formation_byte(lf, c):
    return lf[block_start(len(lf)) + c - 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    if block_start(66924) != 58028 or block_start(66954) != 58058:
        raise SystemExit('T190 FAILED: the offset rule')
    print('T190 offset rule ok: ENGL-94 58028, ENGL-95 58058')
    lf_path = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
    if not SAVE.exists() or not lf_path.exists():
        print('T190 states skipped: no save or league file under .cache (rule 14)')
        return
    lf, img = lf_path.read_bytes(), SAVE.read_bytes()
    if len(lf) != LEAGUES['ENGL-95.DAT']:
        raise SystemExit('T190 FAILED: the league file size')
    p8s = lambda i: img[T189.P8 + 8 * i:T189.P8 + 8 * i + 8]  # noqa: E731
    equal = positions = players = 0
    for c in range(1, 177):
        row = formation_byte(lf, c)
        equal += T189.club_row(p8s, c) == row
        for k in range(1, 21):
            q = p8s(20 * (c - 1) + k)
            if q[0] == c:
                players += 1
                positions += T189.position(row, k) == q[7]
    if equal != 176 or positions != players:
        raise SystemExit(f'T190 FAILED: rows {equal}/176, positions {positions}/{players}')
    print(f'T190 ok: the unique row of {equal}/176 clubs and the positions of {positions}/{players} players follow the file byte')
    # a changed copy: one club's row byte changed -> refused
    bad = bytearray(lf)
    bad[block_start(len(lf)) + 4] ^= 1
    if T189.club_row(p8s, 5) == formation_byte(bytes(bad), 5):
        raise SystemExit('mutation NOT refused')
    print('T190 ok: a changed file byte is refused')
    row = {'save_sha256': hashlib.sha256(img).hexdigest(), 'league_sha256': hashlib.sha256(lf).hexdigest(),
           'clubs_equal': equal, 'positions': positions, 'players': players}
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != row:
        raise SystemExit('T190 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T190', 'counts': row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
