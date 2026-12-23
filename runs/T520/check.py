#!/usr/bin/env python3
"""T520: game weeks 3 and 4 of the second season of `post-league30`, Watch match off, continued from T512's last image (F507): draws, image digests, classes, sites; the cross-check with onenil's Gate A run.

    python3 runs/T520/capture.py --image <T512's week-04 image> --out post-league30 --weeks 2    the capture (takes .cache/capture.lock); private output in .cache/oracle/T520
    python3 runs/T520/check.py --record               write census-post-league30-r0001.json from it (append-only: refuses to overwrite)
    python3 runs/T520/check.py --check                the record (public): T512's checks of a week record, the weeks follow T512's last week of the save, onenil's numbers, and with the capture in .cache the
                                                      record derived again; with T512's image in .cache the first week is played again (takes the lock) and must give the recorded draws and digest
"""
import argparse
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


T512 = _load('t520_t512_check', ROOT / 'runs/T512/check.py')
T431 = T512.T431
CAPTURES = ROOT / '.cache/oracle/T520'
SCHEMA = 'draw-census-resumed-watch0/1'
SAVE = 'post-league30'
WEEKS = 2
START_IMAGE = ROOT / '.cache/oracle/T512' / SAVE / 'images/week-04-02.1-0'
ONENIL = {3: (22762, '515db31e'), 4: (22915, '21207ae9')}          # onenil's Gate A run of the same save (the main session's message, 2026-12-22)
RECORD = HERE / f'census-{SAVE}-r0001.json'


def t512_last():
    rec = json.loads((ROOT / 'runs/T512' / f'census-{SAVE}-r0001.json').read_text())
    return rec['weeks']['4']


def build():
    known = T512.t431_sites()
    table = T512.classes()
    last = t512_last()
    weeks = {}
    for k in range(1, WEEKS + 1):
        raw = gzip.open(CAPTURES / SAVE / f'week-{k:02d}.json.gz', 'rt').read()
        doc, digest = json.loads(raw), hashlib.sha256(raw.encode()).hexdigest()
        c = T431.week_record(doc, digest)
        c.update(game_week=doc['week'], week_class=table[doc['week']] if doc['week'] < len(table) else None, start_week=doc['start_week'], actions=dict(__import__('collections').Counter(str(a) for a in doc['actions'])),
                 new_sites_vs_f426=sorted(s for s in c['sites'] if s not in known))
        weeks[str(k)] = c
    first = json.loads(gzip.open(CAPTURES / SAVE / 'week-01.json.gz', 'rt').read())
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'save': SAVE, 'continues': 'runs/T512 weeks 1-4', 'start_image_sha256': last['image_sha256'],
            'start_game_week': last['game_week'], 'save_sha256': first['save_sha256'], 'watch_match': 'off', 'weeks': weeks, 'onenil_gate_a': {str(k): list(v) for k, v in ONENIL.items()}}


def record_problems(rec, table=None):
    problems = []
    last = t512_last()
    if rec.get('schema') != SCHEMA or rec['save'] != SAVE or sorted(rec['weeks']) != ['1', '2']:
        return ['the schema, the save or the weeks']
    if rec['start_image_sha256'] != last['image_sha256'] or rec['start_game_week'] != last['game_week']:
        problems.append('the start is not the last image of T512')
    shim = {'schema': T512.SCHEMA, 'save': SAVE, 'weeks': rec['weeks'], 'stopped': {'after_weeks': 2}}
    shim['stopped'] = {'after_weeks': len(rec['weeks'])}
    for p in T512.record_problems(shim, table):
        if 'weeks are not' in p or 'no stop' in p or 'all the weeks' in p or 'another start week' in p:
            continue
        problems.append(p)
    gw = [rec['weeks'][k]['game_week'] for k in ('1', '2')]
    if gw != [last['game_week'] + 1, last['game_week'] + 2]:
        problems.append(f'the game weeks {gw} do not follow T512')
    for k, (draws, image) in ONENIL.items():
        c = rec['weeks'][str(k - last['game_week'])]
        if c['game_week'] != k or c['draws'] != draws or not c['image_sha256'].startswith(image):
            problems.append(f'game week {k}: {c["draws"]} draws and the image {c["image_sha256"][:8]}, onenil has {draws} and {image}')
    return problems


def replay_problems():
    if not START_IMAGE.exists() or not RECORD.exists():
        return None
    rec = json.loads(RECORD.read_text())
    if hashlib.sha256(START_IMAGE.read_bytes()).hexdigest() != rec['start_image_sha256']:
        return [f'{START_IMAGE.name}: not the recorded start image']
    sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
    with open(ROOT / '.cache/capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        import oracle
        import configuration as cfg
        o = oracle.Oracle(START_IMAGE.read_bytes(), team_policy=T512.POLICY)
        cfg.set_watch(o, 0)
        img, info = o.week()
    c = rec['weeks']['1']
    problems = []
    if info['draws'] != c['oracle_draws']:
        problems.append(f'the replay draws {info["draws"]}, the record {c["oracle_draws"]}')
    if info['image_sha256'] != c['image_sha256']:
        problems.append(f'the replay image {info["image_sha256"][:8]}, the record {c["image_sha256"][:8]}')
    return problems


def check():
    rec = json.loads(RECORD.read_text())
    problems = record_problems(rec)
    if not problems and (CAPTURES / SAVE / 'week-02.json.gz').exists():
        fresh = json.loads(json.dumps(build()))
        problems += [f'{k}: the capture gives another value' for k in fresh if k != 'code_commit' and fresh[k] != rec[k]]
    replay = replay_problems() if not problems else None
    if replay:
        problems += replay
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    w = rec['weeks']
    print(f"T520 ok: {SAVE} game weeks 3-4 of season 2, Watch off: {w['1']['draws']:,} draws (image {w['1']['image_sha256'][:8]}), {w['2']['draws']:,} draws (image {w['2']['image_sha256'][:8]}); onenil's numbers match; replay "
          f"{'week 3 played again byte for byte' if replay == [] else 'not run (the cache lacks the image)'}")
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
