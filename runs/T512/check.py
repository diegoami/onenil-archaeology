#!/usr/bin/env python3
"""T512: the differential oracle on the saves of the owner's cache: the first four weeks played from each, Watch match off (F507).

    python3 runs/T512/capture.py SAVE [SAVE ...]       the capture (takes .cache/capture.lock); private output in .cache/oracle/T512/<save>/
    python3 runs/T512/check.py --record SAVE [...]     write census-<save>-r0001.json from the capture (append-only: refuses to overwrite)
    python3 runs/T512/check.py --check                 the records (public): the schema, the draws and the windows add up, the setting and the policy, the weeks follow each other, the classes are the table
                                                       DS:A26A's, the new sites are those T431's weeks 1-56 do not hold; with the capture in .cache the records are derived again from it; with the saves in
                                                       .cache/saves the first week of one save is played again (takes the lock) and must give the recorded draws and image digest, byte for byte
    python3 runs/T512/check.py --resume                print the command that continues the run (the saves with no record)

Records hold sites, counts, digests and decoded values only (rule 14). The method is T423's and T431's (`runs/T403/derive.py`).
"""
import argparse
import fcntl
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


T431 = _load('t512_t431_check', ROOT / 'runs/T431/check.py')
T256 = T431.T256
DERIVE = T431.DERIVE
CAPTURES = ROOT / '.cache/oracle/T512'
SCHEMA = 'draw-census-saves-watch0/1'
POLICY = 'first-eligible-remaining-v2'
SAVES = ['cup-winner', 'interrupted-week-file', 'league-four-reloaded', 'league-one-verified', 'league10', 'league12-cup-qf', 'league16', 'league24', 'league8', 'new-season', 'post-league30',
         'post-league30-t115', 'post-league30-t116', 'post-purchase-t126', 'pre-league28']
WEEKS = 4
REPLAY = ('interrupted-week-file', 1)          # the save and the week the check plays again (the shipped chain's week 4: T431's week 5)


def record_path(save, run=1):
    return HERE / f'census-{save}-r{run:04d}.json'


def classes():
    return [int(x) for x in T256.data_bytes(0xA26A, 0xA26A + 64)]


def t431_sites():
    rec = json.loads((ROOT / 'runs/T431/census-r0001.json').read_text())
    return {s for c in rec['weeks'].values() for s in c['sites']}


def capture(save, k):
    raw = gzip.open(CAPTURES / save / f'week-{k:02d}.json.gz', 'rt').read()
    return json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()


def build(save):
    known = t431_sites()
    table = classes()
    weeks = {}
    stopped = None
    for k in range(1, WEEKS + 1):
        if not (CAPTURES / save / f'week-{k:02d}.json.gz').exists():
            break
        doc, digest = capture(save, k)
        c = T431.week_record(doc, digest)
        c.update(game_week=doc['week'], week_class=table[doc['week']] if doc['week'] < len(table) else None, start_week=doc['start_week'], actions=dict(Counter(str(a) for a in doc['actions'])),
                 new_sites_vs_f426=sorted(s for s in c['sites'] if s not in known))
        weeks[str(k)] = c
    if (CAPTURES / save / 'stopped.json').exists():
        stopped = json.loads((CAPTURES / save / 'stopped.json').read_text())
    raw_sha = hashlib.sha256((ROOT / '.cache/saves' / save / 'SAVE1.1-0').read_bytes()).hexdigest() if (ROOT / '.cache/saves' / save / 'SAVE1.1-0').exists() else None
    first = capture(save, 1)[0] if weeks else None
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'save': save, 'save_sha256': first['save_sha256'] if first else raw_sha,
            'watch_match': 'off', 'weeks_asked': WEEKS, 'weeks': weeks, 'stopped': stopped}


