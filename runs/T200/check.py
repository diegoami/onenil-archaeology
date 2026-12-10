#!/usr/bin/env python3
"""T200: the European cups' advance test and the European Cup's group stage: 1B55:1ADA, 06E8:120B, 1B55:24C3, 3B99 (F197).

    python3 runs/T200/check.py --check       the listing and tables, then (with .cache) the saved season
    python3 runs/T200/check.py --record      write european-r0001.json (append-only: refuses to overwrite)

1. The listing (committed under static/): the instructions F197 cites are present.
2. The tables (committed, static/1-0-exe/data): the venue table DS:113C, the group schedule DS:0327 and the group weeks DS:A25B.
3. The season (private, .cache/saves; rule 14): the `post-league30` game (week 56) holds the whole of season 1's calendars and results, and the earlier
   saves agree with it on every score byte of the weeks they hold (one timeline). In it:
   E1 the advance test `1ADA` (aggregate goals, then away goals, then the decider's status nibble 8) picks, for each European cup and each two-legged
      round (weeks 10/12, 20/22; and 27/33, 39/43 for the kinds 7 and 8), exactly the clubs that play the next round;
   E2 the eight winners of the European Cup's second round are the eight clubs `DS:DCA6` of the group stage;
   E3 the 24 group fixtures follow the schedule: in each group of four (`DCA6[0..3]`, `DCA6[4..7]`), club i hosts club j in the week `DS:A25B[DS:0327[4i + j]]`;
   E4 the group table rows (`[DS:DCB6]`, 12 bytes per club of `DCA6`) equal the tally of the group matches played (`24C3`), in the four games that hold
      one, the last of them with all six rounds.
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
_spec = importlib.util.spec_from_file_location('t199_check', ROOT / 'runs/T199/check.py')
T199 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T199)
T189 = T199.T189
DS, GAME, HUMAN = T189.DS, T189.GAME, T189.HUMAN
CAL, SCORE = T199.CAL, T199.SCORE
GROUP, ROWS = T189.OFF['DS:DCA6'], T189.OFF['[DS:DCB6]']
RECORD = HERE / 'european-r0001.json'
ROUNDS = {6: [(10, 12), (20, 22)], 7: [(10, 12), (20, 22), (27, 33), (39, 43)], 8: [(10, 12), (20, 22), (27, 33), (39, 43)]}
GROUP_WEEKS = (27, 33, 39, 43, 48, 53)

CITED = [   # (file, address, the listing's text)
    ('seg_1B55_03.asm', '1ADE', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1AED', 'call 0x17f9'),
    ('seg_1B55_03.asm', '1AF3', 'cmp al, byte ptr [bp - 3]'),
    ('seg_1B55_03.asm', '1AF8', 'jmp 0x1b82'),
    ('seg_1B55_03.asm', '1AFB', 'mov al, byte ptr [bp - 4]'),
    ('seg_1B55_03.asm', '1B01', 'jne 0x1b44'),
    ('seg_1B55_03.asm', '1B03', 'push 1'),
    ('seg_1B55_03.asm', '1B06', 'call 0x1a8b'),
    ('seg_1B55_03.asm', '1B1F', 'shr ax, 4'),
    ('seg_1B55_03.asm', '1B23', 'push 0'),
    ('seg_1B55_03.asm', '1B26', 'call 0x1a8b'),
    ('seg_1B55_03.asm', '1B3F', 'pop dx'),
    ('seg_1B55_03.asm', '1B42', 'jg 0x1b82'),
    ('seg_1B55_03.asm', '1B44', 'push word ptr [bp + 0xa]'),
    ('seg_1B55_03.asm', '1B4E', 'call 0x1a1c'),
    ('seg_1B55_03.asm', '1B53', 'je 0x1b7e'),
    ('seg_1B55_03.asm', '1B6D', 'mov al, byte ptr es:[di - 0xaf]'),
    ('seg_1B55_03.asm', '1B76', 'shr ax, 4'),
    ('seg_1B55_03.asm', '1B79', 'cmp ax, 8'),
    ('seg_1B55_03.asm', '1B7C', 'je 0x1b82'),
    ('seg_1B55_03.asm', '1B7E', 'mov al, 0'),
    ('seg_1B55_03.asm', '1B82', 'mov al, 1'),
    ('seg_1B55_03.asm', '1A8B', 'enter 6, 0'),
    ('seg_1B55_03.asm', '1A92', 'mov ax, word ptr ss:[di + 8]'),
    ('seg_1B55_03.asm', '1AB0', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1B55_03.asm', '1AB4', 'and al, 0xf'),
    ('seg_1B55_03.asm', '1AB8', 'cmp ax, word ptr [bp + 6]'),
    ('seg_1B55_03.asm', '1ABB', 'jne 0x1ac9'),
    ('seg_1B55_03.asm', '1AC4', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_03.asm', '1AC9', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_03.asm', '1AD0', 'mov word ptr [bp - 2], ax'),
    ('seg_1B55_03.asm', '17FD', 'mov dx, word ptr [bp + 0xc]'),
    ('seg_1B55_03.asm', '180C', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '1816', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '1821', 'mov byte ptr es:[di], al'),
    ('seg_1B55_03.asm', '1827', 'mov byte ptr es:[di + 1], al'),
    ('seg_1B55_03.asm', '183A', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1B55_03.asm', '1844', 'call far 232A:01E3'),
    ('seg_1B55_03.asm', '184F', 'add byte ptr es:[di], al'),
    ('seg_1B55_03.asm', '1855', 'add byte ptr es:[di + 1], al'),
    ('seg_1B55_04.asm', '24E0', 'call far 232A:01E3'),
    ('seg_1B55_04.asm', '24F2', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_1B55_04.asm', '24F8', 'cmp ax, word ptr [bp + 8]'),
    ('seg_1B55_04.asm', '2500', 'mov word ptr [bp - 8], ax'),
    ('seg_1B55_04.asm', '2503', 'cmp word ptr [bp - 4], 8'),
    ('seg_1B55_04.asm', '252B', 'mov al, byte ptr es:[di - 0xb0]'),
    ('seg_1B55_04.asm', '2533', 'cmp al, byte ptr [di - 0x235b]'),
    ('seg_1B55_04.asm', '253C', 'mov word ptr [bp - 6], ax'),
    ('seg_1B55_04.asm', '254F', 'inc byte ptr es:[di - 0xc]'),
    ('seg_1B55_04.asm', '2553', 'imul ax, word ptr [bp - 6], 0xc'),
    ('seg_1B55_04.asm', '255D', 'inc byte ptr es:[di - 0xc]'),
    ('seg_1B55_04.asm', '2572', 'add word ptr es:[di - 4], dx'),
    ('seg_1B55_04.asm', '2587', 'add word ptr es:[di - 2], dx'),
    ('seg_1B55_04.asm', '259C', 'add word ptr es:[di - 2], dx'),
    ('seg_1B55_04.asm', '25B1', 'add word ptr es:[di - 4], dx'),
    ('seg_1B55_04.asm', '25B8', 'cmp al, byte ptr [bp - 1]'),
    ('seg_1B55_04.asm', '25BB', 'jbe 0x25ea'),
    ('seg_1B55_04.asm', '25C7', 'inc byte ptr es:[di - 0xa]'),
    ('seg_1B55_04.asm', '25D5', 'add byte ptr es:[di - 0xb], 2'),
    ('seg_1B55_04.asm', '25E4', 'inc byte ptr es:[di - 5]'),
    ('seg_1B55_04.asm', '25FC', 'inc byte ptr es:[di - 8]'),
    ('seg_1B55_04.asm', '260A', 'inc byte ptr es:[di - 0xb]'),
    ('seg_1B55_04.asm', '2618', 'inc byte ptr es:[di - 7]'),
    ('seg_1B55_04.asm', '2626', 'inc byte ptr es:[di - 0xb]'),
    ('seg_1B55_04.asm', '2636', 'inc byte ptr es:[di - 6]'),
    ('seg_1B55_04.asm', '2644', 'inc byte ptr es:[di - 9]'),
    ('seg_1B55_04.asm', '2652', 'add byte ptr es:[di - 0xb], 2'),
    ('seg_1B55_06.asm', '3B9D', 'cmp byte ptr [bp + 8], 3'),
    ('seg_1B55_06.asm', '3BA7', 'ja 0x3bd1'),
    ('seg_1B55_06.asm', '3BAD', 'jne 0x3bb5'),
    ('seg_1B55_06.asm', '3BB3', 'ja 0x3bd1'),
    ('seg_1B55_06.asm', '3BBB', 'cmp byte ptr [bp + 0xa], 0x39'),
    ('seg_1B55_06.asm', '3BC1', 'cmp byte ptr [bp + 8], 7'),
    ('seg_1B55_06.asm', '3BC7', 'cmp byte ptr [bp + 0xa], 0x30'),
    ('seg_1B55_06.asm', '3BCB', 'je 0x3bd1'),
    ('seg_1B55_06.asm', '3C01', 'mov byte ptr es:[di + 1], al'),
    ('seg_1B55_06.asm', '3C08', 'mov byte ptr es:[di], al'),
    ('seg_1B55_06.asm', '3C1B', 'mov al, byte ptr [di + 0x113c]'),
    ('seg_1B55_06.asm', '3C26', 'mov byte ptr es:[di + 2], al'),
    ('seg_1B55_06.asm', '3C55', 'mov byte ptr es:[di + 1], al'),
    ('seg_1B55_06.asm', '3C5C', 'mov byte ptr es:[di], al'),
    ('seg_1B55_06.asm', '3C6F', 'mov al, byte ptr [di + 0x113e]'),
    ('seg_1B55_06.asm', '3C7A', 'mov byte ptr es:[di + 2], al'),
    ('seg_06E8_02.asm', '121F', 'mov byte ptr [di - 0x2353], al'),
    ('seg_06E8_02.asm', '1223', 'cmp word ptr [bp - 6], 8'),
    ('seg_06E8_02.asm', '123B', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_02.asm', '124B', 'add di, 0xff8b'),
    ('seg_06E8_02.asm', '124F', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_06E8_02.asm', '1256', 'cmp byte ptr es:[di], 6'),
    ('seg_06E8_02.asm', '125F', 'mov al, byte ptr [di - 0x282b]'),
    ('seg_06E8_02.asm', '1266', 'push 0x14'),
    ('seg_06E8_02.asm', '1268', 'push 0x16'),
    ('seg_06E8_02.asm', '126A', 'call far 1B55:1ADA'),
    ('seg_06E8_02.asm', '126F', 'or al, al'),
    ('seg_06E8_02.asm', '1273', 'inc word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '1280', 'mov byte ptr [di - 0x235b], al'),
    ('seg_06E8_02.asm', '128B', 'mov word ptr [bp - 2], 8'),
    ('seg_06E8_02.asm', '1299', 'call far 232A:076D'),
    ('seg_06E8_02.asm', '12A0', 'add di, 0xdca5'),
    ('seg_06E8_02.asm', '12B1', 'call far 24BC:0203'),
    ('seg_06E8_02.asm', '12DA', 'cmp byte ptr [di + 0x327], 0'),
    ('seg_06E8_02.asm', '12E4', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_02.asm', '12EC', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_02.asm', '12FC', 'mov al, byte ptr [di + 0x327]'),
    ('seg_06E8_02.asm', '1304', 'mov al, byte ptr [di - 0x5da5]'),
    ('seg_06E8_02.asm', '1309', 'push 6'),
    ('seg_06E8_02.asm', '130D', 'call far 1B55:3B99'),
    ('seg_06E8_02.asm', '1348', 'call far 1B55:3B99'),
    ('seg_06E8_02.asm', '1369', 'mov di, word ptr [bp - 6]'),
    ('seg_06E8_02.asm', '1375', 'call far 1B55:4B1C'),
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
    if [DS[0x113C + i] for i in range(4)] != [1, 2, 0, 2]:
        errs.append('DS:113C')
    if [DS[0x327 + 4 * i + j] for i in range(1, 5) for j in range(1, 5)] != \
            [0, 5, 1, 6, 2, 0, 3, 4, 4, 6, 0, 2, 3, 1, 5, 0]:
        errs.append('DS:0327')
    if [DS[0xA25B + t] for t in range(1, 7)] != list(GROUP_WEEKS):
        errs.append('DS:A25B')
    return errs


def advances(tot_c, tot_o, away_c, away_o, status8, away_rule=True):
    """1B55:1ADA: the club goes through when its aggregate is higher (1AF3: `jbe` falls to the level test); when level, when its away goals are
    higher (1B42 `jg`); when both are level (`1A1C`: 1B4E), when the status nibble of its second leg is 8 (1B79-1B7C)."""
    if tot_c > tot_o:
        return True
    if tot_c < tot_o:
        return False
    if away_rule and away_c > away_o:
        return True
    return (away_c == away_o or not away_rule) and status8


def group_update(row_a, row_b, ga, gb):
    """1B55:24C3 for the listed (home) club A and its opponent B with the goals `ga`, `gb`: both rows' played (+0), goals for (+8) and against (+10);
    a win is two points (25D5, 2652), a draw one (260A, 2626); the home win (+2), the away win (+3), the draws (+4 home, +5 away), the home loss (+6) and the
    away loss (+7) are the row's bytes."""
    a, b = list(row_a), list(row_b)
    for r, f, g in ((a, ga, gb), (b, gb, ga)):
        r[0] += 1
        r[8] += f
        r[9] += g
    if ga > gb:
        a[1] += 2
        a[2] += 1
        b[7] += 1
    elif ga == gb:
        a[1] += 1
        b[1] += 1
        a[4] += 1
        b[5] += 1
    else:
        b[1] += 2
        b[3] += 1
        a[6] += 1
    return a, b


