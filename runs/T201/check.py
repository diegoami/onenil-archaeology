#!/usr/bin/env python3
"""T201: the European cups' later rounds and the group table's order: 06E8:1384 with 1081, 102E and 117C; 01EF:41EC with 3FC3 and 40A1; 1B55:4B1C (F198).

    python3 runs/T201/check.py --check       the listing, then (with .cache) the saved season
    python3 runs/T201/check.py --record      write european-rounds-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F198 cites are present.
2. The season (private, .cache/saves; rule 14): the `post-league30` game (week 56) and the nine earlier saves of the same season. In them:
   G1 the order `DS:DCAE` of the group table equals the order `01EF:41EC` makes: after each group week (27, 33, 39, 43, 48, 53) a quicksort on the points
      (descending, `3FC3`), then an insertion pass (`40A1`) on the goal difference (a signed byte), then the goals for, in each group of four; the saves
      that hold the draw and some results (weeks 25, 32, 37, 47, 56) equal the replay, the saves before the draw (weeks <= 19) hold zeros;
   G2 the final (week 57) is played by the first of each group, `DCA6[DCAE[0]]` and `DCA6[DCAE[4]]`: kind 6, each the other's opponent, venue 2 and
      status 1 (0x12), and the game record's bytes +9, +10 hold the two clubs; its bytes +0xB, +0xC hold the two clubs of the kind 7 (week 48), +0xD, +0xE
      the two of the kind 8 (`1081` with two survivors);
   G3 each knockout tie of the kinds 7 and 8 (and of the kind 6's second round) has its second leg in the week `102E` gives (22, 33, 43, 53) with the
      same opponent and the venue swapped; the Cup Winners' Cup final (kind 7, week 48) is one match: venue 2 on both, no kind-7 entry in week 53;
      while unplayed, first legs carry the status nibble 0, second legs 1, the single final 1;
   G4 `4B1C` pays 4 to each survivor of a round (the club's byte +0x34 rises by 4 between the saves around the draw), and `117C` pays twice the
      group points to each of the eight clubs (the +0x34 delta over weeks 47-56 equals 2 x points).
Records hold digests and counts (rule 13, 14).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(task):
    spec = importlib.util.spec_from_file_location(f't{task}_check', ROOT / f'runs/T{task}/check.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T200 = _load(200)
T193 = _load(193)
T189 = T200.T189
DS, GAME = T189.DS, T189.GAME
GROUP, GROUP_WEEKS, cal, sc = T200.GROUP, T200.GROUP_WEEKS, T200.cal, T200.sc
DCAE, REC = T189.OFF['DS:DCAE'], T189.OFF['[DS:D7D2]']
RECORD = HERE / 'european-rounds-r0001.json'
SECOND = {20: 22, 27: 33, 39: 43, 48: 53}        # 06E8:102E
DRAWS = {6: [20], 7: [20, 27, 39, 48], 8: [20, 27, 39, 48]}
WINDOWS = ((9, 16, 20, (6, 7, 8)), (19, 25, 27, (6, 7, 8)), (32, 37, 39, (7, 8)), (37, 47, 48, (7, 8)))   # (save before, save after, week drawn, kinds)

CITED = [   # (file, address, the listing's text)
    ('seg_06E8_02.asm', '1035', 'cmp ax, 0x14'),
    ('seg_06E8_02.asm', '103A', 'mov word ptr [bp - 2], 0x16'),
    ('seg_06E8_02.asm', '1046', 'mov word ptr [bp - 2], 0x21'),
    ('seg_06E8_02.asm', '1052', 'mov word ptr [bp - 2], 0x2b'),
    ('seg_06E8_02.asm', '105E', 'mov word ptr [bp - 2], 0x35'),
    ('seg_06E8_02.asm', '10C2', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_02.asm', '10CF', 'cmp al, byte ptr ss:[di + 6]'),
    ('seg_06E8_02.asm', '10E5', 'call far 1B55:1ADA'),
    ('seg_06E8_02.asm', '10EE', 'inc word ptr [bp - 4]'),
    ('seg_06E8_02.asm', '10FB', 'mov byte ptr [di - 0x2b05], al'),
    ('seg_06E8_02.asm', '112A', 'push 4'),
    ('seg_06E8_02.asm', '112C', 'call far 1B55:4B1C'),
    ('seg_06E8_02.asm', '113C', 'cmp word ptr ss:[di - 2], 2'),
    ('seg_06E8_02.asm', '1143', 'cmp byte ptr ss:[di + 6], 7'),
    ('seg_06E8_02.asm', '1159', 'push 2'),
    ('seg_06E8_02.asm', '115B', 'call far 24BC:01C2'),
    ('seg_06E8_02.asm', '116B', 'add di, 0xd'),
    ('seg_06E8_02.asm', '1180', 'mov al, byte ptr [0xdcae]'),
    ('seg_06E8_02.asm', '118E', 'mov al, byte ptr [0xdcb2]'),
    ('seg_06E8_02.asm', '11A4', 'push 0x39'),
    ('seg_06E8_02.asm', '11A6', 'push 6'),
    ('seg_06E8_02.asm', '11A8', 'push 1'),
    ('seg_06E8_02.asm', '11AA', 'call far 1B55:3B99'),
    ('seg_06E8_02.asm', '11B8', 'add di, 9'),
    ('seg_06E8_02.asm', '11C0', 'call far 24BC:01C2'),
    ('seg_06E8_02.asm', '11EA', 'imul ax, ax, 0xc'),
    ('seg_06E8_02.asm', '11F9', 'shl ax, 1'),
    ('seg_06E8_02.asm', '11FC', 'call far 1B55:4B1C'),
    ('seg_06E8_02.asm', '1388', 'cmp byte ptr [bp + 6], 6'),
    ('seg_06E8_02.asm', '138E', 'cmp word ptr [bp + 8], 0x14'),
    ('seg_06E8_02.asm', '139F', 'push 0x10'),
    ('seg_06E8_02.asm', '13A1', 'push 0xa'),
    ('seg_06E8_02.asm', '13A3', 'push 0xc'),
    ('seg_06E8_02.asm', '13A6', 'call 0x1081'),
    ('seg_06E8_02.asm', '13B0', 'push 8'),
    ('seg_06E8_02.asm', '13B2', 'push 0x14'),
    ('seg_06E8_02.asm', '13B4', 'push 0x16'),
    ('seg_06E8_02.asm', '13C1', 'push 4'),
    ('seg_06E8_02.asm', '13C3', 'push 0x1b'),
    ('seg_06E8_02.asm', '13C5', 'push 0x21'),
    ('seg_06E8_02.asm', '13D2', 'push 2'),
    ('seg_06E8_02.asm', '13D4', 'push 0x27'),
    ('seg_06E8_02.asm', '13D6', 'push 0x2b'),
    ('seg_06E8_02.asm', '13DC', 'cmp word ptr [bp + 8], 0x30'),
    ('seg_06E8_02.asm', '13E2', 'cmp byte ptr [bp + 6], 7'),
    ('seg_06E8_02.asm', '13F2', 'push 1'),
    ('seg_06E8_02.asm', '13F4', 'call 0x8a3'),
    ('seg_06E8_02.asm', '1403', 'push 0'),
    ('seg_06E8_02.asm', '1405', 'call 0x8a3'),
    ('seg_06E8_02.asm', '140E', 'cmp byte ptr [bp + 6], 8'),
    ('seg_06E8_02.asm', '1458', 'and al, 0xf'),
    ('seg_06E8_02.asm', '145C', 'jne 0x1480'),
    ('seg_06E8_02.asm', '1471', 'call 0x102e'),
    ('seg_06E8_02.asm', '1479', 'push 1'),
    ('seg_06E8_02.asm', '147B', 'call far 1B55:3B99'),
    ('seg_06E8_02.asm', '148A', 'cmp word ptr [bp + 8], 0x1b'),
    ('seg_06E8_02.asm', '1491', 'call 0x120b'),
    ('seg_06E8_02.asm', '1497', 'call 0x117c'),
    ('seg_06E8_02.asm', '149A', 'mov byte ptr [0x2d6], 1'),
    ('seg_06E8_02.asm', '14A6', 'call 0x1b31'),
    ('seg_01EF_06.asm', '3FD9', 'shr ax, 1'),
    ('seg_01EF_06.asm', '3FEC', 'mov al, byte ptr es:[di - 0xb]'),
    ('seg_01EF_06.asm', '400D', 'cmp ax, word ptr [bp - 8]'),
    ('seg_01EF_06.asm', '4010', 'jbe 0x4017'),
    ('seg_01EF_06.asm', '402F', 'cmp ax, word ptr [bp - 8]'),
    ('seg_01EF_06.asm', '4032', 'jae 0x4039'),
    ('seg_01EF_06.asm', '4054', 'mov di, word ptr [bp - 2]'),
    ('seg_01EF_06.asm', '4061', 'mov byte ptr [di - 0x2353], al'),
    ('seg_01EF_06.asm', '41F0', 'mov word ptr [bp - 4], 1'),
    ('seg_01EF_06.asm', '4205', 'add ax, 3'),
    ('seg_01EF_06.asm', '420A', 'call 0x3fc3'),
    ('seg_01EF_06.asm', '4218', 'call 0x40a1'),
    ('seg_01EF_06.asm', '421B', 'add word ptr [bp - 4], 4'),
    ('seg_01EF_06.asm', '4110', 'cmp al, byte ptr es:[di + 1]'),
    ('seg_01EF_06.asm', '4114', 'je 0x4119'),
    ('seg_01EF_06.asm', '4154', 'cmp al, dl'),
    ('seg_01EF_06.asm', '4156', 'jl 0x41b6'),
    ('seg_01EF_06.asm', '4195', 'jne 0x41d2'),
    ('seg_01EF_06.asm', '41B0', 'cmp ax, word ptr es:[di + 8]'),
    ('seg_01EF_06.asm', '41B4', 'jbe 0x41d2'),
    ('seg_01EF_06.asm', '41CD', 'call far 24BC:0203'),
    ('seg_01EF_07.asm', '4A92', 'cmp byte ptr [bp + 6], 0'),
    ('seg_01EF_07.asm', '4A9B', 'push 6'),
    ('seg_01EF_07.asm', '4A9D', 'call far 06E8:1384'),
    ('seg_01EF_07.asm', '4AA5', 'push 7'),
    ('seg_01EF_07.asm', '4AA7', 'call far 06E8:1384'),
    ('seg_01EF_07.asm', '4AAF', 'push 8'),
    ('seg_01EF_07.asm', '4AB1', 'call far 06E8:1384'),
    ('seg_01EF_07.asm', '4B75', 'call far 1B55:1798'),
    ('seg_01EF_07.asm', '4B7E', 'call 0x41ec'),
    ('seg_01EF_07.asm', '4DB4', 'cmp byte ptr es:[di], 0xc'),
    ('seg_01EF_07.asm', '4DBA', 'push 0x14'),
    ('seg_01EF_07.asm', '4DBC', 'push 1'),
    ('seg_01EF_07.asm', '4DBF', 'call 0x4a8f'),
    ('seg_01EF_07.asm', '4DC7', 'cmp byte ptr es:[di], 0x16'),
    ('seg_01EF_07.asm', '4DCD', 'push 0x1b'),
    ('seg_01EF_07.asm', '4DCF', 'push 1'),
    ('seg_01EF_07.asm', '4DD2', 'call 0x4a8f'),
    ('seg_01EF_07.asm', '4DDA', 'cmp byte ptr es:[di], 0x21'),
    ('seg_01EF_07.asm', '4DE0', 'push 0x27'),
    ('seg_01EF_07.asm', '4DE2', 'push 0'),
    ('seg_01EF_07.asm', '4DE5', 'call 0x4a8f'),
    ('seg_01EF_07.asm', '4DED', 'cmp byte ptr es:[di], 0x2b'),
    ('seg_01EF_07.asm', '4DF3', 'push 0x30'),
    ('seg_01EF_07.asm', '4DF5', 'push 0'),
    ('seg_01EF_07.asm', '4DF8', 'call 0x4a8f'),
    ('seg_01EF_07.asm', '4E00', 'cmp byte ptr es:[di], 0x35'),
    ('seg_01EF_07.asm', '4E06', 'push 0x39'),
    ('seg_01EF_07.asm', '4E08', 'push 6'),
    ('seg_01EF_07.asm', '4E0A', 'call far 06E8:1384'),
    ('seg_1B55_03.asm', '179F', 'cmp byte ptr [di - 0x5d96], 5'),
    ('seg_1B55_03.asm', '17A6', 'cmp word ptr [bp + 6], 0x16'),
    ('seg_1B55_03.asm', '17AC', 'cmp word ptr [bp + 6], 0x39'),
    ('seg_1B55_07.asm', '4B31', 'add byte ptr es:[di + 0x35], al'),
    ('seg_1B55_07.asm', '4B38', 'add byte ptr es:[di + 0x34], al'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def rows_at(img, upto):
    """The group rows the tally `24C3` makes after the group weeks up to `upto`: {1-based position in DCA6: [played, points, ..., goals for, against]}."""
    out = {}
    for i in range(8):
        c = img[GROUP + i]
        r = [0] * 10
        for w in GROUP_WEEKS:
            if w > upto:
                continue
            kind, o, vs = cal(img, c, w)
            if kind != 6 or not o:
                continue
            g, ga = sc(img, c, w)
            r[0] += 1
            r[8] += g
            r[9] += ga
            r[1] += 2 if g > ga else 1 if g == ga else 0
        out[i + 1] = r
    return out


def quicksort(order, pts, a, b, descending=True):
    """01EF:3FC3 on the 1-based positions a ..= b of the order: the middle element's points are the pivot (3FD9), the scan from the left skips what is
    above it (4010 `jbe`), the scan from the right what is below it (4032 `jae`), the two meet by swaps (4054-4061)."""
    i, j = a, b
    pivot = pts[order[((a + b) >> 1) - 1]]
    while True:
        while (pts[order[i - 1]] > pivot) if descending else (pts[order[i - 1]] < pivot):
            i += 1
        while (pts[order[j - 1]] < pivot) if descending else (pts[order[j - 1]] > pivot):
            j -= 1
        if i <= j:
            order[i - 1], order[j - 1] = order[j - 1], order[i - 1]
            i += 1
            j -= 1
        if i > j:
            break
    if a < j:
        quicksort(order, pts, a, j, descending)
    if i < b:
        quicksort(order, pts, i, b, descending)


def signed_byte(x):
    x &= 255
    return x - 256 if x > 127 else x


def insertion(order, rows, a, b, gd=True, gf=True):
    """01EF:40A1: for i in a + 1 ..= b, j from b down to i: the neighbours at j - 1 and j with equal points swap when the goal difference (a signed byte,
    4154 `jl`) of the first is lower, or equal and the goals for of the second are more (41B0 `cmp`, 41B4 `jbe`)."""
    for i in range(a + 1, b + 1):
        j = b
        while True:
            x, y = rows[order[j - 2]], rows[order[j - 1]]
            if x[1] == y[1]:
                dx, dy = signed_byte(x[8] - x[9]), signed_byte(y[8] - y[9])
                if (gd and dx < dy) or ((dx == dy or not gd) and gf and y[8] > x[8]):
                    order[j - 1], order[j - 2] = order[j - 2], order[j - 1]
            if j == i:
                break
            j -= 1


def sort_41ec(order, rows, descending=True, gd=True, gf=True):
    """01EF:41EC: the groups of four, positions 1-4 then 5-8: the quicksort on the points, then the insertion pass."""
    pts = {k: v[1] for k, v in rows.items()}
    for base in (1, 5):
        quicksort(order, pts, base, base + 3, descending)
        insertion(order, rows, base, base + 3, gd, gf)


def replay(img, **kw):
    order = list(range(1, 9))
    for w in GROUP_WEEKS:
        if w <= img[GAME]:
            sort_41ec(order, rows_at(img, w), **kw)
    return order


def final_clubs(img, idx=(0, 4)):
    """06E8:117C: the first club of each group: DS:DCA6[DS:DCAE[0]] and DS:DCA6[DS:DCAE[4]] (1-based positions)."""
    return tuple(img[GROUP + img[DCAE + i] - 1] for i in idx)


def order_survey(games, **kw):
    cnt = {'sorted_ok': 0, 'sorted_bad': 0, 'undrawn_zero': 0, 'undrawn_bad': 0, 'results': []}
    for name, g in games:
        got = list(g[DCAE:DCAE + 8])
        if g[GAME] < 22:
            cnt['undrawn_zero' if not any(got) else 'undrawn_bad'] += 1
            continue
        ok = got == replay(g, **kw)
        cnt['sorted_ok' if ok else 'sorted_bad'] += 1
        cnt['results'].append(sum(c[0] for c in rows_at(g, g[GAME]).values()) // 2)
    cnt['results'].sort()
    return cnt


def final_survey(img, idx=(0, 4)):
    a, b = final_clubs(img, idx)
    ok = cal(img, a, 57) == (6, b, 0x12) and cal(img, b, 57) == (6, a, 0x12)
    only = [c for c in range(1, 177) if cal(img, c, 57)[0] == 6]
    cwc = {c for c in range(1, 177) if cal(img, c, 48)[0] == 7 and cal(img, c, 48)[1]}
    uefa = {c for c in range(1, 177) if cal(img, c, 48)[0] == 8 and cal(img, c, 48)[1]}
    return {'final_ok': int(ok and sorted(only) == sorted((a, b))), 'record_ok': int(tuple(img[REC + 9:REC + 11]) == (a, b)),
            'finalists_ok': int(set(img[REC + 0xB:REC + 0xD]) == cwc and set(img[REC + 0xD:REC + 0xF]) == uefa and len(cwc) == len(uefa) == 2)}


def legs_survey(img):
    """G3 on a game: the second legs of the drawn knockout ties (kind 6 only in the second round, whose draw is week 20)."""
    cnt = Counter()
    for kind, draws in DRAWS.items():
        for w in draws:
            w2 = SECOND[w]
            for c in range(1, 177):
                k, o, vs = cal(img, c, w)
                if k != kind or not o:
                    continue
                if kind == 7 and w == 48:
                    cnt['single_ok' if vs & 15 == 2 and cal(img, o, w)[2] & 15 == 2 and cal(img, c, w2)[0] != 7 else 'single_bad'] += 1
                    continue
                k2, o2, vs2 = cal(img, c, w2)
                cnt['second_ok' if (k2, o2) == (kind, o) and (vs & 15) + (vs2 & 15) == 1 and {vs & 15, vs2 & 15} == {0, 1} else 'second_bad'] += 1
    return {k: v // 2 for k, v in cnt.items()}


def status_survey(games):
    """G3 on the saves: what is still to be played carries the draw's marks: status 0 in a first leg, 1 in a second leg, 1 in the single final."""
    cnt = Counter()
    for name, g in games:
        for kind, draws in DRAWS.items():
            for w in draws:
                for leg, week in (('first', w), ('second', SECOND[w])):
                    if week <= g[GAME]:
                        continue
                    for c in range(1, 177):
                        k, o, vs = cal(g, c, week)
                        if k != kind or not o:
                            continue
                        want = 1 if (kind == 7 and w == 48) or leg == 'second' else 0
                        cnt['status_ok' if vs >> 4 == want else 'status_bad'] += 1
    return dict(cnt)


