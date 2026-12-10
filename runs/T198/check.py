#!/usr/bin/env python3
"""T198: the post-match squad pass 1998:1897 with 186C, 12BE, 0DAE and 154E (F195).

    python3 runs/T198/check.py --check       the listing and tables, then (with .cache) the saved games
    python3 runs/T198/check.py --record      write squad-pass-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F195 cites are present.
2. The tables (committed, static/1-0-exe/data): the form increments DS:0D1A and the scoring weights DS:0D74.
3. The states (private, .cache/saves; rule 14), the nine season-1 games, every player of every club:
   K1 a computer club's reserve (squad slot 12 and after) has his position byte `p8[6]` equal to his group `p8[7]` (1897 at 1A44-1A6B);
      the twelfth slot is the boundary (the eleventh slot's players often differ);
   K2 the card byte `p15[0xB]` holds only the bits n = 1, 4 and 8 (bit numbers n-1: 0x01, 0x08, 0x80): 12BE clears n = 2, 5, 6 and the
      substitute mark n = 3 is cleared, so no other bit is ever seen in a save;
   K3 a suspended player (n = 8) is not suspended at the next game of the same club (12BE clears n = 8 first; a weak check: a new suspension
      is rare, 0.3 % of the stayers); the yellows lost (n = 4) are counted, not tested;
   K4 the form byte `p15[6]` lies in 1 ..= 32 (0DAE) and both bounds are visited;
   K5 over two games, a computer club's players keep byte `p8[4]` (the rating) and byte `p8[3]` exactly; the human club's players' ratings drift
      (154E and the experience byte are for the human managers' players: `0E7A` is true);
   K6 the goals words: no counter of byte `+5` and word `+2` ever falls; word `+2` and byte `+5` rise by the same amount; the outfield goals
      and the goalkeepers' goals conceded of every pair of games agree within 5 % (every goal is both).
Records hold digests and counts (rule 13, 14).
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t193_check', ROOT / 'runs/T193/check.py')
T193 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T193)
T189 = T193.T189
DS, P15, GAME, HUMAN = T189.DS, T189.P15, T189.GAME, T189.HUMAN
RECORD = HERE / 'squad-pass-r0001.json'
FORM_STEP = [6, 5, 4, 3, 3, 2, 2, 2, 2, 1, 1, 1, 1, 1, 32, 1]
WEIGHT = [516, 800, 500, 600, 600, 450, 550, 550, 550, 250, 320, 320, 50, 50, 3, 774]

CITED = [   # (file, address, the listing's text)
    ('seg_1998_02.asm', '0DB2', 'cmp byte ptr [bp + 6], 1'),
    ('seg_1998_02.asm', '0DB8', 'mov byte ptr [bp + 6], 1'),
    ('seg_1998_02.asm', '0DC4', 'mov byte ptr [bp + 6], 0x20'),
    ('seg_1998_02.asm', '12D2', 'push 2'),
    ('seg_1998_02.asm', '12DA', 'call far 232A:00F8'),
    ('seg_1998_02.asm', '12EF', 'push 6'),
    ('seg_1998_02.asm', '12FB', 'call far 24BC:0259'),
    ('seg_1998_02.asm', '1302', 'je 0x1314'),
    ('seg_1998_02.asm', '1304', 'push 8'),
    ('seg_1998_02.asm', '130F', 'call far 232A:00D5'),
    ('seg_1998_02.asm', '1314', 'push 6'),
    ('seg_1998_02.asm', '131F', 'call far 232A:00F8'),
    ('seg_1998_02.asm', '1330', 'call far 24BC:0259'),
    ('seg_1998_02.asm', '1335', 'or al, al'),
    ('seg_1998_02.asm', '1339', 'push 4'),
    ('seg_1998_02.asm', '134A', 'or al, al'),
    ('seg_1998_02.asm', '134E', 'push 4'),
    ('seg_1998_02.asm', '1359', 'call far 232A:00D5'),
    ('seg_1998_02.asm', '1360', 'push 8'),
    ('seg_1998_02.asm', '136B', 'call far 232A:00D5'),
    ('seg_1998_02.asm', '137A', 'push di'),
    ('seg_1998_02.asm', '1380', 'push 5'),
    ('seg_1998_02.asm', '138B', 'call far 232A:00F8'),
    ('seg_1998_03.asm', '1880', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_1998_03.asm', '1889', 'les di, ptr [bp - 4]'),
    ('seg_1998_03.asm', '188C', 'inc byte ptr es:[di + 4]'),
    ('seg_1998_03.asm', '1890', 'inc word ptr es:[di]'),
    ('seg_1998_03.asm', '18AF', 'push word ptr [bp + 0xa]'),
    ('seg_1998_03.asm', '18B2', 'call far 1B55:0E7A'),
    ('seg_1998_03.asm', '18F3', 'cmp word ptr [bp - 2], 0xc'),
    ('seg_1998_03.asm', '18F7', 'jb 0x190e'),
    ('seg_1998_03.asm', '18F9', 'push 3'),
    ('seg_1998_03.asm', '1902', 'call far 24BC:0259'),
    ('seg_1998_03.asm', '1909', 'jne 0x190e'),
    ('seg_1998_03.asm', '190E', 'cmp word ptr [bp + 8], 0xff'),
    ('seg_1998_03.asm', '1923', 'push cs'),
    ('seg_1998_03.asm', '1927', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_03.asm', '1937', 'call 0x14a5'),
    ('seg_1998_03.asm', '193A', 'cmp byte ptr [bp - 5], 0'),
    ('seg_1998_03.asm', '195E', 'cmp byte ptr es:[di + 3], 0xff'),
    ('seg_1998_03.asm', '1965', 'inc byte ptr es:[di + 3]'),
    ('seg_1998_03.asm', '1979', 'call 0x154e'),
    ('seg_1998_03.asm', '197C', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1998_03.asm', '1980', 'jbe 0x19bc'),
    ('seg_1998_03.asm', '198D', 'call far 232A:00F8'),
    ('seg_1998_03.asm', '19BE', 'push 4'),
    ('seg_1998_03.asm', '19C0', 'call far 232A:076D'),
    ('seg_1998_03.asm', '19F8', 'call 0x14a5'),
    ('seg_1998_03.asm', '19FB', 'cmp byte ptr [bp - 5], 0'),
    ('seg_1998_03.asm', '1A18', 'cmp byte ptr es:[di + 1], 0x13'),
    ('seg_1998_03.asm', '1A2F', 'call 0x154e'),
    ('seg_1998_03.asm', '1A41', 'call 0x12be'),
    ('seg_1998_03.asm', '1A44', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_1998_03.asm', '1A4A', 'cmp byte ptr [bp - 5], 0'),
    ('seg_1998_03.asm', '1A67', 'mov al, byte ptr es:[di + 7]'),
    ('seg_1998_03.asm', '1A78', 'cmp byte ptr [0xd6dd], 0'),
    ('seg_1998_03.asm', '1A82', 'cmp word ptr [bp + 8], 0xff'),
    ('seg_1998_03.asm', '1AB7', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1998_03.asm', '1AC4', 'add word ptr es:[di + 2], ax'),
    ('seg_1998_03.asm', '1ACB', 'add byte ptr es:[di + 5], al'),
    ('seg_1998_03.asm', '1AF8', 'push 0xa'),
    ('seg_1998_03.asm', '1B00', 'shl ax, 1'),
    ('seg_1998_03.asm', '1B20', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_1998_03.asm', '1B31', 'push word ptr [di + 0xd74]'),
    ('seg_1998_03.asm', '1B3A', 'push ax'),
    ('seg_1998_03.asm', '1B45', 'call far 232A:076D'),
    ('seg_1998_03.asm', '1B4D', 'jle 0x1b92'),
    ('seg_1998_03.asm', '1B5F', 'inc byte ptr es:[di + 5]'),
    ('seg_1998_03.asm', '1B63', 'inc word ptr es:[di + 2]'),
    ('seg_1998_03.asm', '1B72', 'mov al, byte ptr [di + 0xd1a]'),
    ('seg_1998_03.asm', '1B85', 'call 0xdae'),
    ('seg_1998_03.asm', '1B8F', 'dec word ptr [bp + 8]'),
    ('seg_1998_03.asm', '157A', 'push 2'),
    ('seg_1998_03.asm', '1583', 'call far 24BC:0259'),
    ('seg_1998_03.asm', '158A', 'je 0x15d0'),
    ('seg_1998_03.asm', '159B', 'call far 1B55:5284'),
    ('seg_1998_03.asm', '15AC', 'jbe 0x15b3'),
    ('seg_1998_03.asm', '15AE', 'inc word ptr [bp - 2]'),
    ('seg_1998_03.asm', '15C1', 'dec word ptr [bp - 2]'),
    ('seg_1998_03.asm', '15D3', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_1998_03.asm', '15DD', 'cmp byte ptr es:[di + 4], 0x51'),
    ('seg_1998_03.asm', '15E6', 'call far 24BC:0D1C'),
    ('seg_1998_03.asm', '15F2', 'dec byte ptr es:[di + 4]'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def table_errors():
    errs = []
    if [DS[0xD1A + i] for i in range(16)] != FORM_STEP:
        errs.append('DS:0D1A')
    if [DS[0xD74 + 2 * i] | DS[0xD75 + 2 * i] << 8 for i in range(16)] != WEIGHT:
        errs.append('DS:0D74')
    return errs


def bit(n):
    """The set element n of `232A:00D5` / `00F8` / `24BC:0259` is the bit n - 1."""
    return 1 << (n - 1)


def cards_step(b):
    """1998:12BE on the byte p15[0xB]: the discipline after a match. n = 2 and n = 8 (a suspension served) are cleared; a sending-off (n = 6)
    suspends (sets n = 8) and is cleared; a booking (n = 5): the first yellow (n = 4 clear) sets n = 4, the second (n = 4 set) suspends
    (sets n = 8) and clears n = 4; the booking is cleared."""
    b &= ~bit(2) & ~bit(8)
    if b & bit(6):
        b |= bit(8)
    b &= ~bit(6)
    if b & bit(5):
        if b & bit(4):
            b = (b | bit(8)) & ~bit(4)
        else:
            b |= bit(4)
    return b & ~bit(5) & 0xFF


def form_clamp(v, lo=1, hi=0x20):
    """1998:0DAE."""
    return lo if v < lo else hi if v > hi else v


def reserve_position(p8_6, p8_7, slot, human, first_reserve=12):
    """1897 at 1A44-1A6B: after the pass, for a computer club's reserve (slot above 11) the position byte becomes the group."""
    return p8_7 if slot >= first_reserve and not human else p8_6


