#!/usr/bin/env python3
"""T188: the domestic cups of the kinds 3 and 4: the round draws of 06E8:0AD1 with 0926, 0A44, 09AE, 08A3 and 1B55:1735 (F186).

    python3 runs/T188/check.py --check       the listing, then (with .cache) the twelve saved games
    python3 runs/T188/check.py --record      write cups-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F186 cites are present.
2. The tables (committed, static/1-0-exe/data): the next-round weeks DS:02FC + w (kind 3: 8, 14, 18, 25, 31, 37;
   kind 4: 23, 29, 35, 41, 46, 51), the kind of each week DS:A26A + w, the venue bytes DS:113C..113F.
3. The states (private, .cache/saves, every save): the calendar [DS:D7CA] (kind, opponent, venue per club and week),
   the score bytes [DS:D7CE] (58 per club: low nibble goals for, high nibble against) and the club list. F186's rules,
   for the cup of kind k with the round weeks W1..W6 (sizes 64, 32, 16, 8, 4, 2):
   R1 round 1: kind 3 = the clubs of the list positions 17-80; kind 4 = the first 64 clubs of the home country in list order.
   R2 round i+1 = the winners of round i (`1735`: goals for > goals against, or the venue byte's high nibble is 8).
   R3 the rounds are contiguous and have the sizes above.
   R4 each round's entries pair up: the opponent is a member of the same round with this club as opponent.
   R5 the venues: a pair has low nibbles 1 and 0 (home and away), or 2 and 2 in the single matches (kind 3 after
      week 0x19, kind 4 after week 0x29); the high nibble is 1 (drawn), 4 (played) or 8 (played, tie-break flag).
   R6 the final's two clubs are in game bytes +0xF, +0x10 (kind 3) and +0x11, +0x12 (kind 4).
   The draws are random: checked against their rules, not replayed.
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

RECORD = HERE / 'cups-r0001.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
CODE = ROOT / 'static/1-0-exe/code'
ROUNDS = {3: (8, 14, 18, 25, 31, 37), 4: (23, 29, 35, 41, 46, 51)}
SIZES = (64, 32, 16, 8, 4, 2)
SINGLE = {3: 0x19, 4: 0x29}       # the weeks above this are single matches (3B99's x = 1)

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
FIX, RES, LIST, GAME, HOME = OFF['[DS:D7CA]'], OFF['[DS:D7CE]'], OFF['DS:D7D6'], OFF['[DS:D7D2]'], OFF['DS:DCD8']

CITED = [   # (file, the listing's line)
    ('seg_01EF_04.asm', '2D43  9A D1 0A E8 06  call far 06E8:0AD1'),
    ('seg_01EF_04.asm', '2D4C  9A D1 0A E8 06  call far 06E8:0AD1'),
    ('seg_01EF_07.asm', '4D78  3C 03           cmp al, 3'),
    ('seg_01EF_07.asm', '4D83  26 80 3D 25     cmp byte ptr es:[di], 0x25'),
    ('seg_01EF_07.asm', '4D89  26 80 3D 33     cmp byte ptr es:[di], 0x33'),
    ('seg_01EF_07.asm', '4D95  9A 6A 10 E8 06  call far 06E8:106A'),
    ('seg_01EF_07.asm', '4DAA  9A D1 0A E8 06  call far 06E8:0AD1'),
    ('seg_06E8_02.asm', '1071  8A 85 FC 02     mov al, byte ptr [di + 0x2fc]'),
    ('seg_06E8_01.asm', '0AE3  75 53           jne 0xb38'),
    ('seg_06E8_01.asm', '0AED  E8 36 FE        call 0x926'),
    ('seg_06E8_01.asm', '0AFB  E8 46 FF        call 0xa44'),
    ('seg_06E8_01.asm', '0B46  E8 DD FD        call 0x926'),
    ('seg_06E8_01.asm', '0B8C  E8 B5 FE        call 0xa44'),
    ('seg_06E8_01.asm', '0B9E  E8 02 FD        call 0x8a3'),
    ('seg_06E8_01.asm', '092D  36 C7 45 FC 40 00 mov word ptr ss:[di - 4], 0x40'),
    ('seg_06E8_01.asm', '093A  C7 46 FE 11 00  mov word ptr [bp - 2], 0x11'),
    ('seg_06E8_01.asm', '0957  83 7E FE 50     cmp word ptr [bp - 2], 0x50'),
    ('seg_06E8_01.asm', '0978  9A 8E 1B 55 1B  call far 1B55:1B8E'),
    ('seg_06E8_01.asm', '0A85  26 80 7D 01 00  cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_01.asm', '0A92  36 3A 45 06     cmp al, byte ptr ss:[di + 6]'),
    ('seg_06E8_01.asm', '0AA5  9A 35 17 55 1B  call far 1B55:1735'),
    ('seg_06E8_01.asm', '0ACA  E8 E1 FE        call 0x9ae'),
    ('seg_06E8_01.asm', '09B9  3C 25           cmp al, 0x25'),
    ('seg_06E8_01.asm', '09BD  3C 33           cmp al, 0x33'),
    ('seg_06E8_01.asm', '09F4  9A 1C 4B 55 1B  call far 1B55:4B1C'),
    ('seg_06E8_01.asm', '0A23  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_01.asm', '0A3B  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_1B55_03.asm', '1752  9A E3 01 2A 23  call far 232A:01E3'),
    ('seg_1B55_03.asm', '175A  3A 46 FD        cmp al, byte ptr [bp - 3]'),
    ('seg_1B55_03.asm', '177C  24 F0           and al, 0xf0'),
    ('seg_1B55_03.asm', '1783  3D 08 00        cmp ax, 8'),
    ('seg_1B55_07.asm', '4B31  26 00 45 35     add byte ptr es:[di + 0x35], al'),
    ('seg_1B55_07.asm', '4B38  26 00 45 34     add byte ptr es:[di + 0x34], al'),
    ('seg_1B55_07.asm', '4B43  E8 49 FF        call 0x4a8f'),
    ('seg_1B55_07.asm', '4ABB  26 83 7D 28 00  cmp word ptr es:[di + 0x28], 0'),
    ('seg_1B55_07.asm', '4AEF  83 7E FE 01     cmp word ptr [bp - 2], 1'),
    ('seg_1B55_07.asm', '4B01  7E 05           jle 0x4b08'),
    ('seg_232A_01.asm', '01E9  24 0F           and al, 0xf'),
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
    for kind, ws in ROUNDS.items():
        for w, w2 in zip(ws, ws[1:]):
            if ds[0x2FC + w] != w2:
                errs.append(f'DS:02FC+{w}')
        for w in ws:
            if ds[0xA26A + w] != kind:
                errs.append(f'DS:A26A+{w}')
    if (ds[0x2FC + 37], ds[0x2FC + 51]) != (0, 6):      # the finals' own entries: never used (4D83, 4D89 skip them)
        errs.append('DS:02FC finals')
    if [ds[0x113C + i] for i in range(4)] != [1, 2, 0, 2]:
        errs.append('DS:113C')
    return errs


def cal(img, c, w):
    x = FIX + (c - 1) * 174 + 3 * (w - 1)
    return tuple(img[x:x + 3])


def members(img, kind, w):
    return {c for c in range(1, 177) if cal(img, c, w)[0] == kind and cal(img, c, w)[1]}


def won(img, club, w):
    """1B55:1735: goals for above goals against, or the venue byte's high nibble is 8."""
    b = img[RES + (club - 1) * 58 + w - 1]
    return (b & 15) > (b >> 4) or (cal(img, club, w)[2] >> 4) == 8


