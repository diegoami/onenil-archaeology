#!/usr/bin/env python3
"""T572: T262's and T263's cup round lists run again with the match line `1B55:167D`, the second-leg line `1B55:18BB` and the title `1B55:12B1` as machine code (their oracles stubbed them), the corrected
row rule (`model.py`), the rows of the committed records that change, and the committed screens of two-legged and single-leg cup pages.

    python3 runs/T572/check.py --check       the listing pins of T262, T263 and T544; the rule against the machine code on named, random and full-column pages (every event, and for `1B31` the calendar
                                             afterwards); the rows against T262's and T263's records; every committed cup screen of T219 drawn by the machine code on a calendar read from it; the record
    python3 runs/T572/check.py --record      write rows-r0001.json (append-only: refuses to overwrite)

The listings are the committed ones (static/1-0-exe); T262's, T263's, T219's and T544's code and records are imported and left as they are.
"""
import argparse
import importlib.util
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('t572_oracle', HERE / 'oracle.py')
_load('t572_t544_model', ROOT / 'runs/T544/model.py')          # the model reads these two from `sys.modules`
_load('t572_t219_check', ROOT / 'runs/T219/check.py')
MODEL = _load('t572_model', HERE / 'model.py')
A = _load('t572_t262_check', ROOT / 'runs/T262/check.py')
B = _load('t572_t263_check', ROOT / 'runs/T263/check.py')
C = _load('t572_t544_check', ROOT / 'runs/T544/check.py')
S = MODEL.T219
RECORD = HERE / 'rows-r0001.json'
T257 = ORACLE.T257
CLUBS = ORACLE.CLUBS
CASES_A, CASES_B = [(11, 110)], [(12, 90)]          # (seed, pages) of the random calls of `15E2` / `1615` and of `1B31`
LEG_WEEKS = (12, 0x16, 0x21, 0x2B, 0x35)            # the weeks of the second legs


def listing_problems():
    """The routines the pages run are pinned by T262, T263 and T544 (digests and, for T544's, every instruction)."""
    return A.listing_problems() + B.listing_problems() + C.listing_problems()


# ---------------------------------------------------------------- the world of a page: calendar, scores, names

def world(calendar, seed):
    """(calendar, scores, names): the page's calendar with second-leg entries for some of the clubs, random scores of every club and week and random names."""
    rng = random.Random(seed)
    calendar = dict(calendar)
    for (club, week), entry in list(calendar.items()):
        for leg in LEG_WEEKS:
            if club >= 1 and week in (8, 10, 0x14, 0x1B, 0x27, 0x30) and leg > week and (club, leg) not in calendar and rng.random() < 0.4:
                calendar[(club, leg)] = (entry[0], entry[1], rng.choice([0, 0x10, 0x20, 0x80, 0xF0]))
    scores = {(c, w): rng.choice([0x00, 0x11, 0x21, 0x12, 0x33, 0x09, 0x90, 0xFF, 0x0F, rng.randrange(256)]) for c in range(1, CLUBS + 1) for w in range(1, 59)}
    names = {c: bytes(rng.randrange(33, 127) for _ in range(rng.randrange(0, 16))) for c in range(1, CLUBS + 1)}
    return calendar, scores, names


def build_state(calendar, scores, names):
    """The same world as a model state (T544's shape)."""
    cal = bytearray(0x10000)
    for (club, week), entry in calendar.items():
        if club >= 1:
            at = T257.CAL_OFF + 174 * (club - 1) + 3 * (week - 1)
            cal[at:at + 3] = bytes(entry)
    score = bytearray(0x10000)
    score[ORACLE.SCORE_OFF:ORACLE.SCORE_OFF + CLUBS * 58] = ORACLE.score_bytes(scores)
    name = bytearray(0x10000)
    name[ORACLE.NAME_OFF:ORACLE.NAME_OFF + CLUBS * 16] = ORACLE.name_bytes(names)
    return {'ds': bytes(ORACLE.initial_data()), 'regions': {'cal': cal, 'score': score, 'names': name, 'buf': bytearray(0x10000)},
            'segments': {'cal': T257.CAL_SEG, 'score': ORACLE.SCORE_SEG, 'names': ORACLE.NAME_SEG, 'buf': 0x8000}, 'cal_off': T257.CAL_OFF}


# ---------------------------------------------------------------- the pages: ('a' | 'b', args, order, calendar, keys, extra) with extra the state of `1B31`