def pay_survey(games, unit=4):
    """G4 (the rounds): the `+0x34` rise of the survivors between the saves around a draw, the draw of week W being made at the end of the round before."""
    by = {g[GAME]: g for _, g in games}
    cnt = {'sel': 0, 'exact': 0, 'below': 0, 'others_exact': 0, 'others': 0}
    for a, b, w, kinds in WINDOWS:
        sel = {c for c in range(1, 177) if cal(by[b], c, w)[0] in kinds and cal(by[b], c, w)[1]}
        for c in range(1, 177):
            d = (T193.rec(by[b], c)[0x34] - T193.rec(by[a], c)[0x34]) % 256
            if c in sel:
                cnt['sel'] += 1
                cnt['exact'] += int(d == unit)
                cnt['below'] += int(d < unit)
            else:
                cnt['others'] += 1
                cnt['others_exact'] += int(d == unit)
    return cnt


def group_pay_survey(before, after, factor=2):
    """G4 (the group): `117C` pays `4B1C(club, 2 x points)`: the `+0x34` rise of the eight clubs between weeks 47 and 56."""
    rows = rows_at(after, 53)
    return {'group_exact': sum(int((T193.rec(after, after[GROUP + i])[0x34] - T193.rec(before, after[GROUP + i])[0x34]) % 256 == factor * rows[i + 1][1])
                               for i in range(8))}