def rules(img, lst, country):
    """{rule: (checked, failures)} on one game; `lst` the list at the draws, `country` a function."""
    home = img[HOME]
    out = {k: [0, []] for k in ('R1 round 1', 'R2 survivors', 'R3 rounds and sizes', 'R4 pairs', 'R5 venues', 'R6 finals')}
    first = {3: set(lst[16:80]), 4: set()}
    for c in lst:
        if country(c) == home and len(first[4]) < 64:
            first[4].add(c)
    for kind, ws in ROUNDS.items():
        mem = [members(img, kind, w) for w in ws]
        drawn = [i for i, m in enumerate(mem) if m]
        if drawn and drawn != list(range(len(drawn))):
            out['R3 rounds and sizes'][1].append((kind, 'gap'))
        for i in drawn:
            out['R3 rounds and sizes'][0] += 1
            if len(mem[i]) != SIZES[i]:
                out['R3 rounds and sizes'][1].append((kind, ws[i], len(mem[i])))
            pairs_ok = True
            for c in mem[i]:
                _, o, v = cal(img, c, ws[i])
                out['R4 pairs'][0] += 1
                if o not in mem[i] or cal(img, o, ws[i])[1] != c:
                    out['R4 pairs'][1].append((kind, ws[i], c))
                    pairs_ok = False
            if not pairs_ok:
                continue
            single = ws[i] > SINGLE[kind]
            for c in mem[i]:
                v, vo = cal(img, c, ws[i])[2], cal(img, cal(img, c, ws[i])[1], ws[i])[2]
                out['R5 venues'][0] += 1
                bad = ({v & 15, vo & 15} != {2}) if single else ({v & 15, vo & 15} != {0, 1})
                bad = bad or (v >> 4) not in (1, 4, 8)         # drawn 1, played 4, played with the tie-break flag 8
                if bad:
                    out['R5 venues'][1].append((kind, ws[i], c))
        if drawn:
            out['R1 round 1'][0] += 1
            if mem[0] != first[kind]:
                out['R1 round 1'][1].append((kind, len(mem[0] ^ first[kind])))
        for i in drawn[:-1]:
            out['R2 survivors'][0] += 1
            if mem[i + 1] != {c for c in mem[i] if won(img, c, ws[i])}:
                out['R2 survivors'][1].append((kind, ws[i]))
        if len(drawn) == 6:
            out['R6 finals'][0] += 1
            at = GAME + (0xF if kind == 3 else 0x11)
            if {img[at], img[at + 1]} != mem[5]:
                out['R6 finals'][1].append((kind, 'final'))
    return {k: tuple(v) for k, v in out.items()}