def from_a(which, args, order, calendar, keys):
    return (which, tuple(args), list(order), calendar, list(keys), {})


def from_b(kind, flag, order, calendar, keys, state):
    return ('c', (kind, flag), list(order), calendar, list(keys), state)


def full_pages():
    """Round lists and boxes with 7 to 18 two-leg ties, and 15 to 34 single ties: where the column switches and where the rows are drawn over."""
    order = list(range(1, CLUBS + 1))
    pages = []
    for ties in (1, 7, 8, 9, 16, 17, 18):
        clubs = range(1, ties + 1)
        pages.append(from_a('b', (8, 0), order, {(c, 10): (8, 100 + c, 1) for c in clubs}, []))
        pages.append(from_b(8, 0, order, {(c, 0x14): (8, 100 + c, 1) for c in clubs}, [], dict(week=0x0C, flag_02d6=0, groups=[])))
    for ties in (15, 16, 17, 33, 34):
        pages.append(from_a('a', (8, 3, 0), order, {(c, 8): (3, 100 + c, 1) for c in range(1, ties + 1)}, []))
    return pages


NAMED = [('a:' + n, from_a(w, a, o, c, k)) for n, w, a, o, c, k in A.NAMED] + [('b:' + row[0], from_b(*row[1:])) for row in B.NAMED + B.EXTRA]


def random_pages():
    pages = []
    for seed, count in CASES_A:
        rng = random.Random(seed)
        pages += [from_a(*A.random_case(rng)) for _ in range(count)]
    for seed, count in CASES_B:
        rng = random.Random(seed)
        pages += [from_b(*B.random_case(rng)) for _ in range(count)]
    return pages


def all_pages():
    return [p for _, p in NAMED] + full_pages() + random_pages()


RUNNERS = {}
CACHE = {}


def runner(which):
    if which not in RUNNERS:
        RUNNERS[which] = ORACLE.Second() if which == 'c' else ORACLE.First()
    return RUNNERS[which]


def machine_run(page, cal, scores, names):
    which, args, order, _, keys, extra = page
    m = runner('c' if which == 'c' else 'a')
    m.load(scores, names)
    if which == 'c':
        return m.second_page(*args, order, cal, keys, **extra)
    return m.first_page_a(*args, order, cal, keys) if which == 'a' else m.first_page_b(*args, order, cal, keys)


def machine(number, page):
    """The page's events (and the calendar afterwards for `1B31`), cached by the page's number in the list."""
    key = (number, repr(page))
    if key not in CACHE:
        cal, scores, names = world(page[3], number)
        CACHE[key] = (machine_run(page, cal, scores, names), cal, scores, names)
    return CACHE[key]


def rule(model, page, cal, scores, names):
    which, args, order, _, keys, extra = page
    state = build_state(cal, scores, names)
    if which == 'c':
        events, after = model.second_page(state, *args, order, cal, extra['week'], extra['flag_02d6'], (list(extra['groups']) + [0] * 8)[:8], keys)
        return events, B.calendar_bytes(after)
    return model.first_page(state, which, args, order, cal, keys), None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on every page: the events (and the calendar afterwards)."""
    problems = []
    for number, page in enumerate(all_pages() if cases is None else cases):
        got, cal, scores, names = machine(number, page)
        try:
            events, after = rule(model, page, cal, scores, names)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'page {number} {page[0]}{page[1]}: the rule fails with {e!r}')
            continue
        if 'error' in got or got['events'] != events:
            first = next((i for i, (x, y) in enumerate(zip(got.get('events', []), events)) if x != y), min(len(got.get('events', [])), len(events)))
            problems.append(f'page {number} {page[0]}{page[1]}: the machine code and the rule differ at the event {first}: {got.get("events", got)[first:first + 2]} {events[first:first + 2]}')
        elif page[0] == 'c' and got['calendar'] != after:
            problems.append(f'page {number} {page[0]}{page[1]}: the calendar afterwards differs')
    return problems


# ---------------------------------------------------------------- the rows: the machine code with the real routines against T262's and T263's records

def rows_of(events):
    """[club, week, row, column] of the match lines."""
    return [list(e[1:]) for e in events if e[0] == 'line']


def changed_rows():
    """{claim: [[club, week, row then, row now], ...]} for the records' cases whose match lines move when the real second-leg line runs."""
    out = {}
    records = [('a:', json.loads(A.RECORD.read_text())['cases']), ('b:', json.loads(B.RECORD.read_text())['cases'])]
    by_name = dict(NAMED)
    for prefix, cases in records:
        for row in cases:
            page = by_name[prefix + row['claim']]
            now = rows_of(machine_run(page, *world(page[3], 0))['events'])
            then = rows_of(row['events'])
            moved = [[n[0], n[1], t[2], n[2]] for t, n in zip(then, now) if t[2] != n[2]]
            other = [r[:2] + r[3:] for r in now] != [r[:2] + r[3:] for r in then]          # the ties, their weeks or their columns
            if moved or other:
                out[prefix + row['claim']] = {'ties': len(now), 'moved': moved, 'other than the row differs': other}
    return out


