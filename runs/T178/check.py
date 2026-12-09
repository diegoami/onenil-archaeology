#!/usr/bin/env python3
"""T178: F170-F174's season-end rules against the original's own week-56 and week-0 saves (F177).

    python3 runs/T178/check.py --check       the rules on the pair, with .cache (skips without it)
    python3 runs/T178/check.py --record      write season-end-r0002.json (append-only: refuses to overwrite)

The pair is the T61 session's `post-league30` (week 56, before the season end) and `new-season` (week 0,
after it). Each rule is a prediction of F171-F174 from the week-56 image (plus the week-0 values of the
inputs that the season end itself changes: club bytes +0x33 and +0x37); the week-0 image must agree for
every player and club the rule covers. No draw is replayed: the draws are checked for their range only.
Mutations: one cell of a copy of the week-0 image is changed, and the rule that covers it must fail.
Records hold digests and counts (rule 14).
"""
import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'data'))
import save  # noqa: E402

RECORD = HERE / 'season-end-r0002.json'
SAVES = ROOT / '.cache/saves'
LEAGUE = ROOT / '.cache/One-Nil96/ENGL-95.DAT'
SOURCE, TARGET = 'post-league30', 'new-season'
COUNTRY = 2934                                    # league file R07: [DS:D7B6], one byte per club

OFF, _o = {}, 0
for _d, _s in save.BLOCKS:
    OFF[_d] = _o
    _o += _s
P8, P15, CLUB, STAFF = OFF['[DS:D7BA]'], OFF['[DS:D7BE]'], OFF['[DS:D7C2]'], OFF['[DS:DCC8]']
D935, D9E5 = OFF['DS:D936'] - 1, OFF['DS:D9E6'] - 1      # byte tables indexed by club 1..176
HUMANS = 144577                                           # game state: the two human clubs (T162)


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
T1 = lambda i: DS[0x21A + (i if i < 128 else i - 256)]         # F173 item 1 (signed index)
T2 = [DS[0x1088 + i] for i in range(3)]                         # F173 item 2


def p8(img, i):
    return img[P8 + 8 * i:P8 + 8 * i + 8]


def p15(img, i):
    return img[P15 + 15 * i:P15 + 15 * i + 15]


def club(img, c):
    return img[CLUB + (c - 1) * 62:CLUB + c * 62]


def squads(img):
    return {c: [int.from_bytes(club(img, c)[2 * k:2 * k + 2], 'little') for k in range(20)] for c in range(1, 177)}


def word(rec, o):
    return int.from_bytes(rec[o:o + 2], 'little')


def aged_rating(age, r, b):
    """F172 item 2: 1B55:5284."""
    if r <= age <= r + 3:
        return b
    t = min(age - (r + 3), 15) if age > r + 3 else min((r - age) >> 1, 15)
    return (b * (16 - t) >> 4) & 0xFF


def rules(a, b, lf):
    """{rule: (checked, failures[list of cells])} for the pair (a = before the season end, b = after)."""
    humans = {c for c in a[HUMANS:HUMANS + 2] if c}
    sa, sb = squads(a), squads(b)
    out = collections.defaultdict(lambda: [0, []])

    def tick(rule, ok, cell):
        out[rule][0] += 1
        if not ok:
            out[rule][1].append(cell)

    for c in range(1, 177):
        for pid in sa[c]:
            if not pid:
                continue
            pa, pb, qb = p8(a, pid), p8(b, pid), p15(b, pid)
            na, r = pa[1] + 1, pa[2]
            if na < r + 6:                                              # F171 item 3: stays
                tick('F171 stayer: age + 1', pb[1] == na and any(pb), (c, pid))
                tick('F171 stayer: p15[4], p15[5] = 0', qb[4] == 0 and qb[5] == 0, (c, pid))
                tick('F171 stayer: p15[6] in 1..32', 1 <= qb[6] <= 32, (c, pid))
                lim = 25 if na > r + 4 else 32                           # F172 item 1
                tick('F172 fitness: p15[7] = p15[8] in 1..25 / 1..32, p15[0xE] = 0',
                     qb[7] == qb[8] and 1 <= qb[8] <= lim and qb[0xE] == 0, (c, pid))
                if c not in humans:                                      # F172 items 2, 4
                    tick('F172 computer stayer: p8[4] aged from p8[3], p15[9] = p8[4]',
                         pb[4] == aged_rating(na, r, pa[3]) and qb[9] == pb[4], (c, pid))
            else:                                                       # retires
                gone = not (pb[1] == na and pb[2] == r and pb[3] == pa[3])
                tick('F171 retiree: the aged player is gone from his id', gone, (c, pid))
                if c in humans:
                    tick('F171 human retiree: both records zero', not any(pb) and not any(p15(b, pid)), (c, pid))
                    tick('F171 human retiree: gone from his club\'s squad', pid not in sb[c], (c, pid))
    for c in humans:                                                    # F169: the saved squad is the visited one
        words = sb[c]
        retirees = sum(1 for pid in sa[c] if pid and p8(a, pid)[1] + 1 >= p8(a, pid)[2] + 6)
        tick('F169 human squad: one word fewer per retiree, +0x32 = the occupied count (the Players visit)',
             sum(1 for w in words if w) == sum(1 for w in sa[c] if w) - retirees and
             club(b, c)[0x32] == sum(1 for w in words if w), (c,))
    g = [lf[COUNTRY + c - 1] for c in range(1, 177)]
    for c in range(1, 177):
        rec = club(b, c)
        for j in (0x3B, 0x3C, 0x3D):                                     # F174
            tick('F174 club bytes +0x3B..+0x3D: a club of the same country', 1 <= rec[j] <= 176 and
                 g[rec[j] - 1] == g[c - 1], (c, j))
        ra, rb = club(a, c), club(b, c)
        b33, b37 = rb[0x33], rb[0x37]
        tick('F173 +0x38 = 10', rb[0x38] == 10, (c,))
        pred = ((3 * a[D935 + c] + 3 + (T1(b37) - b33)) & 0xFFFF) >> 2 & 0xFF
        tick('F173 232F: the blend', pred == b[D935 + c], (c,))
        s37 = b37 - 256 if b37 > 127 else b37
        step = (a[D9E5 + c] + 5) & 0xFF if (c not in humans and 0 <= s37 < 3 and T2[s37] > a[D9E5 + c]) \
            else a[D9E5 + c]
        tick('F173 2A7C: the step of 5', step == b[D9E5 + c], (c,))
        A_, B_, W = word(rb, 0x28), word(rb, 0x2A), word(rb, 0x30)
        if c not in humans and A_ and B_:
            tick('F173 24E4 pass 1: the stronger staff entry first', b[STAFF + 4 * A_ + 2] >= b[STAFF + 4 * B_ + 2], (c,))
        if W:
            before, after = a[STAFF + 4 * W + 2], b[STAFF + 4 * W + 2]
            base = 3 * before + 3 + (177 - b33)
            base = base // 4                                              # base > 0: truncation = floor
            d = ((after - base + 128) % 256) - 128
            tick('F173 24E4 pass 2: rating = base + d2 - d1 within 31', -31 <= d <= 31, (c, W))
    return {k: (v[0], v[1]) for k, v in out.items()}