def mutations(img):
    """Changed copies that the rules must refuse (a save with at least three rounds of kind 3)."""
    m3 = [members(img, 3, w) for w in ROUNDS[3]]
    c = min(m3[2])
    x = FIX + (c - 1) * 174 + 3 * (ROUNDS[3][2] - 1)
    out = {}
    m = bytearray(img)
    m[x + 1] ^= 1
    out['an opponent of round 3 changes'] = bytes(m)
    m = bytearray(img)
    y = FIX + (min(m3[1]) - 1) * 174 + 3 * (ROUNDS[3][1] - 1)
    m[y:y + 3] = bytes((5, 0, 0))
    out['a club leaves round 2'] = bytes(m)
    m = bytearray(img)
    m[x + 2] ^= 3
    out['a venue changes'] = bytes(m)
    m = bytearray(img)
    m[GAME + 0xF] ^= 1
    out['a finalist byte changes'] = bytes(m)
    return out


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T188 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T188 listing ok: {len(CITED)} cited instructions, the round tables')
    files = sorted(SAVES.glob('*/SAVE1.1-0')) if SAVES.exists() else []
    if not files or not LEAGUE.exists():
        print('T188 states skipped: no saves or league file under .cache (rule 14)')
        return
    lf = LEAGUE.read_bytes()

    def country(c):
        return lf[2934 + c - 1]
    row = {'states': {}}
    total = {}
    for p in files:
        img = p.read_bytes()
        lst = list(img[LIST:LIST + 176])
        res = rules(img, lst, country)
        bad = {k: (len(v[1]), v[1][:3]) for k, v in res.items() if v[1]}
        if bad:
            raise SystemExit(f'T188 FAILED: {p.parent.name}: {bad}')
        row['states'][p.parent.name] = {'sha256': sha(img), 'checked': {k: v[0] for k, v in res.items()}}
        for k, v in res.items():
            total[k] = total.get(k, 0) + v[0]
    deep = SAVES / 'post-league30' / 'SAVE1.1-0'
    img = deep.read_bytes()
    lst = list(img[LIST:LIST + 176])
    muts = mutations(img)
    for name, m in muts.items():
        if not any(v[1] for v in rules(m, lst, country).values()):
            raise SystemExit(f'mutation NOT refused: {name}')
    m = bytearray(img)                                    # the list changes: a round-1 club leaves positions 17-80
    m[LIST + 20], m[LIST + 100] = m[LIST + 100], m[LIST + 20]
    if not rules(bytes(m), list(m[LIST:LIST + 176]), country)['R1 round 1'][1]:
        raise SystemExit('mutation NOT refused: the list changes')
    print(f'T188 ok: {len(files)} saves {total}; {len(muts) + 1} changed copies refused')
    if RECORD.exists():
        rec = json.loads(RECORD.read_text())
        if any(rec['states'].get(k) != v for k, v in row['states'].items()):
            raise SystemExit('T188 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T188', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
