#!/usr/bin/env python3
"""T189: a new game's players: 1B55:6284 and 56E7 with 535B, 5284 (F172), 6557, 6507, 0D1C and 5516 (F187).

    python3 runs/T189/check.py --check       the listing and tables, then (with .cache) the saved games
    python3 runs/T189/check.py --record      write players-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F187 cites are present.
2. The tables (committed, static/1-0-exe/data): the formation rows DS:9404, the extra-slot map DS:0D84, the age and rating
   tables DS:12CE, 12CF, 12DE and the contract terms DS:1313.
3. The states (private, .cache/saves, the nine season-1 games of weeks 4-47; rule 14): for every player whose 8-byte
   record still names the club of his id (`20 (c - 1) + k`, k = 1..20):
   G1 the first draw after seeding the generator with the id is the record's byte +5 (all nine games; also for a slot
      emptied in some game of the set and refilled later, whose later draws differ: G2 and G3 skip those ids);
   G2 byte +2 is 535B's value from the next two draws and the record's age (all nine);
   G3 15-byte +9 is 5284's value from byte +2, the age and byte +3 (all nine, except the human club's own players, whom
      the game changes);
   G4 week 4 only (the weekly pass rewrites the rest): the position byte +7 of every player follows the club's formation
      row (DS:9404, DS:0D84); the 15-byte words +0..+3 are 5516's values; byte +0xD is 2 in at least 99 % of the players
      whose draw gives `random(n) == 1` and 0 or 2 in all the others; byte +0xC is the generated term less `random(57)` less the week, plus 0
      or a term (58, 116, 174, 232) in at least 99 % of the players.
   The generator is the 16-bit LCG of F175 seeded per player with his id (`56E7` 5746-574A and `5516` 553F-5543).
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

RECORD = HERE / 'players-r0001.json'
SAVES = ROOT / '.cache/saves'
CODE = ROOT / 'static/1-0-exe/code'
OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
P8, P15, CLUB, GAME = OFF['[DS:D7BA]'], OFF['[DS:D7BE]'], OFF['[DS:D7C2]'], OFF['[DS:D7D2]']
HUMAN = 130          # the human club of the witnessed games (F179)

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_10.asm', '62B2', 'mov al, byte ptr [di - 0x5d9e]'),
    ('seg_1B55_10.asm', '62B9', 'mov byte ptr es:[di + 0x32], al'),
    ('seg_1B55_10.asm', '62E8', 'mov word ptr es:[di - 2], dx'),
    ('seg_1B55_10.asm', '62F8', 'call 0x56e7'),
    ('seg_1B55_10.asm', '62FB', 'add word ptr [bp - 6], 0x14'),
    ('seg_1B55_10.asm', '62FF', 'cmp word ptr [bp - 4], 0xb0'),
    ('seg_1B55_10.asm', '651B', 'mov byte ptr es:[di + 0xd], 0'),
    ('seg_1B55_10.asm', '6523', 'mov byte ptr es:[di + 0xc], al'),
    ('seg_1B55_10.asm', '652A', 'mov byte ptr es:[di + 9], al'),
    ('seg_1B55_10.asm', '653C', 'call far 232A:00D5'),
    ('seg_1B55_10.asm', '654E', 'call far 232A:00F8'),
    ('seg_1B55_10.asm', '658C', 'jle 0x65b0'),
    ('seg_1B55_10.asm', '6591', 'mov al, byte ptr [0x1314]'),
    ('seg_1B55_10.asm', '65BF', 'call far 232A:076D'),
    ('seg_1B55_10.asm', '65C8', 'mov al, byte ptr [di + 0x1313]'),
    ('seg_1B55_10.asm', '65F8', 'push 3'),
    ('seg_1B55_10.asm', '6678', 'call far 232A:076D'),
    ('seg_1B55_10.asm', '669C', 'call 0x6507'),
    ('seg_1B55_09.asm', '574A', 'mov word ptr es:[di], ax'),
    ('seg_1B55_09.asm', '5753', 'mov byte ptr es:[di], al'),
    ('seg_1B55_09.asm', '5771', 'mov al, byte ptr [di - 0x6bfc]'),
    ('seg_1B55_09.asm', '57B0', 'mov byte ptr es:[di + 6], al'),
    ('seg_1B55_09.asm', '57B6', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '57BE', 'mov byte ptr es:[di + 5], al'),
    ('seg_1B55_09.asm', '57C2', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_1B55_09.asm', '57DD', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1B55_09.asm', '57EA', 'mov al, byte ptr [di + 0x12de]'),
    ('seg_1B55_09.asm', '580B', 'call 0x535b'),
    ('seg_1B55_09.asm', '580E', 'cmp byte ptr [0xda4], 0'),
    ('seg_1B55_09.asm', '583B', 'mov al, byte ptr [0xd78f]'),
    ('seg_1B55_09.asm', '585D', 'call 0x5284'),
    ('seg_1B55_09.asm', '587C', 'mov byte ptr es:[di + 9], dl'),
    ('seg_1B55_09.asm', '5882', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '589E', 'mov byte ptr es:[di + 6], dl'),
    ('seg_1B55_09.asm', '58AC', 'call far 24BC:0D1C'),
    ('seg_1B55_09.asm', '58CA', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_1B55_09.asm', '58E0', 'call 0x6557'),
    ('seg_1B55_09.asm', '58E5', 'call far 232A:076D'),
    ('seg_1B55_09.asm', '5901', 'sub byte ptr es:[di + 0xc], dl'),
    ('seg_1B55_09.asm', '5908', 'cmp byte ptr es:[di + 4], 0xb4'),
    ('seg_1B55_09.asm', '5940', 'call 0x53fb'),
    ('seg_1B55_09.asm', '5952', 'call 0x54a6'),
    ('seg_1B55_09.asm', '5963', 'call 0x5516'),
    ('seg_1B55_08.asm', '5373', 'call far 232A:076D'),
    ('seg_1B55_08.asm', '537B', 'call far 232A:076D'),
    ('seg_1B55_08.asm', '5392', 'mov al, byte ptr [di + 0x12ce]'),
    ('seg_1B55_08.asm', '539B', 'sub ax, dx'),
    ('seg_1B55_08.asm', '53A0', 'mov byte ptr es:[di + 2], al'),
    ('seg_1B55_08.asm', '53BC', 'inc byte ptr es:[di + 2]'),
    ('seg_1B55_08.asm', '5543', 'mov word ptr es:[di], ax'),
    ('seg_1B55_08.asm', '5570', 'call far 24BC:0D3F'),
    ('seg_1B55_08.asm', '557B', 'call far 232A:076D'),
    ('seg_1B55_08.asm', '5583', 'add word ptr es:[di], ax'),
    ('seg_1B55_08.asm', '55E8', 'mov al, byte ptr [di + 0x12cf]'),
    ('seg_1B55_08.asm', '55F8', 'div cx'),
    ('seg_1B55_08.asm', '5607', 'call far 232A:076D'),
    ('seg_1B55_08.asm', '5610', 'call far 232A:076D'),
    ('seg_1B55_08.asm', '562A', 'mov word ptr es:[di + 2], ax'),
    ('seg_24BC_02.asm', '0D2A', 'call 0xcdc'),
    ('seg_24BC_02.asm', '0D2D', 'cmp ax, 1'),
    ('seg_24BC_02.asm', '0D4C', 'call 0xcdc'),
    ('seg_24BC_02.asm', '0D4F', 'cmp ax, 1'),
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
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def ds_bytes():
    out = {}
    for f in sorted((ROOT / 'static/1-0-exe/data').glob('ds_2864_0*.hex')):
        prev = None                                 # the last row read: (its address, its bytes); a line '*' repeats it until the next row
        repeat = False
        for line in f.read_text().splitlines():
            m = re.match(r'^([0-9A-F]{4})  ((?:[0-9A-F]{2} )+)', line)
            if line == '*' and prev is not None:
                repeat = True
            elif m and not line.startswith(';'):
                at = int(m.group(1), 16)
                row = [int(b, 16) for b in m.group(2).split()]
                if repeat:
                    for a in range(prev[0] + len(prev[1]), at):
                        out[a] = prev[1][(a - prev[0]) % len(prev[1])]
                    repeat = False
                for i, b in enumerate(row):
                    out[at + i] = b
                prev = (at, row)
    return out


DS = ds_bytes()


def table_errors():
    errs = []
    want = {0x12CE: [26, 29], 0x12DE: [25, 28], 0x12CF: [29, 10, 8, 9, 9, 6, 6, 6, 6, 4, 4, 4, 3, 3],
            0x1313: [24, 58, 116, 174, 232], 0x0D92: [6, 3, 11, 5, 1, 9, 12], 0xA262: [19, 18, 17, 16, 15, 14, 18]}
    for a, vals in want.items():
        if [DS[a + i] for i in range(len(vals))] != vals:
            errs.append(f'DS:{a:04X}')
    for row in range(1, 27):   # the rows begin with the goalkeeper (slot 1) and the 11 starters
        if DS[0x9404 + 14 * row + 1] != 0 or len({DS[0x9404 + 14 * row + k] for k in range(1, 12)}) < 6:
            errs.append(f'DS:9404 row {row}')
    return errs


class Lcg:
    """24BC:0CDC: s := s * 0x7ABD + 0x1B0F (mod 2^16); random(n) = ((s * n) >> 16) + 1 (F175)."""

    def __init__(self, seed):
        self.s = seed

    def r(self, n):
        self.s = (self.s * 0x7ABD + 0x1B0F) & 0xFFFF
        return ((self.s * n) >> 16) + 1


def position(row, k):
    """56E7 5756-57A9: the position byte of slot k of a club whose formation row is `row`."""
    return DS[0x9404 + 14 * row + k] if k < 14 else DS[0x9404 + 14 * row + DS[0x0D84 + k]]


def is_keeper(k):
    return position(1, k) == 0


def rating_after_age(age, r, b):
    """1B55:5284 (F172 item 2)."""
    if r <= age <= r + 3:
        return b
    t = min(age - (r + 3), 15) if age > r + 3 else min((r - age) >> 1, 15)
    return (b * (16 - t)) >> 4 & 0xFF


def contract_term(rng, age, r):
    """1B55:6557 (65B0-669C): the term table DS:1313 indexed by a draw, by the age against the byte +2."""
    t = lambda i: DS[0x1313 + i]  # noqa: E731
    if age > r + 2:
        return t(1)
    if age < 0x16:
        return t(rng.r(2) + 2)
    if age < 0x19:
        return t(rng.r(3) + 1)
    if age <= r or age == r + 1:
        return t(rng.r(2) + 1)
    return t(rng.r(4))


def generate(pid, keeper, age, base, n):
    """The draws of 56E7 for one player after the seed is set (5746), in order."""
    g = Lcg(pid)
    out = {'d5': g.r(16)}
    if age == 0:                                           # 57C2-57F8: only for a zero age
        r1, r2 = g.r(7), g.r(7)
        age = r1 + DS[0x12DE + keeper] - r2
    ra, rb = g.r(3), g.r(3)                                # 535B
    r = DS[0x12CE + keeper] + rb - ra
    while r + 6 < age:
        r += 1
    out['age'], out['r2'] = age, r
    out['v'] = rating_after_age(age, r, base)              # 5284 then 587C: 15-byte +9
    out['d6'] = g.r(32)                                    # 5882: 15-byte +6
    if g.r(n) == 1:                                        # 0D1C: random(n) == 1
        out['d'], term = 2, 0
    else:
        out['d'], term = 0, contract_term(g, age, r)
    out['c0'] = (term - g.r(0x39)) & 0xFF                  # 58E5, 5901: 15-byte +0xC
    out['term'] = term
    out['fit'] = g.r(25) if age > r + 4 else g.r(32)       # 54A6 (F172 item 1)
    return out


def words_5516(pid, age, pos):
    """1B55:5516: the generator is seeded again; 15-byte words +0 and +2."""
    g = Lcg(pid)
    w = 0
    for _ in range(0x14, age + 1):
        if g.r(2) == 1:
            w += g.r(32)
    v = 0
    if w > 0:
        if pos == 0:
            a = g.r(w >> 1)
            b = g.r(w)
            v = w + b - a
        else:
            q = w // DS[0x12CF + pos]
            a = g.r(q // 2)
            b = g.r(q)
            q = b + q - a
            if q > 0:
                v = q
    return w, v


def club_row(p8s, c):
    """The formation row of club c from its first eleven slots (unique among DS:9404's rows), or None."""
    pos = [p8s(20 * (c - 1) + k)[7] for k in range(1, 12)]
    rows = [r for r in range(0, 40) if all(position(r, k) == pos[k - 1] for k in range(1, 12))]
    return rows[0] if len(rows) == 1 else None


def games():
    out = []
    for p in sorted(SAVES.glob('*/SAVE1.1-0')):
        img = p.read_bytes()
        if img[GAME + 1] == 1 and 1 <= img[GAME] <= 47:
            out.append((p.parent.name, img))
    return out


def emptied(gs):
    """Ids whose 8-byte record is all zero in some game of the set: a slot emptied and refilled later holds a player
    that another routine generated (1B55:6170, F171), whose draws after the first differ."""
    out = set()
    for _, img in gs:
        for pid in range(1, 3921):
            if not any(img[P8 + 8 * pid:P8 + 8 * pid + 8]):
                out.add(pid)
    return out


def check_game(name, img, week4, refilled=frozenset()):
    p8s = lambda i: img[P8 + 8 * i:P8 + 8 * i + 8]  # noqa: E731
    p15s = lambda i: img[P15 + 15 * i:P15 + 15 * i + 15]  # noqa: E731
    week = img[GAME]
    cnt = {k: 0 for k in ('players', 'refilled', 'G1', 'G2', 'G3', 'G4 positions', 'G4 words', 'G4 flag0', 'G4 flag0 pred', 'G4 flag2', 'G4 flag2 pred',
                          'G4 term exact', 'G4 term renewed')}
    bad = []
    for c in range(1, 177):
        rc = img[CLUB + 62 * (c - 1):CLUB + 62 * c]
        n = rc[0x32]
        row = club_row(p8s, c) if week4 else None
        for k in range(1, 21):
            pid = 20 * (c - 1) + k
            q, w = p8s(pid), p15s(pid)
            if q[0] != c:
                continue
            cnt['players'] += 1
            gen = generate(pid, int(is_keeper(k)), q[1], q[3], n)
            cnt['G1'] += gen['d5'] == q[5]
            if gen['d5'] != q[5]:
                bad.append(('G1', pid))
            if pid in refilled:
                cnt['refilled'] += 1
                for key in ('G2', 'G3'):
                    cnt[key] += 1
                continue
            for key, ok in (('G2', gen['r2'] == q[2]), ('G3', c == HUMAN or gen['v'] == w[9])):
                cnt[key] += ok
                if not ok:
                    bad.append((key, pid))
            if not week4:
                continue
            ok = row is not None and position(row, k) == q[7]
            cnt['G4 positions'] += ok
            if not ok:
                bad.append(('G4 positions', pid))
            ww, vv = words_5516(pid, q[1], q[7])
            ok = (w[0] | w[1] << 8, w[2] | w[3] << 8) == (ww, vv)
            cnt['G4 words'] += ok
            if not ok:
                bad.append(('G4 words', pid))
            if gen['d'] == 2:
                cnt['G4 flag2 pred'] += 1
                cnt['G4 flag2'] += w[0xD] == 2
            else:
                cnt['G4 flag0 pred'] += 1
                cnt['G4 flag0'] += w[0xD] in (0, 2)
            if gen['d'] == 0:
                diff = (w[0xC] - (gen['c0'] - week)) & 0xFF
                cnt['G4 term exact'] += diff == 0
                cnt['G4 term renewed'] += diff in (58, 116, 174, 232)
    return cnt, bad


def mutate(img, kind, week4=True):
    """Changed copies the checks must refuse."""
    m = bytearray(img)
    pid = 20 * 4 + 3
    if kind == 'byte5':
        m[P8 + 8 * pid + 5] ^= 1
    elif kind == 'byte2':
        m[P8 + 8 * pid + 2] += 1
    elif kind == 'p15_9':
        m[P15 + 15 * pid + 9] ^= 1
    elif kind == 'word':
        m[P15 + 15 * pid + 2] ^= 1
    elif kind == 'position':
        m[P8 + 8 * pid + 7] ^= 1
    return bytes(m)


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T189 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T189 listing ok: {len(CITED)} cited instructions, the tables')
    gs = games() if SAVES.exists() else []
    if not gs:
        print('T189 states skipped: no saves under .cache (rule 14)')
        return
    row = {'states': {}}
    refilled = emptied(gs)
    for name, img in gs:
        week4 = img[GAME] == 4
        cnt, bad = check_game(name, img, week4, refilled)
        strict = ['G1', 'G2', 'G3'] + (['G4 positions', 'G4 words'] if week4 else [])
        fails = {k: cnt['players'] - cnt[k] for k in strict if cnt[k] != cnt['players']}
        if week4:
            if cnt['G4 flag0'] != cnt['G4 flag0 pred']:
                fails['G4 flag0'] = cnt['G4 flag0 pred'] - cnt['G4 flag0']
            if cnt['G4 flag2'] * 100 < 99 * cnt['G4 flag2 pred']:
                fails['G4 flag2'] = 'below 99 %'
            if (cnt['G4 term exact'] + cnt['G4 term renewed']) * 100 < 99 * cnt['G4 flag0 pred']:
                fails['G4 term'] = 'below 99 %'
        if fails:
            raise SystemExit(f'T189 FAILED: {name}: {fails} {bad[:3]}')
        row['states'][name] = {'sha256': sha(img), 'week': img[GAME], 'counts': cnt}
        print(f'T189 {name}: week {img[GAME]}, {cnt["players"]} players ok ({"G1-G4" if week4 else "G1-G3"})')
    wk4 = next(i for n, i in gs if i[GAME] == 4)
    for kind in ('byte5', 'byte2', 'p15_9', 'word', 'position'):
        cnt, bad = check_game('mut', mutate(wk4, kind), True, refilled)
        if not bad:
            raise SystemExit(f'mutation NOT refused: {kind}')
    print('T189 ok: 5 changed copies refused')
    if RECORD.exists():
        rec = json.loads(RECORD.read_text())
        if rec['states'] != row['states']:
            raise SystemExit('T189 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T189', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
