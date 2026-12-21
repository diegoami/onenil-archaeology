#!/usr/bin/env python3
"""T403: the draw-site census of the watched week 1 (shipped save, Watch match ON) and its cross-reference (`findings/F398.md`).

    python3 runs/T403/capture.py            the capture (about two hours of Unicorn; takes .cache/capture.lock); private output in .cache/oracle/T403
    python3 runs/T403/check.py --record     write census-r0001.json from that capture (append-only: refuses to overwrite)
    python3 runs/T403/check.py --check      the record (public): the totals equal T160's 176,134, the sites add up to the routines and the windows, the findings' predicted counts hold, the
                                            cross-reference of every drawing routine with the findings and checkers is no weaker than recorded; with the capture in .cache the record is derived again from it

Records hold sites, counts and digests only (rule 14).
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
spec = importlib.util.spec_from_file_location('t403_derive', HERE / 'derive.py')
DERIVE = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = DERIVE
spec.loader.exec_module(DERIVE)
RECORD = HERE / 'census-r0001.json'
CAPTURE = ROOT / '.cache/oracle/T403/week-01.json.gz'
T160 = ROOT / 'runs/T160/chain-r0001.jsonl'
SCHEMA = 'draw-census/1'
RANK = {'unmentioned': 0, 'named': 1, 'covered': 2, 'partial': 3, 'read': 4}
PREDICTIONS = [      # (finding, routine, the draws of the week, {the argument: draws}), from the finding's text
    ('F321', '0AB9:19CA', 255, {16: 255}),        # 255 draws `076D(16)` per call: one call
    ('F321', '0AB9:A34D', 3, {6: 3}),             # three draws `076D(6)` per call: one call
    ('F321', '0AB9:86E9', 1, {2: 1}),             # the match's start: one draw
    ('F325', '0AB9:5083', 5, {2: 5}),             # the coin `0D3F` at `5190`: one draw per call, five calls
]
NO_DRAWS = [('F338', '0AB9:A23C'), ('F329', '0AB9:DD02')]     # read by findings that name draw sites, none reached in week 1


def t160_week1():
    for line in T160.read_text().splitlines():
        row = json.loads(line)
        if row['from'] == 'One-Nil96/SAVE1.1-0':
            return row['weeks'][0]['draws']
    raise ValueError('the shipped save is not a start of the T160 chain')


def census_doc():
    raw = gzip.open(CAPTURE, 'rt').read()
    return json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()


def build():
    doc, digest = census_doc()
    rec = DERIVE.census(doc)
    rec.update(schema=SCHEMA, code_commit=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), capture_sha256=digest,
               save='One-Nil96/SAVE1.1-0', week=doc['week'], watch_match='on', image_sha256=doc['image_sha256'], oracle_draws=doc['info_draws'], t160_draws=t160_week1())
    table = DERIVE.cross(list(rec['routines']))
    rec['cross'] = {r: {'area': v[0], 'class': v[1], 'covers': v[2], 'tasks': v[3]} for r, v in table.items()}
    return rec


def record_problems(rec=None, table=None):
    rec = json.loads(RECORD.read_text()) if rec is None else rec
    problems = []
    if rec['schema'] != SCHEMA:
        problems.append('the schema')
    if rec['draws'] != rec['oracle_draws'] or rec['draws'] != rec['t160_draws'] or rec['t160_draws'] != t160_week1():
        problems.append(f"the total {rec['draws']} is not T160's {t160_week1()} and the oracle's {rec['oracle_draws']}")
    if rec['before_window'] + rec['in_window'] + rec['after_window'] != rec['draws']:
        problems.append('the windows do not add up')
    sites = rec['sites']
    if sum(a for a, b in sites.values()) != rec['in_window'] or sum(b for a, b in sites.values()) != rec['after_window'] + rec['before_window']:
        problems.append('the sites do not add up to the windows')
    if sum(sum(v.values()) for v in rec['site_arguments'].values()) != rec['draws'] or any(sum(rec['site_arguments'][s].values()) != sum(c) for s, c in sites.items()):
        problems.append('the arguments do not add up to the sites')
    routines = rec['routines']
    if sorted(s for v in routines.values() for s in v[2]) != sorted(sites) or any(v[0] + v[1] != sum(sites[s][0] + sites[s][1] for s in v[2]) for v in routines.values()):
        problems.append('the routines do not hold the sites')
    for finding, routine, draws, args in PREDICTIONS:
        got = routines.get(routine)
        arguments = {}
        for s in (got[2] if got else []):
            for k, v in rec['site_arguments'][s].items():
                arguments[int(k)] = arguments.get(int(k), 0) + v
        if not got or got[0] + got[1] != draws or arguments != args:
            problems.append(f'{finding}: {routine} drew {got and got[0] + got[1]} with {arguments}, the finding predicts {draws} with {args}')
    for finding, routine in NO_DRAWS:
        if routine in routines:
            problems.append(f'{finding}: {routine} drew in the week')
    table = DERIVE.cross(list(routines)) if table is None else table
    for r, row in rec['cross'].items():
        now = table[r][1]
        if RANK[now] < RANK[row['class']]:
            problems.append(f"{r}: the cross-reference class is {now}, weaker than the recorded {row['class']}")
        if row['area'] != table[r][0]:
            problems.append(f"{r}: the area is {table[r][0]}, not {row['area']}")
    if set(rec['cross']) != set(routines):
        problems.append('the cross-reference does not cover the routines')
    return problems


def derived_problems():
    """With the capture: the record is derived again from it."""
    fresh, rec = build(), json.loads(RECORD.read_text())
    fresh = json.loads(json.dumps(fresh))
    return [f'{k}: the capture gives another value' for k in fresh if k not in ('code_commit', 'cross') and fresh[k] != rec[k]]


def check():
    problems = record_problems()
    if CAPTURE.exists():
        problems += derived_problems()
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    rec = json.loads(RECORD.read_text())
    gaps = sorted(r for r, v in rec['cross'].items() if v['class'] in ('named', 'unmentioned'))
    print(f"T403 ok: week 1 with Watch on drew {rec['draws']} numbers (T160's count) at {len(rec['sites'])} sites in {len(rec['routines'])} routines ({rec['in_window']} in the match window, {rec['draws'] - rec['in_window']} outside); "
          f"{len(PREDICTIONS)} predicted counts hold; {len(gaps)} routines no finding reads: {' '.join(gaps)}" + ('; derived again from the capture' if CAPTURE.exists() else ''))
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
