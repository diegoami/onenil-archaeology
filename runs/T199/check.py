#!/usr/bin/env python3
"""T199: the quick result of a computer fixture: 0AB9:E8F3 with D983, D904 and 17C2 (F196).

    python3 runs/T199/check.py --check       the listing, then (with .cache) the saved season
    python3 runs/T199/check.py --record      write quick-result-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F196 cites are present.
2. The season (private, .cache/saves; rule 14): the `post-league30` game (week 56) holds the whole of season 1's results, and the nine earlier
   saves agree with it byte for byte on every score byte of the weeks they hold (one timeline: R0). In it, for the league matches of two
   computer clubs (neither is the human club, the listed club is the home club, venue nibble 1):
   R1 when both clubs are of level 0 (club byte +0x37) the result has both sides at 2 goals or more in 1.2 % of the matches, against
      15 - 18 % in each of the four other 16-club divisions, and (1,1) in 22 % against 9 - 11 %: E9A8-E9AC takes one goal off each side when
      both have more than one. A threshold of 0 or 2 instead of 1 is refused (the second leaves the depletion at "both 2 or more" unexplained);
   R2 in the single-leg cups (calendar kinds 3 and 4, the league cup and the FA cup) between two computer clubs, the result is a tie in exactly the
      matches where one of the two clubs has the status nibble 8 (EA67-EAAE: the coin of the decider) and where both have 4 otherwise;
   R3 no side scores more than 8 (the 8 chances of `D983(8)`; 7 is the most seen).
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
GAME, HUMAN = T189.GAME, T189.HUMAN
SCORE = T189.OFF['[DS:D7CE]']
CAL = T189.OFF['[DS:D7CA]']
RECORD = HERE / 'quick-result-r0001.json'

CITED = [   # (file, address, the listing's text)
    ('seg_0AB9_22.asm', 'E91C', 'add di, 0xff4f'),
    ('seg_0AB9_22.asm', 'E93D', 'and al, 0xf'),
    ('seg_0AB9_22.asm', 'E93F', 'cmp al, 1'),
    ('seg_0AB9_22.asm', 'E947', 'call far 1B55:50EB'),
    ('seg_0AB9_22.asm', 'E95A', 'call far 1B55:50EB'),
    ('seg_0AB9_22.asm', 'E961', 'call 0xd983'),
    ('seg_0AB9_22.asm', 'E97A', 'cmp byte ptr es:[di - 7], 0'),
    ('seg_0AB9_22.asm', 'E993', 'cmp byte ptr es:[di - 7], 0'),
    ('seg_0AB9_22.asm', 'E99A', 'cmp byte ptr [0xd086], 1'),
    ('seg_0AB9_22.asm', 'E9A1', 'cmp byte ptr [0xd087], 1'),
    ('seg_0AB9_22.asm', 'E9A8', 'dec byte ptr [0xd086]'),
    ('seg_0AB9_22.asm', 'E9AC', 'dec byte ptr [0xd087]'),
    ('seg_0AB9_22.asm', 'E9B0', 'push word ptr [0xd086]'),
    ('seg_0AB9_22.asm', 'E9D6', 'call far 232A:01C5'),
    ('seg_0AB9_22.asm', 'E9E9', 'cmp ax, 1'),
    ('seg_0AB9_22.asm', 'E9EC', 'je 0xe9f1'),
    ('seg_0AB9_22.asm', 'E9F1', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_22.asm', 'EA06', 'call 0xd904'),
    ('seg_0AB9_22.asm', 'EA0B', 'jne 0xea10'),
    ('seg_0AB9_22.asm', 'EA10', 'push 3'),
    ('seg_0AB9_22.asm', 'EA12', 'call 0xd983'),
    ('seg_0AB9_22.asm', 'EA15', 'push word ptr [0xd086]'),
    ('seg_0AB9_22.asm', 'EA3B', 'call far 232A:01C5'),
    ('seg_0AB9_22.asm', 'EA55', 'call 0xd904'),
    ('seg_0AB9_22.asm', 'EA5C', 'push 2'),
    ('seg_0AB9_22.asm', 'EA5E', 'call far 24BC:0D1C'),
    ('seg_0AB9_22.asm', 'EA63', 'or al, al'),
    ('seg_0AB9_22.asm', 'EA6A', 'mov al, byte ptr es:[di + 2]'),
    ('seg_0AB9_22.asm', 'EA72', 'add ax, 0x80'),
    ('seg_0AB9_22.asm', 'EA75', 'mov byte ptr es:[di + 2], al'),
    ('seg_0AB9_22.asm', 'EA7B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_22.asm', 'EAAE', 'mov byte ptr es:[di + 2], al'),
    ('seg_0AB9_20.asm', 'D92E', 'cmp byte ptr es:[di], 3'),
    ('seg_0AB9_20.asm', 'D934', 'cmp byte ptr es:[di], 4'),
    ('seg_0AB9_20.asm', 'D93A', 'cmp byte ptr es:[di], 6'),
    ('seg_0AB9_20.asm', 'D940', 'cmp word ptr [bp + 4], 0x39'),
    ('seg_0AB9_20.asm', 'D946', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_20.asm', 'D949', 'cmp byte ptr es:[di], 7'),
    ('seg_0AB9_20.asm', 'D94F', 'cmp word ptr [bp + 4], 0x30'),
    ('seg_0AB9_20.asm', 'D955', 'push word ptr [bp + 6]'),
    ('seg_0AB9_20.asm', 'D95B', 'call far 1B55:17C2'),
    ('seg_0AB9_20.asm', 'D965', 'push word ptr [bp + 6]'),
    ('seg_0AB9_20.asm', 'D96B', 'call far 1998:022B'),
    ('seg_0AB9_20.asm', 'D974', 'call far 1B55:1A1C'),
    ('seg_0AB9_20.asm', 'D983', 'enter 8, 0'),
    ('seg_0AB9_20.asm', 'D9A0', 'xor ax, ax'),
    ('seg_0AB9_20.asm', 'D9AD', 'xor ax, 1'),
    ('seg_0AB9_20.asm', 'D9B8', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9C7', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9CD', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'D9DF', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9EE', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9F4', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'DA0B', 'push ax'),
    ('seg_0AB9_20.asm', 'DA15', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'DA1D', 'jle 0xda29'),
    ('seg_0AB9_20.asm', 'DA25', 'inc byte ptr [di - 0x2f7b]'),
    ('seg_0AB9_20.asm', 'DA29', 'cmp word ptr [bp - 2], 1'),
    ('seg_1B55_03.asm', '17C9', 'imul ax, word ptr [bp + 8], 0x3a'),
    ('seg_1B55_03.asm', '17D5', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '17DF', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '17E7', 'cmp al, byte ptr [bp - 3]'),
    ('seg_1B55_03.asm', '17EA', 'mov al, 0'),
    ('seg_1B55_03.asm', '17EC', 'jne 0x17ef'),
    ('seg_1B55_03.asm', '17EE', 'inc ax'),
    ('seg_1B55_03.asm', '1A1C', 'enter 4, 0'),
    ('seg_1B55_03.asm', '1A2F', 'call 0x17f9'),
    ('seg_1B55_03.asm', '1A38', 'jne 0x1a7b'),
    ('seg_1998_01.asm', '0232', 'cmp ax, 0xc'),
    ('seg_1998_01.asm', '0237', 'mov word ptr [bp - 2], 0xa'),
    ('seg_1998_01.asm', '023E', 'cmp ax, 0x16'),
    ('seg_1998_01.asm', '0243', 'mov word ptr [bp - 2], 0x14'),
    ('seg_1998_01.asm', '024A', 'cmp ax, 0x21'),
    ('seg_1998_01.asm', '024F', 'mov word ptr [bp - 2], 0x1b'),
    ('seg_1998_01.asm', '0256', 'cmp ax, 0x2b'),
    ('seg_1998_01.asm', '025B', 'mov word ptr [bp - 2], 0x27'),
    ('seg_1998_01.asm', '0262', 'cmp ax, 0x35'),
    ('seg_1998_01.asm', '0267', 'mov word ptr [bp - 2], 0x30'),
]


def listing_errors():
    cache, errs = {}, []
    for name, addr, text in CITED:
        if name not in cache:
            cache[name] = T189.listing(name)
        if cache[name].get(addr) != text:
            errs.append(f'{name} {addr}: {text}')
    return errs


def shave(g0, g1, level0, level1, threshold=1):
    """0AB9:E97A-E9AC: for two computer-level-0 clubs (`rec[0x37] = 0` for both: E97A, E993) with each side above `threshold` (jbe at E99F, E9A6),
    one goal comes off each side."""
    if level0 == 0 and level1 == 0 and g0 > threshold and g1 > threshold:
        return g0 - 1, g1 - 1
    return g0, g1


def unpack(byte):
    """`232A:01E3`: the listed club's goals (low nibble) and the opponent's (high nibble)."""
    return byte & 15, byte >> 4


def pack(g0, g1):
    """`232A:01C5` on the word `DS:D086` (the listed club's goals) / `D087`."""
    return g0 | g1 << 4


def decider_needed(kind, week, byte):
    """0AB9:D904 on the single-leg branch: calendar kinds 3 and 4, kind 6 in week 0x39 and kind 7 in week 0x30 take `17C2`: the result is a tie.
    Otherwise (None) the two-legged test `1A1C` decides (not read)."""
    if kind in (3, 4) or (kind == 6 and week == 0x39) or (kind == 7 and week == 0x30):
        lo, hi = unpack(byte)
        return lo == hi
    return None


def first_leg_week(week):
    """1998:022B: the second leg's week -> the first leg's; any other week keeps the frame's word (not read)."""
    return {0x0C: 0x0A, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}.get(week)


def decider_status(status, coin):
    """0AB9:EA5E-EAAE: `24BC:0D1C(2)` is `random(2) = 1`. On the coin the listed club's status nibble becomes 8 (`(status & 0xF) + 0x80`), else its opponent's."""
    return (0x80 + (status[0] & 15), status[1]) if coin else (status[0], 0x80 + (status[1] & 15))


def season(img):
    """The league and cup results of two computer clubs: ([(level0, level1, g0, g1)], [(kind, tied, n8, n4)], max goals)."""
    league, cups, top = [], [], 0
    for w in range(1, img[GAME] + 1):
        for c in range(1, 177):
            kind, o, vs = img[CAL + (c - 1) * 174 + 3 * (w - 1):CAL + (c - 1) * 174 + 3 * w]
            if not o or c == HUMAN or o == HUMAN:
                continue
            b = img[SCORE + (c - 1) * 58 + w - 1]
            if kind == 0 and vs & 15 == 1:
                g0, g1 = unpack(b)
                league.append((T193.rec(img, c)[0x37], T193.rec(img, o)[0x37], g0, g1))
                top = max(top, g0, g1)
            elif kind in (3, 4) and c < o:
                vs2 = img[CAL + (o - 1) * 174 + 3 * (w - 1) + 2]
                st = (vs >> 4, vs2 >> 4)
                if set(st) <= {4, 8}:
                    cups.append((kind, decider_needed(kind, w, b), st.count(8), st.count(4)))
    return league, cups, top


def shares(league, k):
    """level -> (matches, matches with both sides at k goals or more) for two clubs of the same level."""
    out = {}
    for l0, l1, g0, g1 in league:
        if l0 == l1:
            n, m = out.get(l0, (0, 0))
            out[l0] = (n + 1, m + int(g0 >= k and g1 >= k))
    return out


def depleted(league, k):
    s = shares(league, k)
    n0, m0 = s[0]
    n, m = sum(v[0] for l, v in s.items() if l), sum(v[1] for l, v in s.items() if l)
    return m0 / n0 < 0.4 * m / n


def survey(img, threshold=1):
    league, cups, top = season(img)
    s1 = shares(league, 1)
    s11 = {}
    for l0, l1, g0, g1 in league:
        if l0 == l1:
            n, m = s11.get(l0, (0, 0))
            s11[l0] = (n + 1, m + int((g0, g1) == (1, 1)))
    cnt = {'league_matches': len(league), 'level0_matches': s1[0][0], 'level0_both2': shares(league, 2)[0][1],
           'level0_one_one': s11[0][1], 'others_matches': sum(v[0] for l, v in s1.items() if l),
           'others_both2': sum(v[1] for l, v in shares(league, 2).items() if l),
           'others_one_one': sum(v[1] for l, v in s11.items() if l),
           'dep1': int(depleted(league, 1)), 'dep2': int(depleted(league, 2)), 'dep3': int(depleted(league, 3)),
           'cup_matches': len(cups), 'cup_ties': sum(int(c[1]) for c in cups),
           'cup_ties_one_winner': sum(int(c[1] and c[2] == 1 and c[3] == 1) for c in cups),
           'cup_other_both4': sum(int(not c[1] and c[2] == 0 and c[3] == 2) for c in cups), 'top_goals': top}
    cnt['threshold'] = threshold
    cnt['shave_ok'] = int(bool(cnt['dep%d' % (threshold + 1)]) and (threshold == 0 or not cnt['dep%d' % threshold])) \
        if threshold >= 0 and threshold + 1 <= 3 else 0
    return cnt


def refused(cnt):
    bad = []
    if not cnt['shave_ok'] or cnt['level0_one_one'] * cnt['others_matches'] < 1.5 * cnt['others_one_one'] * cnt['level0_matches']:
        bad.append('R1')
    if cnt['cup_ties'] != cnt['cup_ties_one_winner'] or cnt['cup_ties'] + cnt['cup_other_both4'] != cnt['cup_matches'] or not cnt['cup_ties']:
        bad.append('R2')
    if cnt['top_goals'] > 8:
        bad.append('R3')
    return bad


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors()
    if errs:
        raise SystemExit('T199 FAILED (listing):\n  ' + '\n  '.join(errs))
    print(f'T199 listing ok: {len(CITED)} cited instructions')
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T199 states skipped: no saves under .cache (rule 14)')
        return
    img = path.read_bytes()
    gs = T189.games()
    off = sum(int(g[SCORE + (c - 1) * 58 + w - 1] != img[SCORE + (c - 1) * 58 + w - 1])
              for _, g in gs for c in range(1, 177) for w in range(1, g[GAME] + 1))
    if off:
        raise SystemExit(f'T199 FAILED R0: {off} score bytes of the earlier saves differ from the week-56 save')
    cnt = survey(img)
    bad = refused(cnt)
    if bad:
        raise SystemExit(f'T199 FAILED: {bad} {cnt}')
    print(f'T199 ok: {len(gs)} earlier saves agree on every score byte; {cnt["level0_matches"]} level-0 computer matches have both sides at 2 or more in '
          f'{cnt["level0_both2"]} ({cnt["level0_both2"] / cnt["level0_matches"]:.1%}) and 1-1 in {cnt["level0_one_one"]} '
          f'({cnt["level0_one_one"] / cnt["level0_matches"]:.1%}), the {cnt["others_matches"]} others {cnt["others_both2"] / cnt["others_matches"]:.1%} and '
          f'{cnt["others_one_one"] / cnt["others_matches"]:.1%}; of {cnt["cup_matches"]} computer cup matches {cnt["cup_ties"]} are ties, each with one status-8 club; '
          f'most goals by a side {cnt["top_goals"]}')
    for t in (0, 2):
        if not refused(survey(img, t)):
            raise SystemExit(f'mutation NOT refused: threshold {t}')
    print('T199 ok: thresholds 0 and 2 for the shave are refused')
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T199 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T199', 'counts': cnt, 'game': sha(img)}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
