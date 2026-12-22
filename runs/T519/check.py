#!/usr/bin/env python3
"""T519: the season end and season 2's weeks 1-4 of the shipped career, Watch match off (F514).

    python3 runs/T519/check.py --record     writes call-NN-r0001.json for every captured call that has none (append-only: a record is never overwritten)
    python3 runs/T519/check.py --check      validates the records (public); with the private captures in .cache/oracle/T519 it derives each again, and with T431's week-56 image it plays the first call again byte for byte

A record holds sites, counts, digests, decoded menu texts and pressed keys, never a byte of the original (rule 14). The sites are T403's (`runs/T403/derive.py`).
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


T403 = _load('t519_t403_check', ROOT / 'runs/T403/check.py')
T256 = _load('t519_t256_oracle', ROOT / 'runs/T256/oracle.py')
DERIVE = T403.DERIVE
CAPTURES = ROOT / '.cache/oracle/T519'
F426_RECORD = ROOT / 'runs/T431/census-r0001.json'
START = ROOT / '.cache/oracle/T431/images/week-56-56.1-0'
SCHEMA = 'season-end-census/1'


def record_path(k):
    return HERE / f'call-{k:02d}-r0001.json'


def records():
    return [json.loads(p.read_text()) for p in sorted(HERE.glob('call-??-r0001.json'))]


def classes():
    return [int(x) for x in T256.data_bytes(0xA26A, 0xA26A + 64)]


def f426():
    rec = json.loads(F426_RECORD.read_text())
    return rec, {s for c in rec['weeks'].values() for s in c['sites']}


def census(doc):
    """the draws by site (the first caller outside the runtime segments) and by the routine that holds it"""
    sites = {}
    for j, n in doc['draw_chain_n']:
        s = DERIVE.site(doc['chains'][j])
        sites[s] = sites.get(s, 0) + 1
    routines = {}
    for s, count in sites.items():
        seg, off = s.split(':')
        r = f'{seg}:{DERIVE.BASE.routine_of(seg, int(off, 16)):04X}'
        routines[r] = routines.get(r, 0) + count
    return dict(sorted(sites.items())), dict(sorted(routines.items()))


def build(k):
    raw = gzip.open(CAPTURES / f'call-{k:02d}.json.gz', 'rt').read()
    doc = json.loads(raw)
    rec426, seen = f426()
    sites, routines = census(doc)
    table = classes()
    week = doc['week_after']
    return {'schema': SCHEMA, 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'call': k, 'season_end_block': doc['week_before'] >= 56,
            'week_before': doc['week_before'], 'week_after': week, 'class': table[week] if doc['week_before'] < 56 else None,
            'draws': doc['draws'], 'oracle_draws': doc['info_draws'], 'start_image_sha256': doc['start_image_sha256'], 'image_sha256': doc['image_sha256'], 'image_size': doc['image_size'],
            'capture_sha256': hashlib.sha256(raw.encode()).hexdigest(), 'sites': sites, 'routines': routines, 'new_sites_against_f426': sorted(s for s in sites if s not in seen),
            'screens': [[x['i'], x['at_draw'], x['digest'][:16], x['keys'], x['highlighted']] for x in doc['screens']], 'repairs': len(doc['team_selections']),
            'stopped': doc['stopped'], 'policy': doc['policy'], 'setting': {x: doc['setting'][x] for x in ('setting', 'want', 'before')}}


def record_problems(recs=None):
    recs = records() if recs is None else recs
    problems = []
    if not recs:
        return ['no records']
    if [r['call'] for r in recs] != list(range(1, len(recs) + 1)):
        return ['the calls are not 1, 2, ...']
    rec426, seen = f426()
    table = classes()
    previous = rec426['weeks']['56']['image_sha256']
    for r in recs:
        where = f"call {r['call']}: "
        if r['schema'] != SCHEMA:
            problems.append(where + 'schema')
        if r['start_image_sha256'] != previous:
            problems.append(where + 'it does not start from the image the previous call ended with (call 1: F426 week 56)')
        previous = r['image_sha256']
        if r['stopped'] is None and r['draws'] != r['oracle_draws']:
            problems.append(where + 'the draws are not the oracle\'s')
        if sum(r['sites'].values()) != r['draws'] or sum(r['routines'].values()) != r['draws']:
            problems.append(where + 'the sites or the routines do not add up to the draws')
        if r['new_sites_against_f426'] != sorted(s for s in r['sites'] if s not in seen):
            problems.append(where + 'the new sites are not those F426 lacks')
        if r['setting']['want'] != 0 or r['policy'] != 'first-eligible-remaining-v2':
            problems.append(where + 'the setting or the policy')
        if r['class'] != (table[r['week_after']] if r['week_before'] < 56 else None) or r['season_end_block'] != (r['week_before'] >= 56):
            problems.append(where + 'the class or the season-end flag')
    weeks = [(r['week_before'], r['week_after']) for r in recs]
    if weeks != [(56, 57), (57, 0), (0, 1), (1, 2), (2, 3), (3, 4)]:
        problems.append(f'the calls are not the season end and weeks 1-4: {weeks}')
    return problems


def derived_problems():
    problems = []
    for rec in records():
        fresh = build(rec['call'])
        problems += [f"call {rec['call']}: {k}: the capture gives another value" for k in fresh if k != 'code_commit' and json.loads(json.dumps(fresh[k])) != rec[k]]
    return problems


def replay_problems():
    """the first call again, byte for byte, from T431's week-56 image (when the cache holds it)"""
    if not START.exists():
        return [], 'no week-56 image in .cache: not replayed'
    sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
    import oracle
    import configuration as cfg
    import match
    capture = _load('t519_capture', HERE / 'capture.py')
    capture.o_week = oracle.WEEK
    with open(ROOT / '.cache/capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        raw = START.read_bytes()
        o = oracle.Oracle(raw, team_policy=capture.POLICY)
        cfg.set_watch(o, 0)
        doc, img = capture.one_call(o, match, raw, 1)
    first = records()[0]
    if (doc['draws'], doc['image_sha256']) != (first['draws'], first['image_sha256']):
        return [f"the first call replays as {doc['draws']} draws {doc['image_sha256'][:8]}, the record says {first['draws']} {first['image_sha256'][:8]}"], ''
    return [], 'call 1 replayed byte for byte'


def check():
    problems = record_problems()
    note = 'records only'
    if not problems and all((CAPTURES / f"call-{r['call']:02d}.json.gz").exists() for r in records()):
        problems += derived_problems()
        note = 'derived again from the captures'
    replayed = ''
    if not problems:
        more, replayed = replay_problems()
        problems += more
    for p in problems[:20]:
        print('FAIL', p)
    if problems:
        return 1
    recs = records()
    print('T519 ok: ' + ' / '.join(f"{r['week_before']}->{r['week_after']}: {r['draws']:,} draws {r['image_sha256'][:8]}" for r in recs) + f'; {note}; {replayed}')
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--record', action='store_true')
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    if a.record:
        for q in sorted(CAPTURES.glob('call-??.json.gz')):
            k = int(q.name[5:7])
            if record_path(k).exists():
                continue
            record_path(k).write_text(json.dumps(build(k), separators=(',', ':')) + '\n')
            print('wrote', record_path(k).name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
