#!/usr/bin/env python3
"""T187: the new season's club-list reorder, 06E8:2B01 with 1C86, 2836, 27AA, 2A76, 28E5, 2956, 29E7 (F185).

    python3 runs/T187/check.py --check       the listing, then (with .cache) the week-56 -> week-0 pair
    python3 runs/T187/check.py --record      write reorder-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F185 cites are present.
2. The tables (committed, static/1-0-exe/data): the level boundaries DS:02D7 (0, 32, 48, 64, 0, 16) and the position
   steps DS:0360 (3, 253).
3. The states (private, .cache): the old season's week-56 save `post-league30` and the week-0 save `new-season`.
   `reorder` runs the routine on the old save's list, the six finalists of the cups 6, 7, 8 (game bytes +9..+0xE),
   the clubs' levels (+0x37) and the home-country test (the league file's country byte = DS:DCD8) and must give the
   new save's whole list (176 positions), its game bytes +9..+0xE (the entries, as list positions) and +0x13..+0x18
   (the target positions). Changed copies are refused.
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

RECORD = HERE / 'reorder-r0001.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
SOURCE, TARGET = 'post-league30', 'new-season'
CODE = ROOT / 'static/1-0-exe/code'
BOUNDS, STEP = (32, 48, 64), (3, 253)      # DS:02D8..02DA (+0x2D7 + g), DS:0360, DS:0361

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
CLUB, LIST, GAME, HOME = OFF['[DS:D7C2]'], OFF['DS:D7D6'], OFF['[DS:D7D2]'], OFF['DS:DCD8']

CITED = [   # (file, the listing's line)
    ('seg_06E8_04.asm', '2B04  E8 7F F1        call 0x1c86'),
    ('seg_06E8_04.asm', '2B14  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_04.asm', '2B1A  E8 19 FD        call 0x2836'),
    ('seg_06E8_04.asm', '2B1E  E8 55 FF        call 0x2a76'),
    ('seg_06E8_04.asm', '2A84  BF FC D4        mov di, 0xd4fc'),
    ('seg_06E8_04.asm', '2A89  BF D6 D7        mov di, 0xd7d6'),
    ('seg_06E8_04.asm', '2A91  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_04.asm', '2ADD  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_06E8_04.asm', '2AEC  E8 F6 FD        call 0x28e5'),
    ('seg_06E8_04.asm', '2AF3  E8 60 FE        call 0x2956'),
    ('seg_06E8_04.asm', '2AFA  E8 EA FE        call 0x29e7'),
    ('seg_06E8_04.asm', '27CC  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_06E8_04.asm', '281A  8A 95 60 03     mov dl, byte ptr [di + 0x360]'),
    ('seg_06E8_04.asm', '2826  26 00 55 08     add byte ptr es:[di + 8], dl'),
    ('seg_06E8_04.asm', '2876  3A 85 FB D4     cmp al, byte ptr [di - 0x2b05]'),
    ('seg_06E8_04.asm', '2887  26 88 55 08     mov byte ptr es:[di + 8], dl'),
    ('seg_06E8_04.asm', '28B4  8A 85 D7 02     mov al, byte ptr [di + 0x2d7]'),
    ('seg_06E8_04.asm', '28D2  E8 D5 FE        call 0x27aa'),
    ('seg_06E8_04.asm', '2901  9A 8E 1B 55 1B  call far 1B55:1B8E'),
    ('seg_06E8_04.asm', '2936  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_04.asm', '293E  A2 35 D8        mov byte ptr [0xd835], al'),
    ('seg_06E8_04.asm', '2941  C7 46 FE 50 00  mov word ptr [bp - 2], 0x50'),
    ('seg_06E8_04.asm', '295A  C7 46 FA 11 00  mov word ptr [bp - 6], 0x11'),
    ('seg_06E8_04.asm', '2986  26 80 7D F9 00  cmp byte ptr es:[di - 7], 0'),
    ('seg_06E8_04.asm', '29C1  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_04.asm', '29C9  A2 E6 D7        mov byte ptr [0xd7e6], al'),
    ('seg_06E8_04.asm', '29EF  C7 46 FE 61 00  mov word ptr [bp - 2], 0x61'),
    ('seg_06E8_04.asm', '2A1E  26 80 7D F9 00  cmp byte ptr es:[di - 7], 0'),
    ('seg_06E8_04.asm', '2A39  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_06E8_04.asm', '2A52  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_04.asm', '2A5A  A2 E6 D7        mov byte ptr [0xd7e6], al'),
    ('seg_06E8_03.asm', '1CA3  9A 22 02 BC 24  call far 24BC:0222'),
    ('seg_06E8_03.asm', '1CB8  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_03.asm', '1CDE  26 80 7D F9 00  cmp byte ptr es:[di - 7], 0'),
    ('seg_06E8_03.asm', '1CED  26 C6 45 08 00  mov byte ptr es:[di + 8], 0'),
    ('seg_06E8_03.asm', '1D07  73 33           jae 0x1d3c'),
    ('seg_06E8_03.asm', '1D37  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_06E8_03.asm', '1D42  E8 6F FE        call 0x1bb4'),
    ('seg_06E8_03.asm', '1D4A  E8 D7 FE        call 0x1c24'),
    ('seg_06E8_03.asm', '1C32  C7 46 FC 10 00  mov word ptr [bp - 4], 0x10'),
    ('seg_06E8_03.asm', '1C5E  E8 8D FF        call 0x1bee'),
    ('seg_06E8_03.asm', '1C75  26 88 55 12     mov byte ptr es:[di + 0x12], dl'),
    ('seg_06E8_03.asm', '1C08  36 8A 45 F5     mov al, byte ptr ss:[di - 0xb]'),
    ('seg_01EF_04.asm', '2D0C  9A 01 2B E8 06  call far 06E8:2B01'),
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


def table_errors():
    ds = ds_bytes()
    errs = []
    if tuple(ds[0x2D7 + g] for g in (1, 2, 3)) != BOUNDS:
        errs.append('DS:02D8..02DA')
    if (ds[0x360], ds[0x361]) != STEP:
        errs.append('DS:0360..0361')
    return errs


def reorder(lst, entries, level, ishome):
    """06E8:2B01 on the club list `lst` (176 clubs, position 1 first), the six finalists `entries` (game bytes
    +9..+0xE), `level(c)` (club byte +0x37) and `ishome(c)` (1B55:1B8E). Returns (list, entries, targets, hits)."""
    L = [0] + list(lst)                                    # positions 1..176
    ent = [0] + list(entries)
    orig = ent[1:]
    hits = {'finalists': 0, '28E5': 0, '2956': 0, '29E7': 0}
    tgt = [0] * 7
    # 1C86: the finalists already in the top division drop out; the pairs (1,2), (3,4), (5,6) put a club first
    for k in range(1, 7):
        if ent[k] and level(ent[k]) == 0:
            ent[k] = 0
    for k in (1, 3, 5):
        if ent[k] == 0:
            ent[k], ent[k + 1] = ent[k + 1], ent[k]
    # 1C24: the targets, from position 16 down, skipping the clubs of the six original finalists
    if any(ent[1:]):
        t = 16
        for k in range(1, 7):
            if ent[k]:
                while L[t] in orig:
                    t -= 1
                tgt[k] = t
                t -= 1
    # 2836: the entries become list positions; the three block swaps of 27AA move the entries with them
    cp = list(L)
    for k in range(1, 7):
        if ent[k]:
            ent[k] = cp.index(ent[k], 1)
    for base in BOUNDS:
        for i in range(1, 4):
            a, b = base + i, base - 3 + i
            cp[a], cp[b] = cp[b], cp[a]
            for k in range(1, 7):
                if ent[k] == b:
                    ent[k] += STEP[0]
                elif ent[k] == a:
                    ent[k] = (ent[k] + STEP[1]) & 255
    L = cp                                                 # 2A76: the copy becomes the list
    for k in range(1, 7):                                  # 2A76: each finalist swaps with its target
        if ent[k]:
            L[ent[k]], L[tgt[k]] = L[tgt[k]], L[ent[k]]
            hits['finalists'] += 1
    while True:                                            # 28E5: foreign clubs of the positions 17..80 go to 96
        for i in range(17, 81):
            if not ishome(L[i]):
                x = L[i]
                L[i:0x60] = L[i + 1:0x61]
                L[0x60] = x
                hits['28E5'] += 1
                break
        else:
            break
    p = 17
    while True:                                            # 2956: home top-level clubs of 18..96 go to 17
        for i in range(p + 1, 0x61):
            if level(L[i]) == 0 and ishome(L[i]):
                x = L[i]
                L[18:i + 1] = L[17:i]
                L[17] = x
                p += 1
                hits['2956'] += 1
                break
        else:
            break
    while True:                                            # 29E7: home top-level clubs of 97..176 go to 17
        for i in range(0x61, 0xB1):
            if ishome(L[i]) and level(L[i]) == 0:
                L[0x60], L[i] = L[i], L[0x60]
                x = L[0x60]
                L[18:0x61] = L[17:0x60]
                L[17] = x
                hits['29E7'] += 1
                break
        else:
            break
    return L[1:], ent[1:], tgt[1:], hits


def inputs(old, country):
    home = old[HOME]
    return (list(old[LIST:LIST + 176]), list(old[GAME + 9:GAME + 15]),
            lambda c: old[CLUB + (c - 1) * 62 + 0x37], lambda c: country(c) == home)


def differences(old, new, country):
    """The failures of the reorder against the new save: positions, entries, targets."""
    lst, ent, level, ishome = inputs(old, country)
    L, e, t, hits = reorder(lst, ent, level, ishome)
    bad = [('list', i + 1) for i in range(176) if L[i] != new[LIST + i]]
    bad += [('entry', k + 1) for k in range(6) if e[k] != new[GAME + 9 + k]]
    bad += [('target', k + 1) for k in range(6) if t[k] != new[GAME + 0x13 + k]]
    return bad, hits


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T187 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T187 listing ok: {len(CITED)} cited instructions, the tables DS:02D8 and DS:0360')
    paths = [SAVES / n / 'SAVE1.1-0' for n in (SOURCE, TARGET)]
    if not all(p.exists() for p in paths) or not LEAGUE.exists():
        print('T187 states skipped: saves or the league file missing under .cache (rule 14)')
        return
    old, new = (p.read_bytes() for p in paths)
    lf = LEAGUE.read_bytes()

    def country(c):
        return lf[2934 + c - 1]
    bad, hits = differences(old, new, country)
    if bad:
        raise SystemExit(f'T187 FAILED: {bad[:6]} ({len(bad)} differences)')
    moved = sum(old[LIST + i] != new[LIST + i] for i in range(176))
    for name, off in (('a list position', LIST + 30), ('an entry', GAME + 9), ('a target', GAME + 0x13)):
        m = bytearray(new)
        m[off] ^= 1
        if not differences(old, bytes(m), country)[0]:
            raise SystemExit(f'mutation NOT refused: {name}')
    m = bytearray(old)                                   # a changed finalist, level or list position changes the result
    m[GAME + 9] = m[GAME + 10]
    if not differences(bytes(m), new, country)[0]:
        raise SystemExit('mutation NOT refused: a finalist')
    print(f'T187 ok: 176 list positions, 6 entries and 6 targets reproduced ({moved} positions move); hits {hits}; '
          'four changed copies refused')
    row = {'old_sha256': sha(old), 'new_sha256': sha(new), 'positions': 176, 'positions_moved': moved,
           'entries': list(new[GAME + 9:GAME + 15]), 'targets': list(new[GAME + 0x13:GAME + 0x19]), 'hits': hits}
    if RECORD.exists() and json.loads(RECORD.read_text()) != {'task': 'T187', **row}:
        raise SystemExit('T187 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T187', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
