#!/usr/bin/env python3
"""T183: the new-season calendar written by 1B55:4019 with 3F0F, 3C82 and 3B99 (F181).

    python3 runs/T183/check.py --check       the listing, then (with .cache) the week-0 save
    python3 runs/T183/check.py --record      write calendar-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F181 cites are present.
2. The tables (committed, static/1-0-exe/data): the round matrix DS:1153 (16 x 16, cell = a league round 1..30),
   the group offsets DS:1263, the friendly rounds DS:126F, the block swaps DS:1139/DS:114B, the venue bytes
   DS:113C/DS:113E and the round -> week table DS:89FD.
3. The state (private, .cache): the T61 session's week-0 save `new-season`. The calendar [DS:D7CA] + 174*(c-1) +
   3*(w-1) holds (kind, opponent, venue) for the club c in week w. F181 predicts the weeks 1-4 (kind 1: the
   friendlies, from the clubs in rank order of byte +0x33 with the three-way block swap of 3C82; the draw `a` is
   the one value of 1..3 that reproduces the save) and the 30 league weeks of the 80 clubs of the first five
   16-club groups of the list (kind 0).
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

RECORD = HERE / 'calendar-r0001.json'
SAVES = ROOT / '.cache/saves'
STATE = 'new-season'
CODE = ROOT / 'static/1-0-exe/code'

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
CLUB, LIST, FIX = OFF['[DS:D7C2]'], OFF['DS:D7D6'], OFF['[DS:D7CA]']

CITED = [   # (file, the listing's line)
    ('seg_1B55_06.asm', '3F21  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_1B55_06.asm', '3F51  88 95 D5 D7     mov byte ptr [di - 0x282b], dl'),
    ('seg_1B55_06.asm', '3F5C  E8 23 FD        call 0x3c82'),
    ('seg_1B55_06.asm', '3FA8  3A 85 6F 12     cmp al, byte ptr [di + 0x126f]'),
    ('seg_1B55_06.asm', '3FBB  8A 85 63 12     mov al, byte ptr [di + 0x1263]'),
    ('seg_1B55_06.asm', '3FE2  6A 01           push 1'),
    ('seg_1B55_06.asm', '3FEA  83 7E FA 0B     cmp word ptr [bp - 6], 0xb'),
    ('seg_1B55_06.asm', '4010  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_1B55_06.asm', '4054  8A 85 63 12     mov al, byte ptr [di + 0x1263]'),
    ('seg_1B55_06.asm', '408A  8A 85 FD 89     mov al, byte ptr [di - 0x7603]'),
    ('seg_1B55_06.asm', '4097  83 7E FA 05     cmp word ptr [bp - 6], 5'),
    ('seg_1B55_06.asm', '3BE8  69 C0 AE 00     imul ax, ax, 0xae'),
    ('seg_1B55_06.asm', '3C08  26 88 05        mov byte ptr es:[di], al'),
    ('seg_1B55_06.asm', '3C01  26 88 45 01     mov byte ptr es:[di + 1], al'),
    ('seg_1B55_06.asm', '3C26  26 88 45 02     mov byte ptr es:[di + 2], al'),
    ('seg_1B55_06.asm', '3C6F  8A 85 3E 11     mov al, byte ptr [di + 0x113e]'),
    ('seg_1B55_06.asm', '3C86  6A 03           push 3'),
    ('seg_1B55_06.asm', '3CAA  8A 85 39 11     mov al, byte ptr [di + 0x1139]'),
    ('seg_1B55_06.asm', '3CC8  8A 85 4B 11     mov al, byte ptr [di + 0x114b]'),
    ('seg_1B55_06.asm', '3CD8  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_1B55_06.asm', '3CDD  83 7E FE 06     cmp word ptr [bp - 2], 6'),
    ('seg_01EF_04.asm', '2D11  9A 19 40 55 1B  call far 1B55:4019'),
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


def cell(i, j):
    return DS[0x1153 + 16 * i + j]


def entry(a_club, b_club, week, kind, out):
    """1B55:3B99 with flag 0 (kind 0 and 1): club A gets venue DS:113C, club B gets DS:113E."""
    out[(a_club, week)] = (kind, b_club, DS[0x113C])
    out[(b_club, week)] = (kind, a_club, DS[0x113E])


def ranked_list(ranks, a):
    """1B55:3F0F then 3C82(a): list[rank(c)] = c, then the six block swaps of draw a (1..3); 1-based list."""
    lst = [0] * 177
    for c, r in ranks.items():
        lst[r] = c
    for k in range(1, 7):
        p, q = DS[0x1139 + 6 * a + k], DS[0x114B + 6 * a + k]
        lst[p:p + 8], lst[q:q + 8] = lst[q:q + 8], lst[p:p + 8]
    return lst


def friendlies(ranks, a):
    lst, out = ranked_list(ranks, a), {}
    for w in range(1, 5):
        for g in range(11):
            off = DS[0x1263 + g + 1]
            for i in range(1, 17):
                for j in range(1, 17):
                    if cell(i, j) == DS[0x126F + w]:
                        entry(lst[off + i], lst[off + j], w, 1, out)
    return out


def league(lst1):
    """1B55:4019: the five groups of 16 list positions; lst1 is the 1-based list."""
    out = {}
    for k in range(1, 6):
        off = DS[0x1263 + k]
        for i in range(1, 17):
            for j in range(1, 17):
                if cell(i, j):
                    entry(lst1[off + i], lst1[off + j], DS[0x89FD + cell(i, j)], 0, out)
    return out


def calendar(img, c, w):
    b = FIX + (c - 1) * 174 + 3 * (w - 1)
    return tuple(img[b:b + 3])


def rules(img):
    """{rule: (checked, failures)}; the friendly rule uses the best of the three draws (and reports it)."""
    ranks = {c: img[CLUB + (c - 1) * 62 + 0x33] for c in range(1, 177)}
    lst = [0] + list(img[LIST:LIST + 176])
    best = None
    for a in (1, 2, 3):
        pred = friendlies(ranks, a)
        bad = [k for k, v in pred.items() if calendar(img, *k) != v]
        if best is None or len(bad) < len(best[1]):
            best = (a, bad, len(pred))
    pred = league(lst)
    lbad = [k for k, v in pred.items() if calendar(img, *k) != v]
    return {'friendlies weeks 1-4 (draw a=%d)' % best[0]: (best[2], best[1]),
            'league weeks of the 80 clubs': (len(pred), lbad)}


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T183 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T183 listing ok: {len(CITED)} cited instructions; offsets {[DS[0x1263 + k] for k in range(1, 12)]}, '
          f'friendly rounds {[DS[0x126F + w] for w in range(1, 5)]}')
    p = SAVES / STATE / 'SAVE1.1-0'
    if not p.exists():
        print('T183 state skipped: no week-0 save under .cache (rule 14)')
        return
    img = p.read_bytes()
    res = rules(img)
    bad = {k: (len(v[1]), v[1][:3]) for k, v in res.items() if v[1]}
    if bad:
        raise SystemExit(f'T183 FAILED: {bad}')
    m = bytearray(img)                                  # mutation: one opponent byte of a league entry
    m[FIX + (img[LIST] - 1) * 174 + 3 * 4 + 1] ^= 1    # the club at list position 1, week 5
    if not any(v[1] for v in rules(bytes(m)).values()):
        raise SystemExit('mutation NOT refused: an opponent byte')
    row = {'save_sha256': sha(img), 'checked': {k.split(' (')[0]: v[0] for k, v in res.items()},
           'draw_a': next(int(re.search(r'a=(\d)', k).group(1)) for k in res if k.startswith('friendlies'))}
    print(f'T183 ok: {row["checked"]}; draw a = {row["draw_a"]}; a changed opponent is refused')
    if RECORD.exists() and json.loads(RECORD.read_text()) != {'task': 'T183', **row}:
        raise SystemExit('T183 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T183', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
