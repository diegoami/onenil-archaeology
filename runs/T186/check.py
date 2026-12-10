#!/usr/bin/env python3
"""T186: the new season's cup entrants, 06E8:0E75 with 0C23, 0C68, 0CD0, 0DCC, 08A3 and 1B55:74AF (F184).

    python3 runs/T186/check.py --check       the listing, then (with .cache) the saves
    python3 runs/T186/check.py --record      write cups-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F184 cites are present.
2. The states (private, .cache): the season-end pair `post-league30` (week 56, the old season) -> `new-season`
   (week 0) and a new game's save `interrupted-week-file` (season 1). The cups of kinds 6, 7 and 8 are the calendar
   entries of week 10 (kind, opponent, venue) and week 12 (the second leg). F184's rules, per cup k with its quota
   q (1, 1, 2):
   R1 the entrants: the seeds (cup 6: list positions 1-4 and 17; cup 7: positions 5-8; cup 8: positions 9-16 and
      18; the later cups only the clubs not yet in an earlier cup), then the clubs whose byte +0x38 is k, are in the
      cup. The byte is the old season's (week 56) after `74AF`, with the week-57 final's second finalist at 6
      (a new game: DS:02A1 for the list positions 17-20, 6, 7, 8, 8).
   R2 the draws: every other entrant is a club of the list positions 81-176 of a foreign country (the game's home
      country DS:DCD8 is excluded), at most q per country, and the cup has 32 entrants.
   R3 the three cups are disjoint (96 clubs).
   R4 week 10: the opponent is an entrant of the same kind who has this club as opponent; the venues are 1
      (home) and 0 (away), 16 of each.
   R5 week 12: the club that was away in week 10 is home against the same opponent (venue 0x11), the other away
      (0x10); the clubs outside the cups have (5, 0, 0) in weeks 10 and 12.
   The draws and the pairing are random: they are checked against their rules, not replayed.
Records hold digests and counts (rule 14).
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'data'))
import save  # noqa: E402

RECORD = HERE / 'cups-r0001.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
SOURCE, TARGET, NEWGAME = 'post-league30', 'new-season', 'interrupted-week-file'
CODE = ROOT / 'static/1-0-exe/code'
CUPS = ((6, 1), (7, 1), (8, 2))      # (kind, the quota per country of the first draw pass)
NEWGAME_PLUS38 = {17: 6, 18: 7, 19: 8, 20: 8}    # 01EF:3CDA: DS:02A1 + i for the list positions 17..20

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
HIST, FIX, CLUB, LIST, GAME, HOME = (OFF['[DS:DCBC]'], OFF['[DS:D7CA]'], OFF['[DS:D7C2]'], OFF['DS:D7D6'],
                                     OFF['[DS:D7D2]'], OFF['DS:DCD8'])

CITED = [   # (file, the listing's line)
    ('seg_06E8_02.asm', '0E84  9A AF 74 55 1B  call far 1B55:74AF'),
    ('seg_06E8_02.asm', '0F40  BF 26 D8        mov di, 0xd826'),
    ('seg_06E8_02.asm', '0F4C  9A C2 01 BC 24  call far 24BC:01C2'),
    ('seg_06E8_02.asm', '0F6C  83 7E FE 04     cmp word ptr [bp - 2], 4'),
    ('seg_06E8_02.asm', '0F7B  E8 A5 FC        call 0xc23'),
    ('seg_06E8_02.asm', '0F83  6A 06           push 6'),
    ('seg_06E8_02.asm', '0F88  E8 41 FE        call 0xdcc'),
    ('seg_06E8_02.asm', '0FC5  6A 07           push 7'),
    ('seg_06E8_02.asm', '0FCA  E8 FF FD        call 0xdcc'),
    ('seg_06E8_02.asm', '1007  A0 E7 D7        mov al, byte ptr [0xd7e7]'),
    ('seg_06E8_02.asm', '1021  E8 FF FB        call 0xc23'),
    ('seg_06E8_02.asm', '1024  6A 08           push 8'),
    ('seg_06E8_02.asm', '1029  E8 A0 FD        call 0xdcc'),
    ('seg_06E8_02.asm', '0C29  36 FF 45 FA     inc word ptr ss:[di - 6]'),
    ('seg_06E8_02.asm', '0C33  88 85 FB D4     mov byte ptr [di - 0x2b05], al'),
    ('seg_06E8_02.asm', '0C3F  36 C6 85 47 FF 01 mov byte ptr ss:[di - 0xb9], 1'),
    ('seg_06E8_02.asm', '0C5F  36 FE 85 C7 FE  inc byte ptr ss:[di - 0x139]'),
    ('seg_06E8_02.asm', '0C8C  26 8A 45 38     mov al, byte ptr es:[di + 0x38]'),
    ('seg_06E8_02.asm', '0C90  3A 46 06        cmp al, byte ptr [bp + 6]'),
    ('seg_06E8_02.asm', '0CE0  36 83 7D FA 20  cmp word ptr ss:[di - 6], 0x20'),
    ('seg_06E8_02.asm', '0CF2  05 50 00        add ax, 0x50'),
    ('seg_06E8_02.asm', '0D12  9A 8E 1B 55 1B  call far 1B55:1B8E'),
    ('seg_06E8_02.asm', '0D35  36 80 BD 47 FF 00 cmp byte ptr ss:[di - 0xb9], 0'),
    ('seg_06E8_02.asm', '0D6A  3B 46 06        cmp ax, word ptr [bp + 6]'),
    ('seg_06E8_02.asm', '0D8F  E8 91 FE        call 0xc23'),
    ('seg_06E8_02.asm', '0DA6  05 50 00        add ax, 0x50'),
    ('seg_06E8_02.asm', '0DB3  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_06E8_02.asm', '0DD8  E8 8D FE        call 0xc68'),
    ('seg_06E8_02.asm', '0DE9  9A 22 02 BC 24  call far 24BC:0222'),
    ('seg_06E8_02.asm', '0DF2  E8 DB FE        call 0xcd0'),
    ('seg_06E8_02.asm', '0DF8  36 83 7D FA 20  cmp word ptr ss:[di - 6], 0x20'),
    ('seg_06E8_02.asm', '0E02  E8 CB FE        call 0xcd0'),
    ('seg_06E8_02.asm', '0E0F  E8 91 FA        call 0x8a3'),
    ('seg_06E8_02.asm', '0E33  26 8A 45 02     mov al, byte ptr es:[di + 2]'),
    ('seg_06E8_02.asm', '0E66  9A 99 3B 55 1B  call far 1B55:3B99'),
    ('seg_06E8_01.asm', '08CC  9A 6D 07 2A 23  call far 232A:076D'),
    ('seg_06E8_01.asm', '08E4  9A 03 02 BC 24  call far 24BC:0203'),
    ('seg_06E8_01.asm', '0915  9A 99 3B 55 1B  call far 1B55:3B99'),
    ('seg_1B55_06.asm', '3C1B  8A 85 3C 11     mov al, byte ptr [di + 0x113c]'),
    ('seg_1B55_06.asm', '3C6F  8A 85 3E 11     mov al, byte ptr [di + 0x113e]'),
    ('seg_1B55_11.asm', '7436  C7 46 FE 12 00  mov word ptr [bp - 2], 0x12'),
    ('seg_1B55_11.asm', '744D  26 8A 45 FA     mov al, byte ptr es:[di - 6]'),
    ('seg_1B55_11.asm', '7470  26 88 55 FA     mov byte ptr es:[di - 6], dl'),
    ('seg_1B55_11.asm', '74A7  26 88 45 38     mov byte ptr es:[di + 0x38], al'),
    ('seg_1B55_11.asm', '74D4  26 80 7D 38 06  cmp byte ptr es:[di + 0x38], 6'),
    ('seg_1B55_11.asm', '74E5  6A 04           push 4'),
    ('seg_1B55_11.asm', '74EA  E8 8B FF        call 0x7478'),
    ('seg_1B55_11.asm', '7507  26 80 7D 38 08  cmp byte ptr es:[di + 0x38], 8'),
    ('seg_1B55_11.asm', '7518  6A 03           push 3'),
    ('seg_1B55_11.asm', '751D  E8 58 FF        call 0x7478'),
    ('seg_1B55_11.asm', '7532  26 80 7D 38 08  cmp byte ptr es:[di + 0x38], 8'),
    ('seg_1B55_11.asm', '753C  E8 F3 FE        call 0x7432'),
    ('seg_1B55_11.asm', '7389  26 88 45 38     mov byte ptr es:[di + 0x38], al'),
    ('seg_1B55_11.asm', '73EB  E8 E8 FE        call 0x72d6'),
    ('seg_1B55_11.asm', '73FB  E8 D8 FE        call 0x72d6'),
    ('seg_1B55_11.asm', '740B  E8 C8 FE        call 0x72d6'),
    ('seg_1B55_11.asm', '741B  E8 B8 FE        call 0x72d6'),
    ('seg_1B55_11.asm', '742B  E8 A8 FE        call 0x72d6'),
    ('seg_01EF_04.asm', '2D71  26 C6 45 38 0A  mov byte ptr es:[di + 0x38], 0xa'),
    ('seg_01EF_06.asm', '3D23  8A 85 A1 02     mov al, byte ptr [di + 0x2a1]'),
    ('seg_01EF_06.asm', '3D2A  26 88 45 38     mov byte ptr es:[di + 0x38], al'),
    ('seg_0000_01.asm', '003E  9A DA 3C EF 01  call far 01EF:3CDA'),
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


def qualify(lst, plus38, hist):
    """1B55:74AF on the list (1-based positions), the club bytes +0x38 {club: v} (changed in place) and the
    history record `hist` (bytes 0..11: the finalists of the kinds 3, 4, 6, 7, 8 at 2k-6, 2k-5)."""
    def f7478(idx, v):                      # the club hist[2*idx-6] gets min(+0x38, v)
        c = hist[2 * idx - 6]
        plus38[c] = min(plus38[c], v)

    def f7432(v):                           # the first club from position 18 with +0x38 > v gets v
        for i in range(18, 177):
            if plus38[lst[i - 1]] > v:
                plus38[lst[i - 1]] = v
                return

    c = hist[3]
    if plus38[c] == 6 or lst[16] == c:
        f7478(4, 7)
    c = hist[1]
    if plus38[c] < 8 or lst[16] == c:
        f7478(3, 8)
    if plus38[lst[17]] <= 8:
        f7432(8)
    return plus38


def seeds(lst, kind, entered):
    """0E75's seeds of the cup `kind`; the later cups skip the clubs already entered."""
    if kind == 6:
        return lst[0:4] + [lst[16]]
    if kind == 7:
        return [c for c in lst[4:8] if c not in entered]
    return [c for c in lst[8:16] + [lst[17]] if c not in entered]


