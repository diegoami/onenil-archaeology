#!/usr/bin/env python3
"""T181: the division level of a club, 01EF:2142 with 1EAA (F179).

    python3 runs/T181/check.py --check       the listing, then (with .cache) every cached full save
    python3 runs/T181/check.py --record      write levels-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F179 cites are present.
2. The states (private, .cache/saves): in every full save the cache holds, for every list position i = 1..176
   (the list is the bytes at DS:D7D5 + i, the save block DS:D7D6) and its club c:
   +0x37 of the club record = the level of the position's range (1-16: 0, 17-32: 1, 33-48: 2, 49-64: 3,
   65-80: 4, 81-96: 5, 97-176: 6), except that a club of the range 81-96 whose country byte (the league file's
   R07, [DS:D7B6]) differs from the byte at DS:DCD8 has 6 (1B55:1B8E); and +0x36 = the position's place in its
   range (1..16) for a level below 5, else 0.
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

RECORD = HERE / 'levels-r0001.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
COUNTRY = 2934                  # league file R07: [DS:D7B6], one byte per club (F03 + the 30-byte header)
CODE = ROOT / 'static/1-0-exe/code'
RANGES = [(1, 16, 0), (17, 32, 1), (33, 48, 2), (49, 64, 3), (65, 80, 4), (81, 96, 5), (97, 176, 6)]

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
CLUB, LIST, HOME = OFF['[DS:D7C2]'], OFF['DS:D7D6'], OFF['DS:DCD8']

CITED = [   # (file, the listing's line)
    ('seg_01EF_03.asm', '1EEF  80 7E 06 05     cmp byte ptr [bp + 6], 5'),
    ('seg_01EF_03.asm', '1EFF  9A 8E 1B 55 1B  call far 1B55:1B8E'),
    ('seg_01EF_03.asm', '1F0B  26 C6 45 37 06  mov byte ptr es:[di + 0x37], 6'),
    ('seg_01EF_03.asm', '1F18  26 88 45 37     mov byte ptr es:[di + 0x37], al'),
    ('seg_01EF_03.asm', '1F29  26 88 45 36     mov byte ptr es:[di + 0x36], al'),
    ('seg_01EF_03.asm', '1F32  26 C6 45 36 00  mov byte ptr es:[di + 0x36], 0'),
    ('seg_01EF_03.asm', '1F3E  26 80 7D 01 01  cmp byte ptr es:[di + 1], 1'),
    ('seg_01EF_03.asm', '21BC  68 B0 00        push 0xb0'),
    ('seg_01EF_03.asm', '21C2  E8 E5 FC        call 0x1eaa'),
    ('seg_01EF_03.asm', '21CE  75 02           jne 0x21d2'),
    ('seg_1B55_03.asm', '1B9B  26 8A 45 FF     mov al, byte ptr es:[di - 1]'),
    ('seg_1B55_03.asm', '1B9F  3A 06 D8 DC     cmp al, byte ptr [0xdcd8]'),
    ('seg_01EF_04.asm', '2D11  9A 19 40 55 1B  call far 1B55:4019'),
    ('seg_01EF_04.asm', '2D17  E8 28 F4        call 0x2142'),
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


def level(i):
    return next(g for a, b, g in RANGES if a <= i <= b)


def rules(img, lf):
    """{rule: (checked, failing positions)} on one save."""
    home = img[HOME]
    out = {'+0x37 = the level of the list position': [0, []], '+0x36 = the place in the range (0 from level 5)': [0, []]}
    for i in range(1, 177):
        c = img[LIST + i - 1]
        rec = img[CLUB + (c - 1) * 62:CLUB + c * 62] if 1 <= c <= 176 else bytes(62)
        want = level(i)
        if want == 5 and lf[COUNTRY + c - 1] != home:
            want = 6
        place = (i - 1) % 16 + 1 if want < 5 else 0
        for rule, ok in (('+0x37 = the level of the list position', rec[0x37] == want),
                         ('+0x36 = the place in the range (0 from level 5)', rec[0x36] == place)):
            out[rule][0] += 1
            if not ok:
                out[rule][1].append(i)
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
        raise SystemExit('T181 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T181 listing ok: {len(CITED)} cited instructions')
    files = sorted(p for p in SAVES.glob('*/SAVE1.1-0') if p.stat().st_size == save.SIZE) if SAVES.exists() else []
    if not files or not LEAGUE.exists():
        print('T181 states skipped: no saves or league file under .cache (rule 14)')
        return
    lf = LEAGUE.read_bytes()
    row = {'league_sha256': sha(lf), 'states': {}}
    for p in files:
        img = p.read_bytes()
        res = rules(img, lf)
        bad = {k: (len(v[1]), v[1][:5]) for k, v in res.items() if v[1]}
        if bad:
            raise SystemExit(f'T181 FAILED: {p.parent.name}: {bad}')
        m = bytearray(img)                          # mutation: the level of the club at position 1
        m[CLUB + (img[LIST] - 1) * 62 + 0x37] ^= 1
        if not rules(bytes(m), lf)['+0x37 = the level of the list position'][1]:
            raise SystemExit('mutation NOT refused: a level byte')
        row['states'][p.parent.name] = {'sha256': sha(img), 'positions': res['+0x37 = the level of the list position'][0],
                                        'level_counts': [sum(1 for i in range(1, 177) if img[CLUB + (img[LIST + i - 1] - 1) * 62 + 0x37] == g) for g in range(7)]}
        print(f'  {p.parent.name}: 176 positions: +0x37 and +0x36 as predicted; levels {row["states"][p.parent.name]["level_counts"]}')
    print(f'T181 ok: {len(files)} saves; a changed level byte is refused')
    if RECORD.exists():                             # every state this cache holds must equal its recorded entry
        rec = json.loads(RECORD.read_text())
        if rec['league_sha256'] != row['league_sha256'] or any(rec['states'].get(k) != v for k, v in row['states'].items()):
            raise SystemExit('T181 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T181', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
