#!/usr/bin/env python3
"""T185: a new game's staff table, 01EF:3CB1 with 3B5C (F183).

    python3 runs/T185/check.py --check       the listing, then (with .cache) the untouched season-1 saves
    python3 runs/T185/check.py --record      write staff-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F183 cite are present.
2. The states (private, .cache/saves): the season-1 saves whose staff table is untouched (`interrupted-week-file`
   and `league-one-verified`: no staff exchange, no transfer). The staff table [DS:DCC8] has 4-byte entries 1..1000
   = five groups (kind k = 0..4) of 200: entry 200k + j (j = 1..200) has byte +3 = k; for j <= 176 byte +0 = j (the
   club) and the club record's staff word k (+0x28 + 2k) = 200k + j, and byte +2 (the rating) is in
   [max(1, 177 - rank - 32*(k == 1) - 31), min(176, 177 - rank - 32*(k == 1) + 31)] with rank the club's byte
   +0x33; for j > 176 byte +0 = 0 and the rating is in 1..44. The draws are not replayed.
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

RECORD = HERE / 'staff-r0001.json'
SAVES = ROOT / '.cache/saves'
PRISTINE = ('interrupted-week-file', 'league-one-verified')
CODE = ROOT / 'static/1-0-exe/code'

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
CLUB, STAFF, GAME = OFF['[DS:D7C2]'], OFF['[DS:DCC8]'], OFF['[DS:D7D2]']

CITED = [   # (file, the listing's line)
    ('seg_01EF_06.asm', '3B68  05 C7 00        add ax, 0xc7'),
    ('seg_01EF_06.asm', '3B96  26 88 45 03     mov byte ptr es:[di + 3], al'),
    ('seg_01EF_06.asm', '3B9A  81 7E FC B0 00  cmp word ptr [bp - 4], 0xb0'),
    ('seg_01EF_06.asm', '3BA4  26 88 05        mov byte ptr es:[di], al'),
    ('seg_01EF_06.asm', '3BAC  26 C6 05 00     mov byte ptr es:[di], 0'),
    ('seg_01EF_06.asm', '3BD5  26 89 4D EA     mov word ptr es:[di - 0x16], cx'),
    ('seg_01EF_06.asm', '3BE2  6A 2C           push 0x2c'),
    ('seg_01EF_06.asm', '3BEC  26 88 45 02     mov byte ptr es:[di + 2], al'),
    ('seg_01EF_06.asm', '3BF6  26 80 7D 03 01  cmp byte ptr es:[di + 3], 1'),
    ('seg_01EF_06.asm', '3C23  26 8A 45 F5     mov al, byte ptr es:[di - 0xb]'),
    ('seg_01EF_06.asm', '3C2B  B8 B1 00        mov ax, 0xb1'),
    ('seg_01EF_06.asm', '3C30  05 E0 FF        add ax, 0xffe0'),
    ('seg_01EF_06.asm', '3C93  26 80 7D 02 B0  cmp byte ptr es:[di + 2], 0xb0'),
    ('seg_01EF_06.asm', '3C9A  26 C6 45 02 B0  mov byte ptr es:[di + 2], 0xb0'),
    ('seg_01EF_06.asm', '3CC9  81 46 FE C8 00  add word ptr [bp - 2], 0xc8'),
    ('seg_01EF_06.asm', '3CD1  81 7E FE E8 03  cmp word ptr [bp - 2], 0x3e8'),
    ('seg_01EF_06.asm', '3DCE  E8 2C E8        call 0x25fd'),
    ('seg_01EF_06.asm', '3DD1  E8 DD FE        call 0x3cb1'),
    ('seg_01EF_07.asm', '4EA7  E8 53 D7        call 0x25fd'),
    ('seg_01EF_07.asm', '4EAA  E8 24 DE        call 0x2cd1'),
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


def interval(rank, kind):
    """The rating of a club's entry: max(1, 177 - rank - 32*(kind == 1) + d2 - d1), d in 1..32, at most 0xB0."""
    base = 177 - rank - (32 if kind == 1 else 0)
    return max(1, min(0xB0, base - 31)), max(1, min(0xB0, base + 31))


def rules(img):
    """{rule: (checked, failures)} on one save."""
    out = {'club, kind and free entries': [0, []], 'club staff words': [0, []],
           'club ratings in the interval': [0, []], 'free ratings 1..44': [0, []]}
    for k in range(5):
        for j in range(1, 201):
            i = 200 * k + j
            e = img[STAFF + 4 * i:STAFF + 4 * i + 4]
            out['club, kind and free entries'][0] += 1
            if e[3] != k or e[0] != (j if j <= 176 else 0):
                out['club, kind and free entries'][1].append(i)
            if j <= 176:
                rec = img[CLUB + (j - 1) * 62:CLUB + j * 62]
                out['club staff words'][0] += 1
                if int.from_bytes(rec[0x28 + 2 * k:0x2A + 2 * k], 'little') != i:
                    out['club staff words'][1].append(i)
                lo, hi = interval(rec[0x33], k)
                out['club ratings in the interval'][0] += 1
                if not lo <= e[2] <= hi:
                    out['club ratings in the interval'][1].append(i)
            else:
                out['free ratings 1..44'][0] += 1
                if not 1 <= e[2] <= 44:
                    out['free ratings 1..44'][1].append(i)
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
        raise SystemExit('T185 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T185 listing ok: {len(CITED)} cited instructions')
    files = [SAVES / n / 'SAVE1.1-0' for n in PRISTINE if (SAVES / n / 'SAVE1.1-0').exists()]
    if not files:
        print('T185 states skipped: no season-1 saves under .cache (rule 14)')
        return
    row = {'states': {}}
    for p in files:
        img = p.read_bytes()
        if img[GAME + 1] != 1:
            raise SystemExit(f'T185 FAILED: {p.parent.name} is not a season-1 save')
        res = rules(img)
        bad = {k: (len(v[1]), v[1][:3]) for k, v in res.items() if v[1]}
        if bad:
            raise SystemExit(f'T185 FAILED: {p.parent.name}: {bad}')
        for name, off in (('a rating out of its interval', STAFF + 4 * 5 + 2), ('a club staff word', CLUB + 0x28)):
            m = bytearray(img)
            m[off] = (m[off] + 100) & 255 if 'rating' in name else m[off] ^ 1
            if not any(v[1] for v in rules(bytes(m)).values()):
                raise SystemExit(f'mutation NOT refused: {name}')
        row['states'][p.parent.name] = {'sha256': sha(img), 'checked': {k: v[0] for k, v in res.items()}}
        print(f'  {p.parent.name}: {row["states"][p.parent.name]["checked"]}')
    print(f'T185 ok: {len(files)} saves; two changed bytes refused')
    if RECORD.exists():
        rec = json.loads(RECORD.read_text())
        if any(rec['states'].get(k) != v for k, v in row['states'].items()):
            raise SystemExit('T185 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T185', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