def cal(img, c, w):
    x = FIX + (c - 1) * 174 + 3 * (w - 1)
    return tuple(img[x:x + 3])


def rules(img, lst, plus38, country):
    """{rule: (checked, failures)} for the cups of one state `img`; `lst` the club list and `plus38` the club bytes
    +0x38 as they are at 0E75 time (the state's own list is later reordered, T186 note), `country` a function."""
    home = img[HOME]
    out = {k: [0, []] for k in ('R1 the entrants', 'R2 the draws', 'R3 three disjoint cups of 32',
                                'R4 week 10 pairs and venues', 'R5 week 12 second leg and the others')}
    members, entered = {}, set()
    for kind, quota in CUPS:
        members[kind] = {c for c in range(1, 177) if cal(img, c, 10)[0] == kind and cal(img, c, 10)[1] > 0}
        s = seeds(lst, kind, entered)
        base = set(s) | {c for c in lst if plus38[c] == kind and c not in entered}
        out['R1 the entrants'][0] += len(base)
        out['R1 the entrants'][1] += [(kind, c) for c in sorted(base - members[kind])]
        draws = members[kind] - base
        pool = set(lst[80:])
        cnt = Counter(country(c) for c in draws)
        out['R2 the draws'][0] += len(draws)
        out['R2 the draws'][1] += [(kind, c) for c in sorted(draws) if c not in pool or country(c) == home]
        out['R2 the draws'][1] += [(kind, 'country', k) for k, n in cnt.items() if n > quota]
        entered |= members[kind]
    r3 = out['R3 three disjoint cups of 32']
    r3[0] = 3
    r3[1] += [k for k in members if len(members[k]) != 32]
    if len(set().union(*members.values())) != 96:
        r3[1].append('union')
    for kind in members:
        for c in members[kind]:
            k1, o1, v1 = cal(img, c, 10)
            k2, o2, v2 = cal(img, o1, 10)
            out['R4 week 10 pairs and venues'][0] += 1
            if o1 not in members[kind] or o2 != c or k2 != k1 or {v1, v2} != {0, 1}:
                out['R4 week 10 pairs and venues'][1].append((kind, c))
            out['R5 week 12 second leg and the others'][0] += 1
            if cal(img, c, 12) != (kind, o1, 0x11 if v1 == 0 else 0x10):
                out['R5 week 12 second leg and the others'][1].append((kind, c))
        homes = sum(cal(img, c, 10)[2] == 1 for c in members[kind])
        if homes != 16:
            out['R4 week 10 pairs and venues'][1].append((kind, 'homes', homes))
    allm = set().union(*members.values())
    for c in range(1, 177):
        if c not in allm:
            out['R5 week 12 second leg and the others'][0] += 1
            if cal(img, c, 10) != (5, 0, 0) or cal(img, c, 12) != (5, 0, 0):
                out['R5 week 12 second leg and the others'][1].append(('outside', c))
    return {k: tuple(v) for k, v in out.items()}