def fixture_venues(single):
    """1B55:3B99: the venue nibbles of the first-named club and its opponent: `DS:113C[single]`, `DS:113E[single]`."""
    return DS[0x113C + single], DS[0x113E + single]


def fixture_week(i, j):
    """06E8:12DA-1348: club i (1 ..= 4) hosts club j in the week `DS:A25B[DS:0327[4i + j]]` (none when the table is 0)."""
    t = DS[0x327 + 4 * i + j]
    return DS[0xA25B + t] if t else None


def cal(img, c, w):
    return tuple(img[CAL + (c - 1) * 174 + 3 * (w - 1):CAL + (c - 1) * 174 + 3 * w])


def sc(img, c, w):
    b = img[SCORE + (c - 1) * 58 + w - 1]
    return b & 15, b >> 4


def tie(img, c, w1, w2):
    """The inputs of `advances` for club c's tie of the weeks w1, w2, from the club's own score bytes and venue nibbles."""
    a, b = sc(img, c, w1), sc(img, c, w2)
    home_first = cal(img, c, w1)[2] & 15 == 1
    away_c = b[0] if home_first else a[0]
    away_o = a[1] if home_first else b[1]
    return a[0] + b[0], a[1] + b[1], away_c, away_o, cal(img, c, w2)[2] >> 4 == 8


