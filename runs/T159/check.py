#!/usr/bin/env python3
"""T159: the league state from any save, checked across the corpus by the listing's rules (F159).

    python3 runs/T159/check.py --check       the corpus and the T54 anchors against the record
    python3 runs/T159/check.py --mutation    the alternatives must be refused
    python3 runs/T159/check.py --record      write league-r0001.json (append-only)

For every league club of every local 96 save (.cache/saves/*/SAVE*.1-0 and the shipped save):
  1. the table row [DS:D7C6] equals 1B55:2301/223F applied to the calendar's played league
     entries and the score bytes;
  2. the four form counters and their season bests [DS:DCC0] equal the rebuild over the season;
  3. each division's four form rows equal F158's rule on the save's last league round. The round's
     start order is the D7D6 of a save of the same career taken between the previous league round
     and this one when the corpus holds one; otherwise F41's order on the table before the round,
     and a row whose holder depends on equal sort keys is counted undecided, never as matching;
  4. D7D6 is in F41's order and byte 0x36 of each club's 62-byte record is its position.
T54 anchors: the save of step-0131's restart holds step-0118's table (every column, in order) and
step-0124's form rows. Skips without .cache (rule 14).
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import league  # noqa: E402
from league import world  # noqa: E402

RECORD = HERE / 'league-r0001.json'
CACHE = ROOT / '.cache'
LEAGUE_DIR = CACHE / 'One-Nil96'
SHIPPED = 'One-Nil96/SAVE1.1-0'
T54 = ROOT / 'runs/T54/session-r0001'
TABLE_ROW = re.compile(r'│\s*(\d+)│ (.+?) │((?:\s*\d+ │){10})')
FORM_ROW = re.compile(r'(Consecutive wins|Consecutive defeats|Games without a win|Games without defeat)'
                      r'\s+([A-Za-z.\' ]+?)-*\s+(\d+)')
T54_COLS = ('P', 'HW', 'HD', 'HL', 'AW', 'AD', 'AL', 'F', 'A', 'Pts')      # step-0118's header


def sha(b):
    return hashlib.sha256(b).hexdigest()


def step(n):
    return json.loads((T54 / f'step-{n:04d}.json').read_text())


def corpus():
    paths = sorted((CACHE / 'saves').glob('*/SAVE*.1-0'))
    shipped = CACHE / SHIPPED
    return ([shipped] if shipped.exists() else []) + paths


def league_file(raw):
    for p in sorted(LEAGUE_DIR.glob('*.DAT')):
        if p.read_bytes()[:3] == raw[:3]:
            return p
    raise SystemExit(f'no league file carries the header {raw[:3].hex()}')


def same_career(a, b, upto):
    """Two states share weeks 1..upto: equal calendars and score bytes for those weeks, and at
    least one played match among them (a week-0 save shares nothing)."""
    if upto < 1:
        return False
    played = False
    for c in range(1, world.CLUBS + 1):
        for w in range(1, upto + 1):
            if a.entry(c, w) != b.entry(c, w) or a.score(c, w) != b.score(c, w):
                return False
            played = played or a.score(c, w) != 0
    return played


def start_order(s, states, rnd):
    """The D7D6 of a same-career save taken after the previous league round, before `rnd`."""
    prev = max([w for w in s.league_rounds() if w < rnd], default=0)
    for o in states:
        if prev <= o.week() < rnd and same_career(s, o, o.week()):
            return o.order(), o
    return None, None


def form_bytes(s):
    o = league.R40
    return [bytes(s.b[o + 46 * c + 0xC:o + 46 * c + 0x14]) for c in range(world.CLUBS)]


def facts(s, states, counters_since_round=False, **variant):
    clubs = s.league_clubs()
    f = {'week': s.week(), 'points_per_win': s.points_per_win(), 'league_clubs': len(clubs),
         'rows_with_matches': sum(1 for c in clubs if s.row(c)['P']), 'errors': []}
    err = f['errors']
    rounds = s.league_rounds()
    for c in clubs:
        if s.row(c) != s.rebuild_row(c):
            err.append(f'table row of club {c}: {s.row(c)} != {s.rebuild_row(c)}')
        cnt, best = s.rebuild_counters(c)
        if rounds and (s.counters(c), s.bests(c)) != (cnt, best):
            err.append(f'counters of club {c}: {s.counters(c)}/{s.bests(c)} != {cnt}/{best}')
    if not rounds:
        # before the season's first league round the form bytes are what the last season left
        # (no writer clears them; F159): record them against the corpus's other saves
        mine = form_bytes(s)
        f['form_bytes_nonzero_clubs'] = sum(1 for x in mine if any(x))
        f['form_bytes_equal_to'] = sorted(o.key for o in states if o is not s and o.week()
                                          and any(any(x) for x in mine) and form_bytes(o) == mine)
    f['last_round'] = rounds[-1] if rounds else None
    f['form_rows'] = {'matching': 0, 'undecided': 0}
    if rounds:
        rnd = rounds[-1]
        order, src = start_order(s, states, rnd)
        f['start_order'] = f'D7D6 of the week-{src.week()} save' if src else "F41's on the table before the round"
        since = rnd if counters_since_round else 1
        for d in sorted({s.division(c) for c in clubs}):
            want = s.rebuild_form_rows(d, rnd, order, counters_since=since, **variant)
            for i, (got, exp) in enumerate(zip(s.form_rows(d), want)):
                if exp is None:
                    f['form_rows']['undecided'] += 1
                elif got == exp:
                    f['form_rows']['matching'] += 1
                else:
                    err.append(f'division {d} row {league.CATEGORIES[i]}: {got} != {exp}')
    order, keys = s.order(), {}
    for blk in range(0, world.CLUBS, 16):
        block = order[blk:blk + 16]
        if not all(c in clubs for c in block):
            continue
        for i, c in enumerate(block):
            if s.position(c) != i + 1:
                err.append(f'position byte of club {c}: {s.position(c)} != {i + 1}')
            if i and s.sort_key(s.row(block[i - 1])) < s.sort_key(s.row(c)):
                err.append(f'D7D6 out of F41 order at {blk + i}')
    return f


def t54_anchor(s):
    """step-0118's table and step-0124's rows from the T54 save."""
    lg, errors, out = s.w.league, [], {}
    ids = {lg.club_name(c): c for c in range(1, world.CLUBS + 1)}
    table = []
    for m in TABLE_ROW.finditer(step(118)['text']):
        cols = [int(x) for x in re.findall(r'\d+', m.group(3))]
        table.append((m.group(2).strip('-').strip(), dict(zip(T54_COLS, cols))))
    block = s.order()[[i for i, c in enumerate(s.order()) if lg.club_name(c) == table[0][0]][0]:][:16]
    out['table_clubs'] = len(table)
    if [lg.club_name(c) for c in block] != [n for n, _ in table]:
        errors.append('T54: the save\'s D7D6 block is not step-0118\'s order')
    for name, cols in table:
        if s.row(ids[name]) != {k: cols[k] for k in league.ROW_FIELDS}:
            errors.append(f'T54: {name} {s.row(ids[name])} != step-0118 {cols}')
    rows = [[m.group(1), m.group(2).strip(), int(m.group(3))] for m in FORM_ROW.finditer(step(124)['text'])]
    d = s.division(ids[table[0][0]])
    got = [[league.CATEGORIES[i], lg.club_name(c), n] for i, (c, n) in enumerate(s.form_rows(d))]
    out['form_rows'] = got
    if got != rows:
        errors.append(f'T54: form rows {got} != step-0124 {rows}')
    return out, errors


def build(mutate=None, **kw):
    saves = corpus()
    if not saves:
        return None, None
    t54_sha = step(131)['restart']['saved_files']['SAVE1.1-0']
    states, keys, raws = [], [], {}
    for path in saves:
        raw = bytearray(path.read_bytes())
        digest = sha(raw)
        lp = league_file(bytes(raw))
        if mutate:
            mutate(raw)
        st = league.State(world.World(bytes(raw), world.League(bytearray(lp.read_bytes()))))
        st.key = str(path.relative_to(CACHE))
        states.append(st)
        keys.append((str(path.relative_to(CACHE)), digest, sha(lp.read_bytes())))
    rec, errors = {'schema': 'league-state/1', 'saves': {}}, []
    for st, (key, digest, lsha) in zip(states, keys):
        f = facts(st, states, **kw)
        errors += [f'{key}: {e}' for e in f.pop('errors')]
        rec['saves'][key] = dict(sha256=digest, league_sha256=lsha, **f)
        if digest == t54_sha:
            rec['t54'], e = t54_anchor(st)
            rec['t54']['save_sha256'] = digest
            errors += e
    rec.setdefault('t54', 'skipped: the T54 save is not in the cache')
    return rec, errors


def mutations():
    def nibbles(raw):                       # every score byte's nibbles swapped
        for o in range(league.R31, league.R31 + 176 * 58):
            raw[o] = ((raw[o] & 0x0F) << 4) | (raw[o] >> 4)

    def three_points(raw):                  # a win worth 3
        raw[league.R50] = 3
    return [('swapped score nibbles', nibbles, {}), ('points per win 3', three_points, {}),
            ('non-strict form row', None, {'strict': False}),
            ('counters reset at the round\'s start', None, {'counters_since_round': True}),
            ('fixture list reversed', None, {'reverse': True}),
            ('away club before home club', None, {'away_first': True})]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--mutation', action='store_true')
    ap.add_argument('--record', action='store_true')
    a = ap.parse_args()
    if not corpus() or not LEAGUE_DIR.exists():
        print('T159 skipped: no 96 saves under .cache (the original is private, rule 14); '
              'the league state verifies on an artifact-equipped checkout')
        return
    rec, errors = build()
    if errors:
        raise SystemExit('T159 FAILED:\n  ' + '\n  '.join(errors[:20]))
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD.name} exists; records are immutable (rule 13)')
        RECORD.write_text(json.dumps(rec, indent=1, ensure_ascii=False) + '\n')
        print(f'wrote {RECORD.relative_to(ROOT)}')
    if a.check:
        if not RECORD.exists():
            raise SystemExit('no record to check against')
        want = json.loads(RECORD.read_text())
        for key, v in want['saves'].items():
            if key not in rec['saves']:
                print(f'  {key}: not in this cache, skipped')
            elif rec['saves'][key] != v:
                raise SystemExit(f'T159 FAILED: {key} differs from the record')
        if isinstance(want.get('t54'), dict) and rec['t54'] != want['t54']:
            raise SystemExit('T159 FAILED: the T54 anchors differ from the record')
        rows = sum(v['form_rows']['matching'] for v in rec['saves'].values())
        und = sum(v['form_rows']['undecided'] for v in rec['saves'].values())
        print(f'T159 ok: {len(rec["saves"])} saves; every league club\'s table row, counters and bests '
              f'rebuilt; {rows} form rows rebuilt ({und} undecided); D7D6 and positions in F41 order; '
              f'the T54 table and form rows reproduced')
    if a.mutation:
        for label, m, kw in mutations():
            _, errs = build(m, **kw)
            if not errs:
                raise SystemExit(f'mutation NOT refused: {label}')
            print(f'mutation refused ({label}): {len(errs)} errors, first: {errs[0]}')


if __name__ == '__main__':
    main()