def season_end_state(old, new):
    """The +0x38 at 0E75 time for the season-end pair: the old save's bytes, the week-57 final's second finalist
    at 6 (derived: the old save is week 56), then 74AF with the new save's history record."""
    lst = list(old[LIST:LIST + 176])
    hist = list(new[HIST:HIST + 59])
    plus38 = {c: old[CLUB + (c - 1) * 62 + 0x38] for c in range(1, 177)}
    plus38[hist[7]] = 6
    return qualify(lst, plus38, hist)


def newgame_state(img):
    lst = list(img[LIST:LIST + 176])
    plus38 = {c: 10 for c in range(1, 177)}
    for i, v in NEWGAME_PLUS38.items():
        plus38[lst[i - 1]] = v
    return plus38


def sha(x):
    return hashlib.sha256(x).hexdigest()


def mutations(img, lst, country):
    """Changed copies that the rules must refuse."""
    home = img[HOME]
    members6 = [c for c in range(1, 177) if cal(img, c, 10)[0] == 6 and cal(img, c, 10)[1] > 0]
    out = {}
    m = bytearray(img)                       # a seed leaves its cup
    for w in (10, 12):
        x = FIX + (lst[0] - 1) * 174 + 3 * (w - 1)
        m[x:x + 3] = bytes((5, 0, 0))
    out['a seed leaves its cup'] = bytes(m)
    m = bytearray(img)                       # an opponent byte changes
    m[FIX + (members6[0] - 1) * 174 + 3 * 9 + 1] ^= 1
    out['a week-10 opponent changes'] = bytes(m)
    m = bytearray(img)                       # the venue of a second leg changes
    m[FIX + (members6[0] - 1) * 174 + 3 * 11 + 2] ^= 1
    out['a week-12 venue changes'] = bytes(m)
    drawn = [c for c in members6 if c in lst[80:] and country(c) != home]
    m = bytearray(img)                       # a draw is swapped for a club of the home country
    homec = next(c for c in lst[80:] if country(c) == home and cal(img, c, 10)[0] == 5)
    for w in (10, 12):
        a, b = FIX + (drawn[0] - 1) * 174 + 3 * (w - 1), FIX + (homec - 1) * 174 + 3 * (w - 1)
        m[a:a + 3], m[b:b + 3] = img[b:b + 3], img[a:a + 3]
    out['a draw is a home club'] = bytes(m)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T186 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T186 listing ok: {len(CITED)} cited instructions')
    paths = [SAVES / n / 'SAVE1.1-0' for n in (SOURCE, TARGET, NEWGAME)]
    if not all(p.exists() for p in paths) or not LEAGUE.exists():
        print('T186 states skipped: saves or the league file missing under .cache (rule 14)')
        return
    old, new, ng = (p.read_bytes() for p in paths)
    lf = LEAGUE.read_bytes()

    def country(c):
        return lf[2934 + c - 1]
    row = {'states': {}}
    for name, img, lst, plus38 in (('season end', new, list(old[LIST:LIST + 176]), season_end_state(old, new)),
                                   ('new game', ng, list(ng[LIST:LIST + 176]), newgame_state(ng))):
        res = rules(img, lst, plus38, country)
        bad = {k: (len(v[1]), v[1][:3]) for k, v in res.items() if v[1]}
        if bad:
            raise SystemExit(f'T186 FAILED: {name}: {bad}')
        for mname, m in mutations(img, lst, country).items():
            if not any(v[1] for v in rules(m, lst, plus38, country).values()):
                raise SystemExit(f'mutation NOT refused: {name}: {mname}')
        members = {k: sorted(c for c in range(1, 177) if cal(img, c, 10)[0] == k and cal(img, c, 10)[1] > 0)
                   for k, _ in CUPS}
        row['states'][name] = {'sha256': sha(img), 'checked': {k: v[0] for k, v in res.items()},
                               'members_sha256': {str(k): sha(bytes(v)) for k, v in members.items()},
                               'qualified': {str(k): sum(1 for v in plus38.values() if v == k) for k, _ in CUPS}}
        print(f'  {name}: {row["states"][name]["checked"]}')
    # the 74AF branch the week-56 state shows: the club at list position 19 is lifted to 8
    lst = list(old[LIST:LIST + 176])
    before = {c: old[CLUB + (c - 1) * 62 + 0x38] for c in range(1, 177)}
    after = season_end_state(old, new)
    lifted = sorted(c for c in before if before[c] != after[c])
    if lifted != [lst[18], new[HIST + 7]]:
        raise SystemExit(f'T186 FAILED: 74AF lifted {lifted}')
    row['lifted'] = {'by 7432 (list position 19)': after[lst[18]], 'by the final (kind 6)': after[new[HIST + 7]]}
    print(f'T186 ok: the season-end and the new-game states; four changed states refused each; lifted {row["lifted"]}')
    if RECORD.exists():
        rec = json.loads(RECORD.read_text())
        if any(rec['states'].get(k) != v for k, v in row['states'].items()) or rec['lifted'] != row['lifted']:
            raise SystemExit('T186 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T186', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
