#!/usr/bin/env python3
"""T184: the season-history record written by 06E8:26C3 with 246E, 24E9, 2207 and 25E7 (F182).

    python3 runs/T184/check.py --check       the listing, then (with .cache) the week-56 -> week-0 pair
    python3 runs/T184/check.py --record      write history-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F182 cites are present.
2. The tables (committed, static/1-0-exe/data): DS:035A (the first list position of each of the five divisions)
   and DS:A23C (a club's level -> the division code kept in the record).
3. The states (private, .cache): the T61 session's `post-league30` (week 56: the list, the league rows [DS:D7C6],
   the club records [DS:DCC0], the calendar, the human clubs) and `new-season` (week 0). F182's rules:
   R1 the history block [DS:DCBC] (30 records of 59 bytes) is shifted by one record; R2 the new record's word at
   +0x27 is the season counter + the year (DS:DCDA); R3 its bytes +0x18 + 3k are the three first clubs of the
   division k in the week-56 list; R4 club record byte +k (k = 0..4) of the club first in the division k is one
   more than in week 56, and no other club's byte +k changes; R5 club record byte +9 and word +10 are the
   maxima of their week-56 values and the week-56 league row (points, goals for); R6 for each human manager the
   9-byte entry is (level, place, club, calendar counts of the kinds 3, 4, 6, 7, 8 at +3, +4, +6, +7, +8) read
   in week 56; R7 the record's pairs of cup clubs (bytes 0..11, input) carry the division codes of
   their week-56 levels at bytes 12..23 and add 1 to their club record bytes +5/+6 (kinds 3, 4) or +7/+8
   (kinds 6, 7, 8) for the winner/runner-up.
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

RECORD = HERE / 'history-r0001.json'
SAVES = ROOT / '.cache/saves'
SOURCE, TARGET = 'post-league30', 'new-season'
CODE = ROOT / 'static/1-0-exe/code'
KINDS = (3, 4, 6, 7, 8)

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
HIST, C46, ROWS, FIX = OFF['[DS:DCBC]'], OFF['[DS:DCC0]'], OFF['[DS:D7C6]'], OFF['[DS:D7CA]']
CLUB, LIST, GAME, HUM, YEAR = OFF['[DS:D7C2]'], OFF['DS:D7D6'], OFF['[DS:D7D2]'], OFF['DS:DCBA'], OFF['DS:DCDA']

CITED = [   # (file, the listing's line)
    ('seg_06E8_04.asm', '26D7  68 AF 06        push 0x6af'),
    ('seg_06E8_04.asm', '26DA  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_04.asm', '26E5  6A 3B           push 0x3b'),
    ('seg_06E8_04.asm', '2700  26 89 45 27     mov word ptr es:[di + 0x27], ax'),
    ('seg_06E8_04.asm', '2705  E8 E1 FD        call 0x24e9'),
    ('seg_06E8_04.asm', '2709  E8 FB FA        call 0x2207'),
    ('seg_06E8_04.asm', '270D  E8 5E FD        call 0x246e'),
    ('seg_06E8_04.asm', '2711  E8 D3 FE        call 0x25e7'),
    ('seg_06E8_04.asm', '2740  E8 0C F6        call 0x1d4f'),
    ('seg_06E8_04.asm', '248B  8A 85 5A 03     mov al, byte ptr [di + 0x35a]'),
    ('seg_06E8_04.asm', '24A8  81 C7 18 00     add di, 0x18'),
    ('seg_06E8_04.asm', '24AE  6A 03           push 3'),
    ('seg_06E8_04.asm', '24DB  26 FE 45 D2     inc byte ptr es:[di - 0x2e]'),
    ('seg_06E8_04.asm', '2509  81 C7 F4 FF     add di, 0xfff4'),
    ('seg_06E8_04.asm', '2525  26 8A 45 DB     mov al, byte ptr es:[di - 0x25]'),
    ('seg_06E8_04.asm', '252C  26 3A 45 01     cmp al, byte ptr es:[di + 1]'),
    ('seg_06E8_04.asm', '2548  26 88 55 DB     mov byte ptr es:[di - 0x25], dl'),
    ('seg_06E8_04.asm', '2565  26 3B 45 08     cmp ax, word ptr es:[di + 8]'),
    ('seg_06E8_04.asm', '2581  26 89 55 DC     mov word ptr es:[di - 0x24], dx'),
    ('seg_06E8_04.asm', '2622  6B 46 FE 09     imul ax, word ptr [bp - 2], 9'),
    ('seg_06E8_04.asm', '262B  81 C7 20 00     add di, 0x20'),
    ('seg_06E8_04.asm', '263F  26 88 45 02     mov byte ptr es:[di + 2], al'),
    ('seg_06E8_04.asm', '2655  26 8A 45 F9     mov al, byte ptr es:[di - 7]'),
    ('seg_06E8_04.asm', '2671  26 8A 45 F8     mov al, byte ptr es:[di - 8]'),
    ('seg_06E8_04.asm', '267C  C6 46 FD 03     mov byte ptr [bp - 3], 3'),
    ('seg_06E8_04.asm', '2685  80 7E FD 05     cmp byte ptr [bp - 3], 5'),
    ('seg_06E8_04.asm', '26AE  80 7E FD 08     cmp byte ptr [bp - 3], 8'),
    ('seg_06E8_04.asm', '25D4  83 7E FA 3A     cmp word ptr [bp - 6], 0x3a'),
    ('seg_06E8_04.asm', '25CA  26 80 7D 01 00  cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_04.asm', '23BE  26 8A 45 FA     mov al, byte ptr es:[di - 6]'),
    ('seg_06E8_04.asm', '23D4  8A 8D 3C A2     mov cl, byte ptr [di - 0x5dc4]'),
    ('seg_06E8_04.asm', '23EB  26 88 4D 06     mov byte ptr es:[di + 6], cl'),
    ('seg_06E8_04.asm', '244B  26 FE 45 05     inc byte ptr es:[di + 5]'),
    ('seg_06E8_04.asm', '245A  26 FE 45 07     inc byte ptr es:[di + 7]'),
    ('seg_01EF_04.asm', '2CF0  9A C3 26 E8 06  call far 06E8:26C3'),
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
START = [DS[0x35A + k] for k in range(5)]
DIVCODE = [DS[0xA23C + k] for k in range(8)]


def w(img, off):
    return int.from_bytes(img[off:off + 2], 'little')


def club(img, c):
    return img[CLUB + (c - 1) * 62:CLUB + c * 62]


def c46(img, c):
    return img[C46 + (c - 1) * 46:C46 + c * 46]


def rec0(img):
    return img[HIST:HIST + 59]


def kind_count(img, c, kind):
    """06E8:2593: the weeks 1..0x39 of the calendar with this kind and a nonzero opponent."""
    n = 0
    for wk in range(1, 0x3a):
        b = FIX + (c - 1) * 174 + 3 * (wk - 1)
        n += img[b] == kind and img[b + 1] != 0
    return n


def rules(src, dst):
    """{rule: (checked, failures)}: src is the week-56 image, dst the week-0 image."""
    out = {}
    out['R1 the history block shifts by one record'] = (1, [] if dst[HIST + 59:HIST + 59 + 0x6AF] == src[HIST:HIST + 0x6AF] else ['block'])
    r0 = rec0(dst)
    out['R2 +0x27 = season counter + year'] = (1, [] if w(r0, 0x27) == dst[GAME + 1] + w(src, YEAR) else [w(r0, 0x27)])
    lst = src[LIST:LIST + 176]
    top = [k for k in range(5) if list(r0[0x18 + 3 * k:0x1b + 3 * k]) != list(lst[START[k] - 1:START[k] + 2])]
    out['R3 the first three clubs of each division'] = (5, top)
    champ = {k: lst[START[k] - 1] for k in range(5)}
    bad = [(c, k) for c in range(1, 177) for k in range(5)
           if c46(dst, c)[k] != c46(src, c)[k] + (champ[k] == c)]
    out['R4 title counters +0..+4'] = (176 * 5, bad)
    bad = []
    for c in range(1, 177):
        row = src[ROWS + (c - 1) * 12:ROWS + c * 12]
        if c46(dst, c)[9] != max(c46(src, c)[9], row[1]) or w(c46(dst, c), 10) != max(w(c46(src, c), 10), w(row, 8)):
            bad.append(c)
    out['R5 best points and goals'] = (176, bad)
    bad, n = [], 0
    for k in range(1, src[GAME + 3] + 1):
        hc = src[HUM + k - 1]
        if not hc:
            continue
        n += 1
        want = [0] * 9
        want[0], want[1], want[2] = club(src, hc)[0x37], club(src, hc)[0x36], hc
        for kind in KINDS:
            want[kind] = kind_count(src, hc, kind)
        if list(r0[0x20 + 9 * k:0x20 + 9 * k + 9]) != want:
            bad.append(hc)
    out['R6 the human managers\' entries'] = (n, bad)
    bad = []
    exp = {}
    for kind in KINDS:
        for j in (0, 1):
            cl = r0[2 * kind - 6 + j]
            if r0[2 * kind + j + 6] != DIVCODE[club(src, cl)[0x37]]:
                bad.append(('code', kind, j))
            key = (cl, (5 + j) if kind <= 4 else (7 + j))
            exp[key] = exp.get(key, 0) + 1
    for c in range(1, 177):
        for off in (5, 6, 7, 8):
            if c46(dst, c)[off] != c46(src, c)[off] + exp.get((c, off), 0):
                bad.append(('count', c, off))
    out['R7 the cup clubs: division codes and counters +5..+8'] = (10 + 176 * 4, bad)
    return out


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T184 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T184 listing ok: {len(CITED)} cited instructions; division starts {START}, codes {DIVCODE}')
    ps, pt = SAVES / SOURCE / 'SAVE1.1-0', SAVES / TARGET / 'SAVE1.1-0'
    if not (ps.exists() and pt.exists()):
        print('T184 states skipped: no season-end saves under .cache (rule 14)')
        return
    src, dst = ps.read_bytes(), pt.read_bytes()
    res = rules(src, dst)
    bad = {k: (len(v[1]), v[1][:3]) for k, v in res.items() if v[1]}
    if bad:
        raise SystemExit(f'T184 FAILED: {bad}')
    for name, off in (('top-3 club', HIST + 0x18), ('human entry', HIST + 0x29), ('cup division code', HIST + 12)):
        m = bytearray(dst)
        m[off] ^= 1
        if not any(v[1] for v in rules(src, bytes(m)).values()):
            raise SystemExit(f'mutation NOT refused: {name}')
    row = {'source_sha256': sha(src), 'target_sha256': sha(dst), 'checked': {k: v[0] for k, v in res.items()}}
    print(f'T184 ok: {row["checked"]}; three changed bytes refused')
    if RECORD.exists() and json.loads(RECORD.read_text()) != {'task': 'T184', **row}:
        raise SystemExit('T184 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T184', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