def record_problems(rec, table=None):
    problems = []
    save = rec.get('save')
    if rec.get('schema') != SCHEMA or save not in SAVES:
        return ['the schema or the save']
    table = classes() if table is None else table
    ks = sorted(rec['weeks'], key=int)
    if ks != [str(k) for k in range(1, len(ks) + 1)] or len(ks) > WEEKS:
        problems.append(f'{save}: the weeks are not 1 ... n')
    if len(ks) < WEEKS and rec['stopped'] is None:
        problems.append(f'{save}: {len(ks)} weeks and no stop recorded')
    if len(ks) == WEEKS and rec['stopped'] is not None:
        problems.append(f'{save}: all the weeks played and a stop recorded')
    if rec['stopped'] is not None and rec['stopped']['after_weeks'] != len(ks):
        problems.append(f'{save}: the stop is not after the last week')
    known = t431_sites()
    last = None
    for k in ks:
        c = rec['weeks'][k]
        if c['draws'] != c['oracle_draws']:
            problems.append(f'{save} week {k}: {c["draws"]} draws, the oracle says {c["oracle_draws"]}')
        if c['setting']['want'] != 0 or c['policy'] != POLICY:
            problems.append(f'{save} week {k}: the setting or the policy')
        if c['before_window'] + c['in_window'] + c['after_window'] != c['draws']:
            problems.append(f'{save} week {k}: the windows do not add up')
        sites = c['sites']
        if sum(a for a, b in sites.values()) != c['in_window'] or sum(b for a, b in sites.values()) != c['after_window'] + c['before_window']:
            problems.append(f'{save} week {k}: the sites do not add up to the windows')
        if any(sum(c['site_arguments'][s].values()) != sum(v) for s, v in sites.items()):
            problems.append(f'{save} week {k}: the arguments do not add up to the sites')
        if sorted(s for v in c['routines'].values() for s in v[2]) != sorted(sites) or any(v[0] + v[1] != sum(sites[s][0] + sites[s][1] for s in v[2]) for v in c['routines'].values()):
            problems.append(f'{save} week {k}: the routines do not hold the sites')
        if c['week_class'] != (table[c['game_week']] if c['game_week'] < len(table) else None):
            problems.append(f'{save} week {k}: the class is not the table DS:A26A\'s')
        if c['new_sites_vs_f426'] != sorted(s for s in sites if s not in known):
            problems.append(f'{save} week {k}: the new sites are not those T431 does not hold')
        if last is not None and c['game_week'] != last + 1 and c['game_week'] != 0:
            problems.append(f'{save} week {k}: the game week {c["game_week"]} does not follow {last}')
        last = c['game_week']
        if c['start_week'] != rec['weeks']['1']['start_week']:
            problems.append(f'{save} week {k}: another start week')
    return problems


def derived_problems(save, rec):
    fresh = json.loads(json.dumps(build(save)))
    return [f'{save}: {k}: the capture gives another value' for k in fresh if k not in ('code_commit',) and fresh[k] != rec[k]]


def replay_problems():
    save, k = REPLAY
    path = ROOT / '.cache/saves' / save / 'SAVE1.1-0'
    if not path.exists() or not record_path(save).exists():
        return None
    rec = json.loads(record_path(save).read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != rec['save_sha256']:
        return [f'{save}: the cached save is not the one recorded']
    sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
    with open(ROOT / '.cache/capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        import oracle
        import configuration as cfg
        o = oracle.Oracle(path.read_bytes(), team_policy=POLICY)
        cfg.set_watch(o, 0)
        img, info = o.week()
    c = rec['weeks'][str(k)]
    problems = []
    if info['draws'] != c['oracle_draws']:
        problems.append(f'{save} week {k}: the replay draws {info["draws"]}, the record {c["oracle_draws"]}')
    if info['image_sha256'] != c['image_sha256']:
        problems.append(f'{save} week {k}: the replay image {info["image_sha256"][:8]}, the record {c["image_sha256"][:8]}')
    return problems


def records():
    return {s: json.loads(record_path(s).read_text()) for s in SAVES if record_path(s).exists()}


def check():
    recs = records()
    problems = []
    table = classes()
    for s, rec in recs.items():
        problems += record_problems(rec, table)
        if (CAPTURES / s / 'week-01.json.gz').exists():
            problems += derived_problems(s, rec)
    if not recs:
        problems.append('no record')
    replay = replay_problems() if not problems else None
    if replay:
        problems += replay
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    n = sum(len(r['weeks']) for r in recs.values())
    stops = sorted(s for s, r in recs.items() if r['stopped'])
    print(f"T512 ok: {len(recs)} of {len(SAVES)} saves recorded, {n} weeks, Watch off; stopped early: {' '.join(stops) or 'none'}; replay "
          f"{'played again: ' + REPLAY[0] + ' week ' + str(REPLAY[1]) + ' byte for byte' if replay == [] else 'not run (the cache lacks the save)'}")
    return 0


def resume():
    left = [s for s in SAVES if not record_path(s).exists()]
    if not left:
        print('every save has a record')
        return 0
    print('python3 runs/T512/capture.py ' + ' '.join(left[:3]) + ' --weeks 4 && python3 runs/T512/check.py --record ' + ' '.join(left[:3]))
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', nargs='+', metavar='SAVE')
    p.add_argument('--resume', action='store_true')
    a = p.parse_args()
    if a.resume:
        return resume()
    if a.record:
        for s in a.record:
            if s not in SAVES:
                print('unknown save', s)
                return 1
            if record_path(s).exists():
                print(f'{record_path(s).name} exists: records are never overwritten (rule 13)')
                return 1
            rec = build(s)
            if not rec['weeks']:
                print(f'{s}: no capture')
                return 1
            record_path(s).write_text(json.dumps(rec, indent=1) + '\n')
            print('wrote', record_path(s).name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
