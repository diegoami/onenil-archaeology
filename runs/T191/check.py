#!/usr/bin/env python3
"""T191: the slot refill 1B55:6170 with 5B7E, 5E5C and 5C2F (F188).

    python3 runs/T191/check.py --check       the listing and tables, then (with .cache) the refilled players of the saves
    python3 runs/T191/check.py --record      write refill-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F188 cites are present.
2. The tables (committed, static/1-0-exe/data): the age bases DS:1312 (21, 24), the name-class table DS:12E2, the rating
   tables of T189.
3. The states (private, .cache/saves; rule 14): a player whose 8-byte record is empty in one of the nine season-1 games
   and present in the next game of the lineage was made by 6170. For each:
   S1 his id is the first id with an empty record in the three id blocks of his club (the bytes +0x3B..+0x3D of the club
      record, in order, 20 ids a block), as the game before had them (5B7E);
   S2 byte +0 is the club, +6 equals +7 (the position argument: 0, a goalkeeper, in the four witnessed);
   S3 the age is `DS:1312[kp] + random(2) - random(3)`: in 22..25 for a goalkeeper;
   S4 byte +2 is `DS:12CE[kp] + rb - ra` raised to age - 6 (535B): within the window it allows;
   S5 byte +3 is 0x100 minus the club's rank byte +0x33 (the rank is constant within a season, F180) and byte +4 is
      5284's value from them; 15-byte +9 equals it; bit 0 of 15-byte +0xB is `+4 > 0xB4`;
   S6 the name-class byte `[DS:D7AA] + id` is one of the entries of DS:12E2.
Records hold digests and counts (rule 14).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t189_check', ROOT / 'runs/T189/check.py')
T189 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T189)
DS, P8, P15, CLUB, GAME = T189.DS, T189.P8, T189.P15, T189.CLUB, T189.GAME
NAMES = T189.OFF['[DS:D7AA]']
RECORD = HERE / 'refill-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_09.asm', '6177', 'call 0x5b7e'),
    ('seg_1B55_09.asm', '617D', 'call 0x5e5c'),
    ('seg_1B55_09.asm', '618B', 'mov byte ptr es:[di], dl'),
    ('seg_1B55_09.asm', '61A0', 'call far 24BC:0222'),
    ('seg_1B55_09.asm', '61B5', 'call far 24BC:0222'),
    ('seg_1B55_09.asm', '61D2', 'mov word ptr es:[di - 2], dx'),
    ('seg_1B55_09.asm', '61EB', 'mov byte ptr es:[di], al'),
    ('seg_1B55_09.asm', '61F1', 'mov byte ptr es:[di + 7], al'),
    ('seg_1B55_09.asm', '61F8', 'mov byte ptr es:[di + 6], al'),
    ('seg_1B55_09.asm', '61FE', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '6206', 'mov byte ptr es:[di + 5], al'),
    ('seg_1B55_09.asm', '620C', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '6214', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '622B', 'mov al, byte ptr [di + 0x1312]'),
    ('seg_1B55_09.asm', '6241', 'call 0x535b'),
    ('seg_1B55_09.asm', '6259', 'sub ax, dx'),
    ('seg_1B55_09.asm', '625B', 'add ax, 0x50'),
    ('seg_1B55_09.asm', '6261', 'mov byte ptr es:[di + 3], al'),
    ('seg_1B55_09.asm', '6269', 'call 0x5284'),
    ('seg_1B55_09.asm', '626F', 'call 0x5c2f'),
    ('seg_1B55_09.asm', '6276', 'call 0x6557'),
    ('seg_1B55_09.asm', '627D', 'call 0x53fb'),
    ('seg_1B55_09.asm', '5BAD', 'mov al, byte ptr es:[di + 0x3a]'),
    ('seg_1B55_09.asm', '5BB4', 'imul ax, ax, 0x14'),
    ('seg_1B55_09.asm', '5BD6', 'cmp byte ptr es:[di], 0'),
    ('seg_1B55_09.asm', '5BDC', 'mov ax, word ptr [bp - 4]'),
    ('seg_1B55_09.asm', '5BF6', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '5BFB', 'dec ax'),
    ('seg_1B55_09.asm', '5C14', 'cmp word ptr [bp - 6], 0xdc0'),
    ('seg_1B55_09.asm', '5C45', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '5C4D', 'mov byte ptr es:[di + 6], al'),
    ('seg_1B55_09.asm', '5C53', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '5C58', 'add ax, 8'),
    ('seg_1B55_09.asm', '5C5E', 'mov byte ptr es:[di + 7], al'),
    ('seg_1B55_09.asm', '5C66', 'mov byte ptr es:[di + 8], al'),
    ('seg_1B55_09.asm', '5E60', 'mov al, byte ptr [0x12e2]'),
    ('seg_1B55_09.asm', '5E66', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '5E6D', 'mov al, byte ptr [di + 0x12e2]'),
]
LINE = re.compile(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*([a-z].*?)\s*$')


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    errs = []
    if [DS[0x1312 + i] for i in range(2)] != [21, 24]:
        errs.append('DS:1312')
    n = DS[0x12E2]
    if n != 21 or DS[0x12E3] != 65 or DS[0x12E2 + n] != 87:
        errs.append('DS:12E2')
    return errs


def first_free_id(p8_first, blocks):
    """1B55:5B7E (5B96-5BF1): the first empty record of the club's three id blocks, in order; None when all 60 are used
    (the routine then draws random(0xDC0) - 1 and scans upwards, wrapping to 1)."""
    for b in blocks:
        for k in range(1, 21):
            pid = (b - 1) * 20 + k
            if p8_first(pid) == 0:
                return pid
    return None


def fallback_id(p8_first, start):
    """5B7E 5BF3-5C25: from `start` = random(0xDC0) - 1 scan upwards for an empty record; past 0xDC0 go back to 1."""
    pid = start
    while p8_first(pid) != 0:
        pid += 1
        if pid > 0xDC0:
            pid = 1
    return pid


def age_window(keeper):
    t = DS[0x1312 + keeper]
    return t + 1 - 3, t + 2 - 1          # + random(2) - random(3)


def rating_window(keeper, age):
    base = DS[0x12CE + keeper]
    lo, hi = base + 1 - 3, base + 3 - 1  # + rb - ra, both random(3)
    return max(lo, age - 6), max(hi, age - 6)


def refilled(gs):
    """(previous game, game, id) for every id empty in a game and present in the next one."""
    out = []
    for (n0, i0), (n1, i1) in zip(gs, gs[1:]):
        for pid in range(1, 3921):
            if not any(i0[P8 + 8 * pid:P8 + 8 * pid + 8]) and any(i1[P8 + 8 * pid:P8 + 8 * pid + 8]):
                out.append((n0, i0, n1, i1, pid))
    return out


def check_player(i0, i1, pid):
    """The relations S1..S6 for one refilled id; returns the list of failed names."""
    q = i1[P8 + 8 * pid:P8 + 8 * pid + 8]
    w = i1[P15 + 15 * pid:P15 + 15 * pid + 15]
    c = q[0]
    rc0 = i0[CLUB + 62 * (c - 1):CLUB + 62 * c]
    rc1 = i1[CLUB + 62 * (c - 1):CLUB + 62 * c]
    bad = []
    if first_free_id(lambda i: i0[P8 + 8 * i], [rc0[0x3A + j] for j in (1, 2, 3)]) != pid:
        bad.append('S1')
    keeper = int(q[7] == 0)
    if q[6] != q[7]:
        bad.append('S2')
    lo, hi = age_window(keeper)
    if not lo <= q[1] <= hi:
        bad.append('S3')
    lo, hi = rating_window(keeper, q[1])
    if not lo <= q[2] <= hi:
        bad.append('S4')
    base = (0x100 - rc1[0x33]) & 0xFF
    v = T189.rating_after_age(q[1], q[2], base)
    if q[3] != base or q[4] != v or w[9] != v or (w[0xB] & 1) != int(v > 0xB4):
        bad.append('S5')
    if i1[NAMES + pid] not in {DS[0x12E2 + i] for i in range(1, DS[0x12E2] + 1)}:
        bad.append('S6')
    return bad


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T191 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T191 listing ok: {len(CITED)} cited instructions, the tables')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T191 states skipped: no saves under .cache (rule 14)')
        return
    found = refilled(gs)
    rows = {}
    for n0, i0, n1, i1, pid in found:
        bad = check_player(i0, i1, pid)
        if bad:
            raise SystemExit(f'T191 FAILED: {n1} id {pid}: {bad}')
        rows[f'{n1}:{pid}'] = {'before': sha(i0), 'after': sha(i1), 'club': i1[P8 + 8 * pid]}
    if not found:
        raise SystemExit('T191 FAILED: no refilled player in the saves')
    print(f'T191 ok: {len(found)} refilled players satisfy S1-S6')
    n0, i0, n1, i1, pid = found[0]
    m = bytearray(i1)
    m[P8 + 8 * pid + 3] ^= 1
    if not check_player(i0, bytes(m), pid):
        raise SystemExit('mutation NOT refused: a base rating')
    m = bytearray(i1)
    m[NAMES + pid] = 1
    if not check_player(i0, bytes(m), pid):
        raise SystemExit('mutation NOT refused: a name class')
    print('T191 ok: 2 changed copies refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['players'] != rows:
        raise SystemExit('T191 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T191', 'players': rows}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
