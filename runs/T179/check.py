#!/usr/bin/env python3
"""T179: a computer club's match preparation, 1998:0C7A - the formation's roles overwrite byte +6 (F178).

    python3 runs/T179/check.py --check       the listing, then (with .cache) the week-56 and week-0 saves
    python3 runs/T179/check.py --record      write roles-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F178 cites are present.
2. The tables (committed, static/1-0-exe/data): `tab` at DS:93F7 (indexed by a club's formation index A) and the
   role rows at DS:9404 + 14*A + slot (slot 1..11).
3. The states (private, .cache): in both saves of the T61 session's season end, for every computer club:
   A = the league file's club_block_c byte of the club (F03 R16, DS:D886 + club - 1; file offset 58058 + club - 1),
   byte +0x39 of the club record = tab[A], and byte +6 of the 8-byte record of each of the slots 1..11 =
   the role row's entry for that slot. The human club's first eleven is not subject to it.
Records hold digests and counts (rule 14).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'data'))
import save  # noqa: E402

RECORD = HERE / 'roles-r0001.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
NAMES = ('post-league30', 'new-season')
CLUB_BLOCK_C = 58058            # league file: F03 R16 (58028) + the 30-byte file header T162 also adds
HUMANS = 144577
CODE = ROOT / 'static/1-0-exe/code'

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
P8, CLUB = OFF['[DS:D7BA]'], OFF['[DS:D7C2]']

CITED = [   # (file, the listing's line)
    ('seg_1998_02.asm', '0C93  9A 7A 0E 55 1B  call far 1B55:0E7A'),
    ('seg_1998_02.asm', '0C9C  E9 CF 00        jmp 0xd6e'),
    ('seg_1998_02.asm', '0CDB  26 C6 45 0A 00  mov byte ptr es:[di + 0xa], 0'),
    ('seg_1998_02.asm', '0CE0  83 7E FC 14     cmp word ptr [bp - 4], 0x14'),
    ('seg_1998_02.asm', '0CFE  8A 85 85 D8     mov al, byte ptr [di - 0x277b]'),
    ('seg_1998_02.asm', '0D06  8A 85 F7 93     mov al, byte ptr [di - 0x6c09]'),
    ('seg_1998_02.asm', '0D0C  E8 14 FF        call 0xc23'),
    ('seg_1998_02.asm', '0D20  9A 77 77 55 1B  call far 1B55:7777'),
    ('seg_1998_02.asm', '0D44  6B F8 0E        imul di, ax, 0xe'),
    ('seg_1998_02.asm', '0D49  8A 95 04 94     mov dl, byte ptr [di - 0x6bfc]'),
    ('seg_1998_02.asm', '0D64  26 88 55 06     mov byte ptr es:[di + 6], dl'),
    ('seg_1998_02.asm', '0D68  83 7E FC 0B     cmp word ptr [bp - 4], 0xb'),
    ('seg_1998_02.asm', '0C3E  26 88 45 39     mov byte ptr es:[di + 0x39], al'),
    ('seg_1998_02.asm', '0C6B  9A FB 53 55 1B  call far 1B55:53FB'),
    ('seg_0AB9_21.asm', 'E461  9A 7A 0C 98 19  call far 1998:0C7A'),
]
LINE = re.compile(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)\s*([a-z].*?)\s*$')


def listing(name):
    out = {}
    for ln in (CODE / name).read_text().splitlines():
        m = LINE.match(ln)
        if m:
            out[m.group(1)] = m.group(3)
    return out


def listing_errors():
    errs = []
    for name, line in CITED:
        want = LINE.match(line)
        if not want or listing(name).get(want.group(1)) != want.group(3):
            errs.append(f'{name}: {line}')
    return errs


def ds_bytes():
    out = {}
    for f in sorted((ROOT / 'static/1-0-exe/data').glob('ds_2864_0*.hex')):
        for line in f.read_text().splitlines():
            m = re.match(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)', line)
            if m and not line.startswith(';'):
                for i, b in enumerate(m.group(2).split()):
                    out[int(m.group(1), 16) + i] = int(b, 16)
    return out


DS = ds_bytes()


def tab(a):
    return DS[0x93F7 + a]


def role_row(a):
    return [DS[0x9404 + 14 * a + s] for s in range(1, 12)]


def rules(img, lf):
    """{rule: (checked, failing clubs)} on one save."""
    humans = {c for c in img[HUMANS:HUMANS + 2] if c}
    out = {'rec[0x39] = tab[A]': [0, []], 'slots 1..11 hold the role row of A': [0, []],
           'skipped: an empty slot among slots 1..11': [0, []]}
    for c in range(1, 177):
        if c in humans:
            continue
        a = lf[CLUB_BLOCK_C + c - 1]
        rec = img[CLUB + (c - 1) * 62:CLUB + c * 62]
        words = [int.from_bytes(rec[2 * k:2 * k + 2], 'little') for k in range(11)]
        checks = [('rec[0x39] = tab[A]', rec[0x39] == tab(a))]
        if all(words):                  # an empty slot writes its role into record 0 (F178): not attributable
            keys = [img[P8 + 8 * p + 6] for p in words]
            checks.append(('slots 1..11 hold the role row of A', keys == role_row(a)))
        else:
            out['skipped: an empty slot among slots 1..11'][0] += 1
        for rule, ok in checks:
            out[rule][0] += 1
            if not ok:
                out[rule][1].append(c)
    return {k: tuple(v) for k, v in out.items()}


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T179 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T179 listing ok: {len(CITED)} cited instructions; tab[1..3] = {[tab(i) for i in (1, 2, 3)]}, '
          f'role row 2 = {role_row(2)}')
    imgs = {n: SAVES / n / 'SAVE1.1-0' for n in NAMES}
    if not all(p.exists() for p in imgs.values()) or not LEAGUE.exists():
        print('T179 states skipped: no season-end saves or league file under .cache (rule 14)')
        return
    lf = LEAGUE.read_bytes()
    row = {'league_sha256': sha(lf), 'states': {}}
    for n, p in imgs.items():
        img = p.read_bytes()
        res = rules(img, lf)
        bad = {k: (len(v[1]), v[1][:5]) for k, v in res.items() if v[1]}
        if bad:
            raise SystemExit(f'T179 FAILED: {n}: {bad}')
        if res['skipped: an empty slot among slots 1..11'][0]:
            print(f'  {n}: {res["skipped: an empty slot among slots 1..11"][0]} clubs skipped (an empty slot)')
        m = bytearray(img)                          # mutation: one role byte of a computer club's first eleven
        c0 = next(c for c in range(1, 177) if c not in {x for x in img[HUMANS:HUMANS + 2] if x})
        w = int.from_bytes(img[CLUB + (c0 - 1) * 62 + 4:CLUB + (c0 - 1) * 62 + 6], 'little')
        m[P8 + 8 * w + 6] ^= 1
        if not rules(bytes(m), lf)['slots 1..11 hold the role row of A'][1]:
            raise SystemExit('mutation NOT refused: a role byte')
        row['states'][n] = {'sha256': sha(img), 'computer_clubs': res['rec[0x39] = tab[A]'][0]}
        print(f'  {n}: {res["rec[0x39] = tab[A]"][0]} computer clubs: byte +0x39 = tab[A] and slots 1..11 = the role row of A')
    print('T179 ok: both saves; a changed role byte is refused')
    if RECORD.exists() and json.loads(RECORD.read_text()) != {'task': 'T179', **row}:
        raise SystemExit('T179 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T179', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
