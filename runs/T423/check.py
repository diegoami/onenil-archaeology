#!/usr/bin/env python3
"""T423: weeks 1-9 of the shipped save with Watch match OFF: draws, image digests, the draw sites, the week-8 difference and the cross-reference (`findings/F418.md`).

    python3 runs/T423/capture.py            the capture (about 40 s a week; takes .cache/capture.lock); private output in .cache/oracle/T423
    python3 runs/T423/check.py --record     write census-r0001.json from it (append-only: refuses to overwrite)
    python3 runs/T423/check.py --check      the record (public): the draws and the image digests of weeks 5-9 are onenil's Gate A oracle records (`records/T187/weeks-r0001.json`, pinned at archaeology
                                            0b8565b1, given by the main session), weeks 4-6 are the real saves T160's chain holds (8d326ad4, d17a7abb, 9b14398a), the tables add up, the week-8 table is the one
                                            the weeks give, the classes of the cross-reference are no weaker than recorded; with the capture in .cache the record is derived again from it

Records hold sites, counts, digests and decoded values only (rule 14). The method is T403's (`runs/T403/derive.py`).
"""
import argparse
import gzip
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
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


T403 = _load('t423_t403_check', ROOT / 'runs/T403/check.py')
DERIVE = T403.DERIVE
RECORD = HERE / 'census-r0001.json'
CAPTURES = ROOT / '.cache/oracle/T423'
SCHEMA = 'draw-census-watch0/1'
WEEKS = tuple(range(1, 10))
ONENIL = {5: (21574, 'd17a7abb'), 6: (21606, '9b14398a'), 7: (20774, 'aa118b45'), 8: (13672, '4c7e4a87'), 9: (21510, 'dc3bb6bd')}      # onenil records/T187/weeks-r0001.json (the main session's message)
REAL_SAVES = {4: '8d326ad4', 5: 'd17a7abb', 6: '9b14398a'}       # T160's chain: the real saves of the same career (interrupted-week-file, league-one-verified, the state after week 6)
RANK = T403.RANK
SKIP = DERIVE.SKIP


def capture(week):
    raw = gzip.open(CAPTURES / f'week-{week:02d}.json.gz', 'rt').read()
    return json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()


def week_record(doc, digest):
    c = DERIVE.census(doc)
    c.update(capture_sha256=digest, image_sha256=doc['image_sha256'], oracle_draws=doc['info_draws'], key_waits=doc['key_waits'], policy=doc['policy'], setting=doc['setting'])
    c['team_selections'] = [{'club': t['club'], 'manager': t['manager'], 'rule': t['rule'], 'choices': [{k: ch[k] for k in ('number', 'outgoing_slot', 'incoming_slot', 'outgoing_player', 'incoming_player')} for ch in t['choices']]}
                            for t in doc['team_selections']]
    return c


def build():
    weeks = {}
    for w in WEEKS:
        doc, digest = capture(w)
        weeks[str(w)] = week_record(doc, digest)
    routines = sorted({r for c in weeks.values() for r in c['routines']})
    table = DERIVE.cross(routines)
    # the week-8 difference: the routines whose draws in week 8 differ from the mean of weeks 5, 6, 7 and 9 by more than 100
    diff = {}
    for r in routines:
        row = {w: sum(weeks[w]['routines'].get(r, [0, 0])[:2]) for w in '56789'}
        other = sum(row[w] for w in '5679') / 4
        if abs(row['8'] - other) > 100:
            diff[r] = row
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'save': 'One-Nil96/SAVE1.1-0', 'watch_match': 'off',
            'onenil_gate_a': {str(k): list(v) for k, v in ONENIL.items()}, 'weeks': weeks, 'week8_difference': diff,
            'cross': {r: {'area': v[0], 'class': v[1], 'covers': v[2], 'tasks': v[3]} for r, v in table.items()}}


def record_problems(rec=None, table=None):
    rec = json.loads(RECORD.read_text()) if rec is None else rec
    problems = []
    if rec['schema'] != SCHEMA or sorted(rec['weeks'], key=int) != [str(w) for w in WEEKS]:
        return ['the schema or the weeks']
    for w, c in rec['weeks'].items():
        w = int(w)
        if c['draws'] != c['oracle_draws']:
            problems.append(f'week {w}: {c["draws"]} draws, the oracle says {c["oracle_draws"]}')
        if w in ONENIL and (c['draws'] != ONENIL[w][0] or not c['image_sha256'].startswith(ONENIL[w][1])):
            problems.append(f'week {w}: {c["draws"]} draws and the image {c["image_sha256"][:8]}, onenil has {ONENIL[w]}')
        if w in REAL_SAVES and not c['image_sha256'].startswith(REAL_SAVES[w]):
            problems.append(f'week {w}: the image {c["image_sha256"][:8]} is not the real save {REAL_SAVES[w]}')
        if c['setting']['want'] != 0 or c['policy'] != 'first-eligible-remaining-v2':
            problems.append(f'week {w}: the setting or the policy')
        if c['before_window'] + c['in_window'] + c['after_window'] != c['draws']:
            problems.append(f'week {w}: the windows do not add up')
        sites = c['sites']
        if sum(a for a, b in sites.values()) != c['in_window'] or sum(b for a, b in sites.values()) != c['after_window'] + c['before_window']:
            problems.append(f'week {w}: the sites do not add up to the windows')
        if any(sum(c['site_arguments'][s].values()) != sum(v) for s, v in sites.items()):
            problems.append(f'week {w}: the arguments do not add up to the sites')
        if sorted(s for v in c['routines'].values() for s in v[2]) != sorted(sites) or any(v[0] + v[1] != sum(sites[s][0] + sites[s][1] for s in v[2]) for v in c['routines'].values()):
            problems.append(f'week {w}: the routines do not hold the sites')
    if [len(rec['weeks'][str(w)]['team_selections']) for w in WEEKS] != [0, 0, 0, 0, 0, 0, 1, 0, 0]:
        problems.append('the team repairs are not one, in week 7')
    routines = sorted({r for c in rec['weeks'].values() for r in c['routines']})
    for r, row in rec['week8_difference'].items():
        if row != {w: sum(rec['weeks'][w]['routines'].get(r, [0, 0])[:2]) for w in '56789'}:
            problems.append(f'{r}: the week-8 row is not the weeks')
    if sorted(rec['cross']) != routines:
        problems.append('the cross-reference does not cover the routines')
    table = DERIVE.cross(routines) if table is None else table
    for r, row in rec['cross'].items():
        if RANK[table[r][1]] < RANK[row['class']]:
            problems.append(f"{r}: the cross-reference class is {table[r][1]}, weaker than the recorded {row['class']}")
        if row['area'] != table[r][0]:
            problems.append(f"{r}: the area is {table[r][0]}, not {row['area']}")
    return problems


def derived_problems():
    fresh, rec = json.loads(json.dumps(build())), json.loads(RECORD.read_text())
    return [f'{k}: the capture gives another value' for k in fresh if k not in ('code_commit', 'cross') and fresh[k] != rec[k]]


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
    print('T423 ok: Watch off, draws per week ' + ' / '.join(f"{rec['weeks'][str(w)]['draws']:,}" for w in WEEKS) + "; weeks 5-9 are onenil's records (draws and image digests), weeks 4-6 the real saves; "
          f"{len(rec['cross'])} drawing routines, {len(gaps)} no finding reads: {' '.join(gaps)}")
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
