#!/usr/bin/env python3
"""T478: weeks of the shipped save with Watch match ON (onenil's Gate G): draws, image digests, the draw sites and what Watch on adds to F426's, the week kinds, the screens and keys (`findings/F473.md`).

    python3 runs/T478/capture.py [--first-week A] [--weeks B]   the capture (about 2-3 hours a watched week; takes .cache/capture.lock); private output in .cache/oracle/T478
    python3 runs/T478/check.py --record --first-week A --weeks B  write census-r<nnnn>.json (the next number) for those weeks from the capture (append-only: never overwrites)
    python3 runs/T478/check.py --check      every record (public): the draws and the image digests of weeks 1-4 are the ones T403 and T407 recorded (F398, F402), the tables add up, the classes of the
                                            cross-reference are no weaker than recorded; with the capture in .cache the record is derived again from it
    python3 runs/T478/check.py --replay     (about 3 hours, takes the lock) plays week 1 again from the shipped save and compares its draws and image digest with the record's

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


T403 = _load('t478_t403_check', ROOT / 'runs/T403/check.py')
T256 = _load('t478_t256_oracle', ROOT / 'runs/T256/oracle.py')
DERIVE = T403.DERIVE
CAPTURES = ROOT / '.cache/oracle/T478'
SCHEMA = 'draw-census-watch1/1'
ONENIL_OFF = {5: (21574, 'd17a7abb'), 6: (21606, '9b14398a'), 7: (20774, 'aa118b45'), 8: (13672, '4c7e4a87'), 9: (21510, 'dc3bb6bd')}      # onenil records/T187/weeks-r0001.json (the main session's message)
REAL_SAVES = {4: '8d326ad4', 5: 'd17a7abb', 6: '9b14398a'}       # T160's chain: the real saves of the same career (interrupted-week-file, league-one-verified, the state after week 6)
RANK = T403.RANK
SKIP = DERIVE.SKIP


def capture(week):
    raw = gzip.open(CAPTURES / f'week-{week:02d}.json.gz', 'rt').read()
    return json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()


def week_record(doc, digest):
    wh = {m[2].get('what') for m in doc['marks'] if m[1] == 'mark'}
    if DERIVE.ENTRY_MARK in wh and DERIVE.RETURN_MARK in wh:
        c = DERIVE.census(doc)
    else:                                   # the human club plays no match this week: no match window, every draw is outside it
        n = len(doc['draw_chain_n'])
        doc = dict(doc, marks=list(doc['marks']) + [[n, 'mark', {'what': DERIVE.ENTRY_MARK}], [n, 'mark', {'what': DERIVE.RETURN_MARK}]])
        c = DERIVE.census(doc)
        c['window'] = None
        c['no_human_match'] = True
    c.update(capture_sha256=digest, image_sha256=doc['image_sha256'], oracle_draws=doc['info_draws'], key_waits=doc['key_waits'], policy=doc['policy'], setting=doc['setting'])
    if doc.get('resumed_at'):       # the week went on from a snapshot (runs/T478/snapshot.py) at these draws
        c['resumed_at'] = doc['resumed_at']
    c['team_selections'] = [{'club': t['club'], 'manager': t['manager'], 'rule': t['rule'], 'choices': [{k: ch[k] for k in ('number', 'outgoing_slot', 'incoming_slot', 'outgoing_player', 'incoming_player')} for ch in t['choices']]}
                            for t in doc['team_selections']]
    return c


def records():
    """The records present, in order: [(path, document)]."""
    return [(p, json.loads(p.read_text())) for p in sorted(HERE.glob('census-r*.json'))]


def watched_before():
    """The draws and the image digests of weeks 1 ... 4 that T403 and T407 recorded (F398, F402)."""
    t403 = json.loads((ROOT / 'runs/T403/census-r0001.json').read_text())
    t407 = json.loads((ROOT / 'runs/T407/census-r0001.json').read_text())
    return {1: (t403['draws'], None, t403['sequence_sha256']), **{int(w): (c['draws'], c['image_sha256'], c['sequence_sha256']) for w, c in t407['weeks'].items()}}


def build(first, last):
    weeks = {}
    for w in range(first, last + 1):
        doc, digest = capture(w)
        c = week_record(doc, digest)
        c['screens'] = {'key_waits': doc['key_waits'], 'actions': dict(sorted(Counter(str(x) for x in doc['actions']).items()))}
        c['seconds'] = doc.get('seconds')
        weeks[str(w)] = c
    routines = sorted({r for c in weeks.values() for r in c['routines']})
    table = DERIVE.cross(routines)
    off = json.loads((ROOT / 'runs/T431/census-r0001.json').read_text())
    versus_off = {}
    for w, c in weeks.items():
        base = set(off['weeks'][w]['sites'])
        versus_off[w] = {'added': sorted(set(c['sites']) - base), 'missing': sorted(base - set(c['sites']))}
    classes = [int(x) for x in T256.data_bytes(0xA26A, 0xA26A + 64)]
    kinds = {}
    for w in weeks:
        kinds.setdefault(str(classes[int(w)]), []).append(int(w))
    repairs = {w: len(c['team_selections']) for w, c in weeks.items() if c['team_selections']}
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'save': 'One-Nil96/SAVE1.1-0', 'watch_match': 'on',
            'first_week': first, 'last_week': last, 'weeks': weeks, 'week_classes': kinds, 'sites_versus_watch_off': versus_off, 'repairs': repairs,
            'cross': {r: {'area': v[0], 'class': v[1], 'covers': v[2], 'tasks': v[3]} for r, v in table.items()}}


def record_problems(rec, path_name='record'):
    problems = []
    weeks = list(range(rec['first_week'], rec['last_week'] + 1))
    if rec['schema'] != SCHEMA or sorted(rec['weeks'], key=int) != [str(w) for w in weeks]:
        return [f'{path_name}: the schema or the weeks']
    before = watched_before()
    for w, c in rec['weeks'].items():
        w = int(w)
        if c['draws'] != c['oracle_draws']:
            problems.append(f'week {w}: {c["draws"]} draws, the oracle says {c["oracle_draws"]}')
        if w in before and (c['draws'], c['sequence_sha256']) != (before[w][0], before[w][2]) or w in before and before[w][1] not in (None, c['image_sha256']):
            problems.append(f'week {w}: {c["draws"]} draws, the draw sequence and the image {c["image_sha256"][:8]} are not the ones T403/T407 recorded')
        if c['setting']['want'] != 1 or c['policy'] != 'first-eligible-remaining-v2':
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
        if sum(c['screens']['actions'].values()) != c['screens']['key_waits'] or c['key_waits'] != c['screens']['key_waits']:
            problems.append(f'week {w}: the screens do not add up')
    if rec['repairs'] != {w: len(c['team_selections']) for w, c in rec['weeks'].items() if c['team_selections']}:
        problems.append('the repairs are not the weeks')
    classes = [int(x) for x in T256.data_bytes(0xA26A, 0xA26A + 64)]
    if rec['week_classes'] != {k: [w for w in weeks if classes[w] == int(k)] for k in sorted({str(classes[w]) for w in weeks})}:
        problems.append('the week classes are not the table DS:A26A')
    routines = sorted({r for c in rec['weeks'].values() for r in c['routines']})
    if sorted(rec['cross']) != routines:
        problems.append('the cross-reference does not cover the routines')
    table = DERIVE.cross(routines)
    for r, row in rec['cross'].items():
        if RANK[table[r][1]] < RANK[row['class']]:
            problems.append(f"{r}: the cross-reference class is {table[r][1]}, weaker than the recorded {row['class']}")
        if row['area'] != table[r][0]:
            problems.append(f"{r}: the area is {table[r][0]}, not {row['area']}")
    off = json.loads((ROOT / 'runs/T431/census-r0001.json').read_text())
    for w, d in rec['sites_versus_watch_off'].items():
        c, base = rec['weeks'][w], set(off['weeks'][w]['sites'])
        if sorted(set(c['sites']) - base) != d['added'] or sorted(base - set(c['sites'])) != d['missing']:
            problems.append(f'week {w}: the sites against the Watch-off run (F426) are not the record')
    return problems


def derived_problems(path, rec):
    """The record derived again from the capture in .cache (when it holds the weeks)."""
    if not all((CAPTURES / f'week-{w:02d}.json.gz').exists() for w in range(rec['first_week'], rec['last_week'] + 1)):
        return []
    fresh = json.loads(json.dumps(build(rec['first_week'], rec['last_week'])))
    return [f'{path.name}: {k}: the capture gives another value' for k in fresh if k not in ('code_commit', 'cross') and fresh[k] != rec[k] and k != 'weeks'] + \
           [f'{path.name}: week {w}: the capture gives another value' for w in fresh['weeks'] if {k: v for k, v in fresh['weeks'][w].items() if k != 'seconds'} != {k: v for k, v in rec['weeks'][w].items() if k != 'seconds'}]


def check():
    found = records()
    problems = [] if found else ['no record']
    last = 0
    for path, rec in found:
        problems += record_problems(rec, path.name) + derived_problems(path, rec)
        if rec['first_week'] != last + 1:
            problems.append(f'{path.name}: the weeks do not follow the record before')
        last = rec['last_week']
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    draws = ' / '.join(f"{c['draws']:,}" for _, rec in found for c in rec['weeks'].values())
    print(f'T478 ok: Watch on, {len(found)} record(s), weeks 1-{last}: draws per week {draws}; weeks 1-4 are the draws and digests of T403 and T407')
    return 0


def replay():
    """Plays week 1 again from the shipped save with Watch on and compares its draws and image digest with the first record (about 3 hours; takes the capture lock)."""
    import fcntl
    sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
    import configuration as cfg
    import oracle
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    rec = records()[0][1]['weeks']['1']
    o = oracle.Oracle((ROOT / '.cache/One-Nil96/SAVE1.1-0').read_bytes(), team_policy='first-eligible-remaining-v2')
    cfg.set_watch(o, 1)
    img, info = o.week()
    problems = [] if (info['draws'], info['image_sha256']) == (rec['oracle_draws'], rec['image_sha256']) else [f"week 1 again: {info['draws']} draws, image {info['image_sha256'][:8]}; the record {rec['draws']}, {rec['image_sha256'][:8]}"]
    print('replay', 'ok: week 1 gives the recorded draws and image digest' if not problems else problems)
    return 1 if problems else 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    p.add_argument('--replay', action='store_true')
    p.add_argument('--first-week', type=int)
    p.add_argument('--weeks', type=int)
    a = p.parse_args()
    if a.replay:
        return replay()
    if a.record:
        n = len(records()) + 1
        target = HERE / f'census-r{n:04d}.json'
        if target.exists():
            print(f'{target.name} exists: records are never overwritten (rule 13)')
            return 1
        target.write_text(json.dumps(build(a.first_week, a.weeks), separators=(',', ':')) + '\n')
        print('wrote', target.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
