#!/usr/bin/env python3
"""T182: the season-end club score (+0x34) and its rank (+0x33), 01EF:25FD, 25BC and 22CE (F180).

    python3 runs/T182/check.py --check       the listing, then (with .cache) the week-56 -> week-0 pair
    python3 runs/T182/check.py --record      write rank-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F180 cites are present.
2. The tables (committed, static/1-0-exe/data): T at DS:0221 (the draw table, index 1..15), the two Pascal sets at
   DS:0232 and DS:0252 (element e: byte e>>3, bit e&7), and F at DS:0E69 (by country byte, 0x61 above 0x20).
3. The states (private, .cache): the T61 session's `post-league30` (week 56, the list and the +0x34 values the
   routine starts from) and `new-season` (week 0, the ranks it leaves). For the club at list position i:
   the score is min(255, old +0x34 + a), a in an interval [lo, hi] given by F180 (the draws are not replayed);
   whenever lo of one club exceeds hi of another, the first has the lower rank (+0x33); +0x33 is a permutation
   of 1..176; and +0x34 is 0 for every club (27D3) in the week-0 image.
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

RECORD = HERE / 'rank-r0001.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
SOURCE, TARGET = 'post-league30', 'new-season'
COUNTRY = 2934
CODE = ROOT / 'static/1-0-exe/code'

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
CLUB, LIST, HOME = OFF['[DS:D7C2]'], OFF['DS:D7D6'], OFF['DS:DCD8']

CITED = [   # (file, the listing's line)
    ('seg_01EF_04.asm', '2615  9A 8E 1B 55 1B  call far 1B55:1B8E'),
    ('seg_01EF_04.asm', '2637  D1 E8           shr ax, 1'),
    ('seg_01EF_04.asm', '2672  83 7E FE 10     cmp word ptr [bp - 2], 0x10'),
    ('seg_01EF_04.asm', '2691  84 85 32 02     test byte ptr [di + 0x232], al'),
    ('seg_01EF_04.asm', '26A7  2D 06 00        sub ax, 6'),
    ('seg_01EF_04.asm', '26C0  84 85 52 02     test byte ptr [di + 0x252], al'),
    ('seg_01EF_04.asm', '26D6  05 06 00        add ax, 6'),
    ('seg_01EF_04.asm', '26F5  83 7E FE 50     cmp word ptr [bp - 2], 0x50'),
    ('seg_01EF_04.asm', '26FB  C7 46 FE 51 00  mov word ptr [bp - 2], 0x51'),
    ('seg_01EF_04.asm', '270F  9A 8E 1B 55 1B  call far 1B55:1B8E'),
    ('seg_01EF_04.asm', '2742  8A 85 21 02     mov al, byte ptr [di + 0x221]'),
    ('seg_01EF_04.asm', '2770  C7 46 FE 61 00  mov word ptr [bp - 2], 0x61'),
    ('seg_01EF_04.asm', '27B5  81 7E FE B0 00  cmp word ptr [bp - 2], 0xb0'),
    ('seg_01EF_04.asm', '27BC  E8 0F FB        call 0x22ce'),
    ('seg_01EF_04.asm', '27D3  26 C6 45 F6 00  mov byte ptr es:[di - 0xa], 0'),
    ('seg_01EF_04.asm', '25D2  3D FF 00        cmp ax, 0xff'),
    ('seg_01EF_04.asm', '25E1  26 C6 45 F6 FF  mov byte ptr es:[di - 0xa], 0xff'),
    ('seg_01EF_04.asm', '25F5  26 00 55 F6     add byte ptr es:[di - 0xa], dl'),
    ('seg_01EF_03.asm', '2310  26 88 45 33     mov byte ptr es:[di + 0x33], al'),
    ('seg_01EF_06.asm', '3DCE  E8 2C E8        call 0x25fd'),
    ('seg_01EF_06.asm', '3DD4  E8 FA EE        call 0x2cd1'),
    ('seg_1B55_01.asm', '0004  80 7E 06 20     cmp byte ptr [bp + 6], 0x20'),
    ('seg_1B55_01.asm', '000A  C7 46 FE 61 00  mov word ptr [bp - 2], 0x61'),
    ('seg_1B55_01.asm', '0018  8A 85 69 0E     mov al, byte ptr [di + 0xe69]'),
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
T = [DS[0x221 + r] for r in range(16)]


def member(base, e):
    return (DS[base + (e >> 3)] >> (e & 7)) & 1


def adds(i, home, country):
    """The interval [lo, hi] of the value 25FD adds for list position i (F180 items 1-4)."""
    b = 0x81 - i
    if i <= 0x10:
        return (b, b + 8) if home else (b, b + 16)             # T[r], halved for a club of the game's country
    if i <= 0x50:
        v = b - 6 if member(0x232, i) else b + 6 if member(0x252, i) else b
        return (v, v)
    f = 0x61 if country > 0x20 else DS[0xE69 + country]
    if i <= 0x60 and home:
        return (b, b)
    return (f, f + 16)


def club(img, c):
    return img[CLUB + (c - 1) * 62:CLUB + c * 62]


def rules(src, dst, lf):
    """{rule: (checked, failures)}: src is the week-56 image, dst the week-0 image."""
    iv = {}
    for i in range(1, 177):
        c = src[LIST + i - 1]
        country = lf[COUNTRY + c - 1]
        lo, hi = adds(i, country == src[HOME], country)
        old = club(src, c)[0x34]
        iv[c] = (min(255, old + lo), min(255, old + hi))
    rank = {c: club(dst, c)[0x33] for c in iv}
    order = [0, []]
    for a in iv:
        for b in iv:
            if iv[a][0] > iv[b][1]:
                order[0] += 1
                if not rank[a] < rank[b]:
                    order[1].append((a, b))
    perm = [1, [] if sorted(rank.values()) == list(range(1, 177)) else ['not a permutation']]
    clear = [176, [c for c in range(1, 177) if club(dst, c)[0x34]]]
    return {'a higher lowest score ranks higher': tuple(order), '+0x33 is a permutation of 1..176': tuple(perm),
            '+0x34 is 0 after the season end': tuple(clear)}


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T182 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T182 listing ok: {len(CITED)} cited instructions; T = {T}')
    ps, pt = SAVES / SOURCE / 'SAVE1.1-0', SAVES / TARGET / 'SAVE1.1-0'
    if not (ps.exists() and pt.exists() and LEAGUE.exists()):
        print('T182 states skipped: no season-end saves or league file under .cache (rule 14)')
        return
    lf, src, dst = LEAGUE.read_bytes(), ps.read_bytes(), pt.read_bytes()
    res = rules(src, dst, lf)
    bad = {k: (len(v[1]), v[1][:3]) for k, v in res.items() if v[1]}
    if bad:
        raise SystemExit(f'T182 FAILED: {bad}')
    # mutation: swap the ranks of the club of the best and the worst certain order
    iv_best = src[LIST]                                 # list position 1
    m = bytearray(dst)
    other = max((c for c in range(1, 177)), key=lambda c: club(dst, c)[0x33])
    m[CLUB + (iv_best - 1) * 62 + 0x33], m[CLUB + (other - 1) * 62 + 0x33] = club(dst, other)[0x33], club(dst, iv_best)[0x33]
    if not rules(src, bytes(m), lf)['a higher lowest score ranks higher'][1]:
        raise SystemExit('mutation NOT refused: two ranks swapped')
    row = {'league_sha256': sha(lf), 'source_sha256': sha(src), 'target_sha256': sha(dst),
           'ordered_pairs': res['a higher lowest score ranks higher'][0]}
    print(f'T182 ok: {row["ordered_pairs"]} ordered pairs, ranks a permutation, +0x34 cleared; swapped ranks refused')
    if RECORD.exists() and json.loads(RECORD.read_text()) != {'task': 'T182', **row}:
        raise SystemExit('T182 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T182', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