def refused(cnt):
    bad = []
    if cnt['sorted_bad'] or cnt['sorted_ok'] < 4 or cnt['undrawn_bad'] or cnt['undrawn_zero'] < 4:
        bad.append('G1')
    if cnt['final_ok'] != 1 or cnt['record_ok'] != 1 or cnt['finalists_ok'] != 1:
        bad.append('G2')
    if cnt.get('second_bad') or cnt.get('single_bad') or cnt.get('second_ok') != 8 + (8 + 4 + 2) + (8 + 4 + 2 + 1) or cnt.get('single_ok') != 1:
        bad.append('G3')
    if cnt.get('status_bad') or cnt.get('status_ok', 0) < 100:
        bad.append('G3status')
    if cnt['below'] or cnt['exact'] * 10 < cnt['sel'] * 9 or cnt['others_exact'] * 10 > cnt['others']:
        bad.append('G4')
    if cnt['group_exact'] != 8:
        bad.append('G4group')
    return bad


def survey(games, final, before, **kw):
    cnt = order_survey(games, **{k: v for k, v in kw.items() if k in ('descending', 'gd', 'gf')})
    cnt.update(final_survey(final, kw.get('idx', (0, 4))))
    cnt.update(legs_survey(final))
    cnt.update(status_survey(games))
    cnt.update(pay_survey(games, kw.get('unit', 4)))
    cnt.update(group_pay_survey(before, final, kw.get('factor', 2)))
    return cnt


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T201 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T201 listing ok: {len(CITED)} cited instructions')
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T201 states skipped: no saves under .cache (rule 14)')
        return
    final = path.read_bytes()
    games = T189.games() + [('post-league30', final)]
    before = {g[GAME]: g for _, g in games}[47]
    cnt = survey(games, final, before)
    bad = refused(cnt)
    if bad:
        raise SystemExit(f'T201 FAILED: {bad} {cnt}')
    print(f'T201 ok: the group order equals the replay of the sort in {cnt["sorted_ok"]} saves (results {cnt["results"]}), zero in the {cnt["undrawn_zero"]} before the draw; '
          f'the final is the two group winners; {cnt["second_ok"]} knockout ties have their second leg ({cnt["single_ok"]} single final); '
          f'{cnt["status_ok"]} unplayed legs carry the draw marks; survivors paid {cnt["exact"]} of {cnt["sel"]}, the group {cnt["group_exact"]} of 8')
    for label, kw in (('no goal-difference tie-break', {'gd': False}), ('no goals-for tie-break', {'gf': False}), ('points ascending', {'descending': False}),
                      ('finalists from the first two places', {'idx': (0, 1)}), ('three for a survivor', {'unit': 3}), ('points once for the group', {'factor': 1})):
        if not refused(survey(games, final, before, **kw)):
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T201 ok: six changed readings are refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T201 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T201', 'counts': cnt, 'game': sha(final)}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