# ---------------------------------------------------------------- the committed screens

def canvas(events):
    """The text screen the printers draw (25 rows of 80 cells)."""
    cv = S.Canvas()
    for e in events:
        if e[0] == 'put':
            _, proc, _, text, row, column = e
            chars = text.decode('cp437').replace('\xfb', '√')
            if proc in ('232A:030C', '232A:0283'):
                cv.right(row, column, chars)
            else:
                cv.left(row, column, chars)
    return cv.lines()


def add_tie(calendar, scores, names, ids, entry, week, leg, kind):
    """The calendar entries, scores and names of one tie read from a screen (its two clubs get the next two numbers)."""
    home, away = next(ids), next(ids)
    names[home], names[away] = entry['home'].encode('cp437'), entry['away'].encode('cp437')
    state = {home: 1, away: 0}                                  # the venue nibbles: home, away
    first = entry['leg1'] if leg else entry['goals']
    second = entry['leg2'] if leg else None
    high = {home: 2 if first else 1, away: 2 if first else 1}
    marks = {side for side in entry['ticks']}
    if not second:
        for club, side in ((home, 'home'), (away, 'away')):
            if side in marks:
                high[club] = 8
    calendar[(home, week)] = (kind, away, high[home] << 4 | state[home])
    calendar[(away, week)] = (kind, home, high[away] << 4 | state[away])
    if first:
        scores[(home, week)] = first[0] | first[1] << 4
    if leg:
        for club, other, side in ((home, away, 'home'), (away, home, 'away')):
            nibble = 8 if second and side in marks else 2 if second else 1
            calendar[(club, leg)] = (kind, other, nibble << 4 | (0 if club == home else 1))
        if second:
            scores[(away, leg)] = second[0] | second[1] << 4
            scores[(home, leg)] = second[1] | second[0] << 4


def screen_entries(lines, kind, flagged):
    """The ties of a round-list screen, column by column."""
    out = []
    for col in (19, 59):
        r = 6
        while r <= 21 and (e := S.parse_match(lines[r - 1], col)):
            if flagged:
                if not S.parse_legs(lines[r], col, e):
                    break
                r += 1
            out.append(e)
            r += 1
    return out


def screen_page(text):
    """The page call and world that show the screen: (page, calendar, scores, names, columns compared, rows of the match lines on the screen, two-legged)."""
    lines = [ln.rstrip() for ln in text.split('\n')]
    lines += [''] * (25 - len(lines))
    calendar, scores, names, ids = {}, {}, {}, iter(range(1, CLUBS + 1))
    order = list(range(1, CLUBS + 1))
    found = S.explain(text)
    if found:
        kind, _, weeks = found
        game_week, entries, _ = weeks[0]
        for (week, leg, _, _), es in zip(S.blocks(kind, game_week), entries):
            for e in es:
                add_tie(calendar, scores, names, ids, e, week, leg, kind)
        page = ('c', (kind, 1), order, calendar, [1], dict(week=game_week, flag_02d6=0, groups=[]))
        width = 40 if kind == 6 else 80              # the European Cup's group lists (column 59) are not rebuilt
        two = any(flag for es, (_, flag, _, _) in zip(entries, S.blocks(kind, game_week)) if es)
        return page, calendar, scores, names, width, two
    kind, _, weeks, flagged = S.explain_round1(text)
    entries = screen_entries(lines, kind, flagged)
    week, leg = (10, 12) if flagged else ({3: 8, 4: 0x17}[kind], 0)
    for e in entries:
        add_tie(calendar, scores, names, ids, e, week, leg, kind)
    page = ('b', (kind, 0), order, calendar, [], {}) if flagged else ('a', (week, kind, 0), order, calendar, [], {})
    return page, calendar, scores, names, 80, flagged


