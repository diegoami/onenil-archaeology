#!/usr/bin/env python3
"""T407: the draw-site census of weeks 1-4 of the shipped save with Watch match ON (T160's 176,134 / 187,221 / 183,207 / 188,948 draws), the sites weeks 2-4 add, and the cross-reference (`findings/F402.md`).

    python3 runs/T403/capture.py --weeks 4     the capture (about 7 hours of Unicorn; takes .cache/capture.lock); private output .cache/oracle/T403/week-NN.json.gz
    python3 runs/T407/check.py --record        write census-r0001.json from the captures (append-only: refuses to overwrite)
    python3 runs/T407/check.py --check         the record (public): each week's total equals T160's, each week's tables add up, the sites and routines of every week are in the record, the new sites are those of
                                               weeks 2-4 not in week 1, the classes of the cross-reference are no weaker than recorded (a merge may only strengthen them); with the captures in
                                               .cache the record is derived again from them

Records hold sites, counts and digests only (rule 14). The method is T403's (`runs/T403/derive.py`).
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
import subprocess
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


T403 = _load('t407_t403_check', ROOT / 'runs/T403/check.py')
DERIVE = T403.DERIVE
RECORD = HERE / 'census-r0001.json'
CAPTURES = ROOT / '.cache/oracle/T403'
SCHEMA = 'draw-census-weeks/1'
WEEKS = (1, 2, 3, 4)
RANK = T403.RANK


def t160_weeks():
    for line in T403.T160.read_text().splitlines():
        row = json.loads(line)
        if row['from'] == 'One-Nil96/SAVE1.1-0':
            return {w['week']: w['draws'] for w in row['weeks']}
    raise ValueError('the shipped save is not a start of the T160 chain')


def capture(week):
    raw = gzip.open(CAPTURES / f'week-{week:02d}.json.gz', 'rt').read()
    return json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()


def build():
    weeks = {}
    for week in WEEKS:
        doc, digest = capture(week)
        c = DERIVE.census(doc)
        c.update(capture_sha256=digest, image_sha256=doc['image_sha256'], oracle_draws=doc['info_draws'])
        weeks[str(week)] = c
    first = set(weeks['1']['sites'])
    new = {w: sorted(set(weeks[w]['sites']) - first) for w in weeks if w != '1'}
    routines = sorted({r for c in weeks.values() for r in c['routines']})
    table = DERIVE.cross(routines)
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'save': 'One-Nil96/SAVE1.1-0', 'watch_match': 'on',
            't160_draws': {str(k): v for k, v in t160_weeks().items()}, 'weeks': weeks, 'new_sites_after_week_1': new,
            'cross': {r: {'area': v[0], 'class': v[1], 'covers': v[2], 'tasks': v[3]} for r, v in table.items()}}


def week_problems(w, c):
    problems = []
    if c['draws'] != c['oracle_draws'] or c['draws'] != t160_weeks()[int(w)]:
        problems.append(f"week {w}: {c['draws']} draws, T160's {t160_weeks()[int(w)]}, the oracle's {c['oracle_draws']}")
    if c['before_window'] + c['in_window'] + c['after_window'] != c['draws']:
        problems.append(f'week {w}: the windows do not add up')
    sites = c['sites']
    if sum(a for a, b in sites.values()) != c['in_window'] or sum(b for a, b in sites.values()) != c['after_window'] + c['before_window']:
        problems.append(f'week {w}: the sites do not add up to the windows')
    if any(sum(c['site_arguments'][s].values()) != sum(v) for s, v in sites.items()):
        problems.append(f'week {w}: the arguments do not add up to the sites')
    if sorted(s for v in c['routines'].values() for s in v[2]) != sorted(sites) or any(v[0] + v[1] != sum(sites[s][0] + sites[s][1] for s in v[2]) for v in c['routines'].values()):
        problems.append(f'week {w}: the routines do not hold the sites')
    return problems


def record_problems(rec=None, table=None):
    rec = json.loads(RECORD.read_text()) if rec is None else rec
    problems = []
    if rec['schema'] != SCHEMA or sorted(rec['weeks']) != [str(w) for w in WEEKS]:
        problems.append('the schema or the weeks')
        return problems
    for w, c in rec['weeks'].items():
        problems += week_problems(w, c)
    first = set(rec['weeks']['1']['sites'])
    for w, new in rec['new_sites_after_week_1'].items():
        if new != sorted(set(rec['weeks'][w]['sites']) - first):
            problems.append(f'week {w}: the new sites are not those the week adds to week 1')
    routines = sorted({r for c in rec['weeks'].values() for r in c['routines']})
    if sorted(rec['cross']) != routines:
        problems.append('the cross-reference does not cover the routines')
    table = DERIVE.cross(routines) if table is None else table
    for r, row in rec['cross'].items():
        if RANK[table[r][1]] < RANK[row['class']]:
            problems.append(f"{r}: the cross-reference class is {table[r][1]}, weaker than the recorded {row['class']}")
        if row['area'] != table[r][0]:
            problems.append(f"{r}: the area is {table[r][0]}, not {row['area']}")
    # the findings' predicted counts of week 1 (T403) stay true in the first week
    week1 = rec['weeks']['1']['routines']
    for finding, routine, draws, args in T403.PREDICTIONS:
        if routine not in week1 or week1[routine][0] + week1[routine][1] != draws:
            problems.append(f'{finding}: {routine} does not draw {draws} times in week 1')
    return problems


def derived_problems():
    fresh, rec = json.loads(json.dumps(build())), json.loads(RECORD.read_text())
    out = [f'{k}: the captures give another value' for k in fresh if k not in ('code_commit', 'cross') and fresh[k] != rec[k]]
    return out


def check():
    problems = record_problems()
    if all((CAPTURES / f'week-{w:02d}.json.gz').exists() for w in WEEKS):
        problems += derived_problems()
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    rec = json.loads(RECORD.read_text())
    gaps = sorted(r for r, v in rec['cross'].items() if v['class'] in ('named', 'unmentioned'))
    news = {w: len(v) for w, v in rec['new_sites_after_week_1'].items()}
    print('T407 ok: draws per week ' + ' / '.join(f"{rec['weeks'][str(w)]['draws']:,}" for w in WEEKS) + f" (T160's); new sites after week 1 {news}; {len(rec['cross'])} drawing routines; "
          f"{len(gaps)} no finding reads: {' '.join(gaps)}")
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
