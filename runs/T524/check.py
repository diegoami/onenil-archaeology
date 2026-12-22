#!/usr/bin/env python3
"""T524: weeks 5-8 from the saves that are distinct states, Watch match off, continued from the last image of the earlier captures (F519): draws, image digests, classes, sites, screens and keys.

    python3 runs/T524/capture.py SAVE [SAVE ...]       the capture (takes .cache/capture.lock); private output in .cache/oracle/T524/<save>/
    python3 runs/T524/check.py --record SAVE [...]     write census-<save>-r0001.json from the capture (append-only: refuses to overwrite)
    python3 runs/T524/check.py --check                 the records (public): T512's checks of a week record, the weeks follow the earlier capture's last week and start from its last image, the new sites are
                                                       those F426 does not hold (and F507's, listed apart); with the capture in .cache the records are derived again; with the start image in .cache the first
                                                       week of one save is played again (takes the lock) and must give the recorded draws and image digest, byte for byte
    python3 runs/T524/check.py --resume                print the command that continues the run (the saves with no record)
"""
import argparse
import collections
import fcntl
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


T512 = _load('t524_t512_check', ROOT / 'runs/T512/check.py')
CAP = _load('t524_capture', HERE / 'capture.py')
T431 = T512.T431
CAPTURES = ROOT / '.cache/oracle/T524'
SCHEMA = 'draw-census-resumed-watch0/2'
SAVES = CAP.SAVES
WEEKS = CAP.WEEKS
REPLAY = 'league-four-reloaded'          # week 1 takes about 90 s (league8's week 1 takes 53 minutes)


def record_path(save):
    return HERE / f'census-{save}-r0001.json'


def earlier(save):
    """The last week record of the earlier capture the save continues: T512's week 4 or (post-league30) T520's week 2."""
    if save == 'post-league30':
        return json.loads((ROOT / 'runs/T520/census-post-league30-r0001.json').read_text())['weeks']['2']
    return json.loads((ROOT / 'runs/T512' / f'census-{save}-r0001.json').read_text())['weeks']['4']


def f507_sites():
    out = set()
    for p in sorted((ROOT / 'runs/T512').glob('census-*-r0001.json')):
        for c in json.loads(p.read_text())['weeks'].values():
            out.update(c['new_sites_vs_f426'])
    return out


def build(save):
    known = T512.t431_sites()
    seen = f507_sites()
    table = T512.classes()
    last = earlier(save)
    weeks = {}
    for k in range(1, WEEKS + 1):
        path = CAPTURES / save / f'week-{k:02d}.json.gz'
        if not path.exists():
            break
        raw = gzip.open(path, 'rt').read()
        doc, digest = json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()
        c = T431.week_record(doc, digest)
        new = sorted(s for s in c['sites'] if s not in known)
        c.update(game_week=doc['week'], week_class=table[doc['week']] if doc['week'] < len(table) else None, start_week=doc['start_week'], actions=dict(collections.Counter(str(a) for a in doc['actions'])),
                 new_sites_vs_f426=new, new_sites_not_in_f507=[s for s in new if s not in seen])
        weeks[str(k)] = c
    stopped = json.loads((CAPTURES / save / 'stopped.json').read_text()) if (CAPTURES / save / 'stopped.json').exists() else None
    first = json.loads(gzip.open(CAPTURES / save / 'week-01.json.gz', 'rt').read()) if weeks else None
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'save': save, 'start_image_sha256': last['image_sha256'], 'start_game_week': last['game_week'],
            'save_sha256': first['save_sha256'] if first else None, 'watch_match': 'off', 'weeks_asked': WEEKS, 'weeks': weeks, 'stopped': stopped}


def record_problems(rec, table=None):
    save = rec.get('save')
    if rec.get('schema') != SCHEMA or save not in SAVES:
        return ['the schema or the save']
    problems = []
    last = earlier(save)
    ks = sorted(rec['weeks'], key=int)
    if rec['start_image_sha256'] != last['image_sha256'] or rec['start_game_week'] != last['game_week']:
        problems.append(f'{save}: the start is not the last image of the earlier capture')
    shim = {'schema': T512.SCHEMA, 'save': save if save in T512.SAVES else None, 'weeks': rec['weeks'], 'stopped': rec['stopped']}
    for p in T512.record_problems(shim, table):
        if 'another start week' in p or 'does not follow' in p:
            continue
        problems.append(p)
    gws = [rec['weeks'][k]['game_week'] for k in ks]
    expect = []
    gw = last['game_week']
    for _ in ks:
        gw = 0 if gw == 57 else gw + 1
        expect.append(gw)
    if gws != expect:
        problems.append(f'{save}: the game weeks {gws} do not follow the earlier capture ({last["game_week"]}) as {expect}')
    seen = f507_sites()
    known = T512.t431_sites()
    for k in ks:
        c = rec['weeks'][k]
        if c['new_sites_not_in_f507'] != [s for s in c['new_sites_vs_f426'] if s not in seen]:
            problems.append(f'{save} week {k}: the sites not in F507')
        if c['new_sites_vs_f426'] != sorted(s for s in c['sites'] if s not in known):
            problems.append(f'{save} week {k}: the new sites')
    return problems


def records():
    return {s: json.loads(record_path(s).read_text()) for s in SAVES if record_path(s).exists()}


def replay_problems():
    save = REPLAY
    image = CAP.start_image(save)
    if image is None or not record_path(save).exists():
        return None
    rec = json.loads(record_path(save).read_text())
    if hashlib.sha256(image.read_bytes()).hexdigest() != rec['start_image_sha256']:
        return [f'{save}: the cached image is not the recorded start image']
    sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
    with open(ROOT / '.cache/capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        import oracle
        import configuration as cfg
        o = oracle.Oracle(image.read_bytes(), team_policy=T512.POLICY)
        cfg.set_watch(o, 0)
        img, info = o.week()
    c = rec['weeks']['1']
    problems = []
    if info['draws'] != c['oracle_draws']:
        problems.append(f'{save}: the replay draws {info["draws"]}, the record {c["oracle_draws"]}')
    if info['image_sha256'] != c['image_sha256']:
        problems.append(f'{save}: the replay image {info["image_sha256"][:8]}, the record {c["image_sha256"][:8]}')
    return problems


def check():
    recs = records()
    problems = []
    table = T512.classes()
    for s, rec in recs.items():
        problems += record_problems(rec, table)
        if (CAPTURES / s / 'week-01.json.gz').exists():
            fresh = json.loads(json.dumps(build(s)))
            problems += [f'{s}: {k}: the capture gives another value' for k in fresh if k != 'code_commit' and fresh[k] != rec[k]]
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
    print(f"T524 ok: {len(recs)} of {len(SAVES)} saves recorded, {n} weeks, Watch off; stopped early: {' '.join(stops) or 'none'}; replay "
          f"{'played again: ' + REPLAY + ' week 1 byte for byte' if replay == [] else 'not run (the cache lacks the image)'}")
    return 0


def resume():
    left = [s for s in SAVES if not record_path(s).exists()]
    if not left:
        print('every save has a record')
        return 0
    print('python3 runs/T524/capture.py ' + ' '.join(left[:3]) + ' && python3 runs/T524/check.py --record ' + ' '.join(left[:3]))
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