def sha(x):
    return hashlib.sha256(x).hexdigest()


def mutations(a, b, lf):
    """Each change to a copy of b must make its rule fail: returns the rules it was tried on and those NOT refused."""
    sa = squads(a)
    humans = {c for c in a[HUMANS:HUMANS + 2] if c}
    c0 = next(c for c in range(1, 177) if c not in humans)
    pid = next(p for p in sa[c0] if p and p8(a, p)[1] + 1 < p8(a, p)[2] + 6)
    cases = [('F171 stayer: age + 1', P8 + 8 * pid + 1), ('F171 stayer: p15[4], p15[5] = 0', P15 + 15 * pid + 4),
             ('F172 fitness: p15[7] = p15[8] in 1..25 / 1..32, p15[0xE] = 0', P15 + 15 * pid + 0xE),
             ('F172 computer stayer: p8[4] aged from p8[3], p15[9] = p8[4]', P15 + 15 * pid + 9),
             ('F173 +0x38 = 10', CLUB + (c0 - 1) * 62 + 0x38), ('F173 232F: the blend', D935 + c0),
             ('F173 2A7C: the step of 5', D9E5 + c0)]
    h = sorted(humans)[0]
    retiree = next(p for p in sa[h] if p and p8(a, p)[1] + 1 >= p8(a, p)[2] + 6)
    visited = 'F169 human squad: one word fewer per retiree, +0x32 = the occupied count (the Players visit)'
    cases += [(visited, CLUB + (h - 1) * 62 + 0x32),                                   # the count
              ('F171 human retiree: both records zero', P8 + 8 * retiree + 1)]         # his record
    bad, tried = [], [r for r, _ in cases]
    for rule, pos in cases:
        m = bytearray(b)
        m[pos] ^= 0x40
        if not rules(a, bytes(m), lf)[rule][1]:
            bad.append(rule)
    m = bytearray(b)                                                                    # the retiree put back
    m[CLUB + (h - 1) * 62:CLUB + (h - 1) * 62 + 2] = retiree.to_bytes(2, 'little')
    rule = 'F171 human retiree: gone from his club\'s squad'
    tried.append(rule + ' (retiree back in slot 1)')
    if not rules(a, bytes(m), lf)[rule][1]:
        bad.append(rule + ' (retiree back in slot 1)')
    m = bytearray(b)                                                                    # a word fewer than predicted
    m[CLUB + (h - 1) * 62:CLUB + (h - 1) * 62 + 2] = bytes(2)
    tried.append(visited + ' (slot 1 emptied)')
    if not rules(a, bytes(m), lf)[visited][1]:
        bad.append(visited + ' (slot 1 emptied)')
    return tried, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    src, dst = SAVES / SOURCE / 'SAVE1.1-0', SAVES / TARGET / 'SAVE1.1-0'
    if not (src.exists() and dst.exists() and LEAGUE.exists()):
        print('T178 skipped: no season-end saves or league file under .cache (rule 14)')
        return
    sb, tb, lf = src.read_bytes(), dst.read_bytes(), LEAGUE.read_bytes()
    res = rules(sb, tb, lf)
    errs = [f'{k}: {len(v[1])} of {v[0]} fail, e.g. {v[1][:3]}' for k, v in sorted(res.items()) if v[1]]
    if errs or not res:
        raise SystemExit('T178 FAILED:\n  ' + '\n  '.join(errs))
    tried, bad = mutations(sb, tb, lf)
    if bad:
        raise SystemExit('mutation NOT refused: ' + '; '.join(bad))
    for k, v in sorted(res.items()):
        print(f'  {k}: {v[0]} checked, all hold')
    row = {'source': SOURCE, 'source_sha256': sha(sb), 'target': TARGET, 'target_sha256': sha(tb),
           'league_sha256': sha(lf), 'rules': {k: v[0] for k, v in sorted(res.items())}}
    print(f'T178 ok: {len(res)} rules hold on {SOURCE} -> {TARGET}; {len(tried)} mutations refused:')
    for t in tried:
        print(f'    {t}')
    if RECORD.exists():
        if json.loads(RECORD.read_text()) != {'task': 'T178', **row}:
            raise SystemExit('T178 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T178', **row}, indent=1) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