def match_rows(lines):
    """(row, column) of the `v` of the match lines of a round list: the columns 20 and 60 (the second-leg lines' `v` are elsewhere)."""
    return [(r, c) for r, ln in enumerate(lines[:24], 1) for c in (20, 60) if ln[c - 1:c] == 'v']


FULL = [(r, c) for r in range(6, 21, 2) for c in (20, 60)]          # a round list of 16 two-legged ties: 8 to a column, two rows each


def old_rows(page):
    """The rows of the match lines T262's or T263's own model gives for the page."""
    which, args, order, calendar, keys, extra = page
    if which == 'c':
        events, _ = B.MODEL.second_page(*args, order, calendar, extra['week'], extra['flag_02d6'], [0] * 8, keys)
    else:
        events = (A.MODEL.first_page_a if which == 'a' else A.MODEL.first_page_b)(*args, order, calendar, keys)
    return [[e[3], e[4]] for e in events if e[0] == 'line']


def screen_comparison(screens=None):
    """The committed cup screens of T219 against the machine code run on the calendar each screen shows: the counts and the screens that differ."""
    counts = {'screens': 0, 'two-legged': 0, 'ties': 0, 'two-legged ties': 0, 'two-legged ties T262/T263 place elsewhere': 0, 'full two-legged round lists': 0}
    bad = []
    for text, record in (S.corpus_screens() if screens is None else screens):
        page, calendar, scores, names, width, two = screen_page(text)
        got = machine_run(page, calendar, scores, names)
        drawn = canvas(got.get('events', []))
        want = [ln.rstrip() for ln in text.split('\n')]
        want += [''] * (25 - len(want))
        if 'error' in got or [ln[:width].rstrip() for ln in drawn[:24]] != [ln[:width].rstrip() for ln in want[:24]]:
            bad.append(record)
            continue
        counts['screens'] += 1
        lines = [e for e in got['events'] if e[0] == 'line']
        counts['ties'] += len(lines)
        if two:
            counts['two-legged'] += 1
            old = old_rows(page)
            legged = {(e[1], e[2]) for e in got['events'] if e[0] == 'second'}
            counts['two-legged ties'] += len(legged)
            counts['two-legged ties T262/T263 place elsewhere'] += sum(1 for n, o in zip(lines, old) if (n[1], n[2]) in legged and n[3] != o[0])
            if page[0] == 'b' and len(lines) == 16:
                counts['full two-legged round lists'] += match_rows(want) == FULL
    return counts, bad


# ---------------------------------------------------------------- the record

def build_record():
    cases = []
    for name, page in NAMED:
        cal, scores, names = world(page[3], 0)
        events = machine_run(page, cal, scores, names)['events']
        cases.append({'claim': name, 'rows': [[e[0]] + list(e[1:]) for e in events if e[0] in ('line', 'second')],
                      'second-leg lines drawn on': [e[4] for e in events if e[0] == 'put' and e[3] == b'1st leg:  v']})
    counts, bad = screen_comparison()
    return {'task': 'T572', 'what': 'the match lines and the second-leg lines of T262\'s and T263\'s named pages with 167D and 18BB run; the rows that changed; the committed screens',
            'cases': cases, 'changed against the records of T262 and T263': changed_rows(), 'screens': counts, 'screens not drawn': bad}


def record_problems(record=None, built=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record() if built is None else built))
    return [f'the record differs in {key}' for key in sorted(set(want) | set(record)) if want.get(key) != record.get(key)]


def screen_problems(screens=None, model=MODEL):
    """The screens the machine code does not draw as committed, and those where the rule differs from the machine code."""
    screens = S.corpus_screens() if screens is None else screens
    problems = [f'the machine code does not draw {r}' for r in screen_comparison(screens)[1]]
    for text, record in screens:
        page, calendar, scores, names, _, _ = screen_page(text)
        if machine_run(page, calendar, scores, names)['events'] != rule(model, page, calendar, scores, names)[0]:
            problems.append(f'the rule differs from the machine code on the page of {record}')
    return problems


def check():
    problems = listing_problems() + comparison_problems() + screen_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    counts = json.loads(RECORD.read_text())['screens']
    print(f'T572 ok: {len(all_pages())} pages against the machine code; {counts}')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