def scorer_accepts(group, weight_draw, rating_draw):
    """1897 at 1B20-1B4D: a goal goes to the picked outfielder (group <> 0) when the second draw `random(p8[4])` (1B45) is strictly above the
    first, `random(DS:0D74[p8[6]])` (1B35); `jle 0x1b92` skips otherwise."""
    return group != 0 and rating_draw > weight_draw


def p15(img, pid):
    return img[P15 + 15 * pid:P15 + 15 * pid + 15]


def w2(f):
    return f[2] | f[3] << 8


def survey(gs, first_reserve=12, allowed=0x89, lo=1, hi=32):
    cnt = {'players': 0, 'k1_reserves': 0, 'k1_reserves_eq': 0, 'k1_before': 0, 'k1_before_eq': 0, 'k1_first': 0, 'k1_first_eq': 0,
           'k2_bad': 0, 'k2_seen': 0, 'k3_pairs': 0, 'k3_suspended_stay': 0, 'k3_yellow_lost': 0,
           'k4_bad': 0, 'k4_at_lo': 0, 'k4_at_hi': 0,
           'k5_computer': 0, 'k5_computer_changed': 0, 'k5_human': 0, 'k5_human_changed': 0,
           'k6_fell': 0, 'k6_delta_ne': 0}
    for n, img in gs:
        for c in range(1, 177):
            human = c == HUMAN
            for k, x in enumerate(T193.squad(img, c), 1):
                q, f = T193.p8(img, x), p15(img, x)
                cnt['players'] += 1
                if not human:
                    if k >= first_reserve:
                        cnt['k1_reserves'] += 1
                        cnt['k1_reserves_eq'] += int(q[6] == q[7])
                    if k == first_reserve - 1:
                        cnt['k1_before'] += 1
                        cnt['k1_before_eq'] += int(q[6] == q[7])
                    if k == first_reserve:
                        cnt['k1_first'] += 1
                        cnt['k1_first_eq'] += int(q[6] == q[7])
                cnt['k2_bad'] += int(f[0xB] & ~allowed & 0xFF != 0)
                cnt['k2_seen'] |= f[0xB]
                cnt['k4_bad'] += int(not lo <= f[6] <= hi)
                cnt['k4_at_lo'] += int(f[6] == lo)
                cnt['k4_at_hi'] += int(f[6] == hi)
    gaps = {}
    for (n0, i0), (n1, i1) in zip(gs, gs[1:]):
        sc = cc = 0
        for c in range(1, 177):
            s1 = set(T193.squad(i1, c))
            for x in T193.squad(i0, c):
                if x not in s1:
                    continue
                a, b = p15(i0, x), p15(i1, x)
                qa, qb = T193.p8(i0, x), T193.p8(i1, x)
                bucket = 'human' if c == HUMAN else 'computer'
                cnt[f'k5_{bucket}'] += 1
                cnt[f'k5_{bucket}_changed'] += int((qa[3], qa[4]) != (qb[3], qb[4]))
                cnt['k6_fell'] += int(w2(b) < w2(a) or b[5] < a[5])
                cnt['k6_delta_ne'] += int(w2(b) - w2(a) != b[5] - a[5])
                if qa[7] == 0:
                    cc += w2(b) - w2(a)
                else:
                    sc += w2(b) - w2(a)
                ca, cb = a[0xB] & 0x88, b[0xB] & 0x88
                cnt['k3_pairs'] += 1
                cnt['k3_suspended_stay'] += int(ca & 0x80 and cb & 0x80)
                if ca & 0x08 and not cb & 0x08:
                    cnt['k3_yellow_lost'] += 1
        gaps[f'{n0}->{n1}'] = [sc, cc]
    cnt['k6_pairs_off'] = sum(int(abs(a - b) > 0.05 * max(a, b)) for a, b in gaps.values())
    cnt['k6_goals'] = sum(a for a, _ in gaps.values())
    return cnt, gaps