def entrants(img, kind, w):
    return {c for c in range(1, 177) if cal(img, c, w)[0] == kind and cal(img, c, w)[1]}


def group_rows(img):
    rows, played = {}, 0
    for i in range(8):
        c = img[GROUP + i]
        r = [0] * 10
        for w in GROUP_WEEKS:
            if w > img[GAME]:
                continue
            kind, o, vs = cal(img, c, w)
            if kind != 6 or not o:
                continue
            g, ga = sc(img, c, w)
            home = vs & 15 == 1
            r[0] += 1
            r[8] += g
            r[9] += ga
            if g > ga:
                r[1] += 2
                r[2 if home else 3] += 1
            elif g == ga:
                r[1] += 1
                r[4 if home else 5] += 1
            else:
                r[6 if home else 7] += 1
            played += 1
        rows[c] = r
    return rows, played


def survey(img, away_rule=True, points=2):
    cnt = {'rounds': 0, 'ties': 0, 'ties_level': 0, 'ties_away': 0, 'chain_bad': 0}
    for kind, rounds in ROUNDS.items():
        prev = None
        for w1, w2 in rounds:
            ent = entrants(img, kind, w1)
            if prev is not None and ent != prev:
                cnt['chain_bad'] += 1
            win = set()
            for c in ent:
                t = tie(img, c, w1, w2)
                cnt['ties'] += 1
                cnt['ties_level'] += int(t[0] == t[1])
                cnt['ties_away'] += int(t[0] == t[1] and t[2] != t[3])
                if advances(*t, away_rule=away_rule):
                    win.add(c)
            cnt['rounds'] += 1
            prev = win
            if kind == 6 and (w1, w2) == (20, 22):
                cnt['e2_ok'] = int(win == {img[GROUP + i] for i in range(8)})
    cnt['ties'] //= 2
    cnt['ties_level'] //= 2
    cnt['ties_away'] //= 2
    bad = 0
    for g in (0, 1):
        cl = [img[GROUP + 4 * g + i] for i in range(4)]
        for i in range(1, 5):
            for j in range(1, 5):
                w = fixture_week(i, j)
                if w is None:
                    continue
                k, o, vs = cal(img, cl[i - 1], w)
                bad += int(not (k == 6 and o == cl[j - 1] and vs & 15 == fixture_venues(0)[0]
                                and cal(img, cl[j - 1], w)[2] & 15 == fixture_venues(0)[1]))
    cnt['e3_bad'] = bad
    rows, played = group_rows(img)
    got = {img[GROUP + i]: list(img[ROWS + 12 * i:ROWS + 12 * i + 8]) + [img[ROWS + 12 * i + 8] | img[ROWS + 12 * i + 9] << 8,
                                                                         img[ROWS + 12 * i + 10] | img[ROWS + 12 * i + 11] << 8]
           for i in range(8)}
    if points != 2:
        rows = {c: [r[0], r[1] // 2 * points + r[1] % 2] + r[2:] for c, r in rows.items()}
    cnt['e4_rows'] = sum(int(rows[c] == got[c]) for c in rows)
    cnt['e4_played'] = played // 2
    return cnt


def refused(cnt):
    bad = []
    if cnt['chain_bad'] or cnt['rounds'] != 10 or not cnt['ties_away'] or cnt['ties_level'] < 8:
        bad.append('E1')
    if cnt.get('e2_ok') != 1:
        bad.append('E2')
    if cnt['e3_bad']:
        bad.append('E3')
    if cnt['e4_rows'] != 8 or cnt['e4_played'] != 24:
        bad.append('E4')
    return bad


def sha(x):
    return hashlib.sha256(x).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    errs = listing_errors() + table_errors()
    if errs:
        raise SystemExit('T200 FAILED (listing or tables):\n  ' + '\n  '.join(errs))
    print(f'T200 listing ok: {len(CITED)} cited instructions, the three tables')
    path = T189.SAVES / 'post-league30/SAVE1.1-0'
    if not path.exists():
        print('T200 states skipped: no saves under .cache (rule 14)')
        return
    img = path.read_bytes()
    off = sum(int(g[SCORE + (c - 1) * 58 + w - 1] != img[SCORE + (c - 1) * 58 + w - 1])
              for _, g in T189.games() for c in range(1, 177) for w in range(1, g[GAME] + 1))
    if off:
        raise SystemExit(f'T200 FAILED: {off} score bytes of the earlier saves differ from the week-56 save')
    cnt = survey(img)
    bad = refused(cnt)
    if bad:
        raise SystemExit(f'T200 FAILED: {bad} {cnt}')
    print(f'T200 ok: {cnt["ties"]} two-legged ties of {cnt["rounds"]} rounds: the winners are the next round\'s entrants in each ({cnt["ties_level"]} level on '
          f'aggregate, {cnt["ties_away"]} of them settled by away goals); the group stage has the second round\'s 8 winners, all 24 fixtures follow the '
          f'schedule, the 8 rows of the table equal the {cnt["e4_played"]} results')
    for label, kw in (('no away-goals rule', {'away_rule': False}), ('three points for a win', {'points': 3})):
        if not refused(survey(img, **kw)):
            raise SystemExit(f'mutation NOT refused: {label}')
    print('T200 ok: a reading without the away-goals rule and one with three points for a win are refused')
    older = {}
    for name in ('league16', 'cup-winner', 'league24'):
        g = (T189.SAVES / name / 'SAVE1.1-0').read_bytes()
        rows, played = group_rows(g)
        got = {g[GROUP + i]: list(g[ROWS + 12 * i:ROWS + 12 * i + 8]) + [g[ROWS + 12 * i + 8] | g[ROWS + 12 * i + 9] << 8,
                                                                         g[ROWS + 12 * i + 10] | g[ROWS + 12 * i + 11] << 8] for i in range(8)}
        older[name] = (sum(int(rows[c] == got[c]) for c in rows), played // 2)
        if older[name][0] != 8:
            raise SystemExit(f'T200 FAILED: the group table of {name} differs from the tally')
    print('T200 ok: the group table equals the tally at weeks 32, 37, 47 ' + str({k: v[1] for k, v in older.items()}) + ' results')
    cnt['older_rows_ok'] = {k: v[0] for k, v in older.items()}
    cnt['older_played'] = {k: v[1] for k, v in older.items()}
    if RECORD.exists() and json.loads(RECORD.read_text())['counts'] != cnt:
        raise SystemExit('T200 FAILED: differs from the record')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists: records are immutable (rule 13)')
        RECORD.write_text(json.dumps({'task': 'T200', 'counts': cnt, 'game': sha(img)}, indent=1, sort_keys=True) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')


if __name__ == '__main__':
    sys.exit(main())