def sha(x):
    return hashlib.sha256(x).hexdigest()


def refused(cnt, allowed=0x89):
    """Whether the counts break a relation (an empty list: they hold)."""
    bad = []
    if cnt['k1_reserves_eq'] != cnt['k1_reserves'] or cnt['k1_first_eq'] != cnt['k1_first']:
        bad.append('K1 the reserves')
    if cnt['k1_before_eq'] == cnt['k1_before']:
        bad.append('K1 the slot before the first reserve is not a boundary')
    if cnt['k2_bad'] or cnt['k2_seen'] != allowed:
        bad.append('K2')
    if cnt['k3_suspended_stay']:
        bad.append('K3')
    if cnt['k4_bad'] or not cnt['k4_at_lo'] or not cnt['k4_at_hi']:
        bad.append('K4')
    if cnt['k5_computer_changed'] or cnt['k5_human_changed'] < 10:
        bad.append('K5')
    if cnt['k6_fell'] or cnt['k6_delta_ne'] or cnt['k6_pairs_off']:
        bad.append('K6')
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T198 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T198 listing ok: {len(CITED)} cited instructions, the two tables')
    gs = sorted(T189.games() if T189.SAVES.exists() else [], key=lambda g: g[1][GAME])
    if not gs:
        print('T198 states skipped: no saves under .cache (rule 14)')
        return
    cnt, gaps = survey(gs)
    bad = refused(cnt)
    if bad:
        raise SystemExit(f'T198 FAILED: {bad} {cnt}')
    print(f'T198 ok: {cnt["players"]} players: {cnt["k1_reserves"]} computer reserves all have p8[6] = p8[7] (the eleventh slot: only '
          f'{cnt["k1_before_eq"]} of {cnt["k1_before"]}); card bits within {{n = 1, 4, 8}}; {cnt["k3_pairs"]} stayers, no suspension persists, '
          f'{cnt["k3_yellow_lost"]} yellows lost; form 1 ..= 32 ({cnt["k4_at_lo"]} at 1, {cnt["k4_at_hi"]} at 32); {cnt["k5_computer"]} computer '
          f'stayers keep rating and byte +3, {cnt["k5_human_changed"]} of {cnt["k5_human"]} human ones change; {cnt["k6_goals"]} outfield goals '
          f'~ conceded in all {len(gaps)} pairs')
    for label, kw in (('the reserves from slot 11', {'first_reserve': 11}), ('the reserves from slot 13', {'first_reserve': 13}),
                      ('the card alphabet with n = 2', {'allowed': 0x8B}), ('the form from 0', {'lo': 0}), ('the form to 31', {'hi': 31})):
        c2, _ = survey(gs, **kw)
        if not refused(c2, kw.get('allowed', 0x89)):
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T198 ok: 5 changed readings are refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T198 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T198', 'counts': cnt, 'goals_by_gap': gaps,
                                      'games': {n: sha(img) for n, img in gs}}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
