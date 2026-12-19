#!/usr/bin/env python3
"""T325: which paths of `01EF:29CE` (the board's verdict and counter) and `1B55:26BD` (the expectation) does the shipped SAVE1.1-0 with Watch match off reach in weeks 1 to 4? (settled from the oracle's trace, not by reasoning)

    .cache/venv/bin/python runs/T325/reach.py --run      play weeks 1-4 of the original from the shipped save with Watch match set to 0 (T167's route), counting the visits of the sites of 29CE and 26BD; takes .cache/capture.lock;
                                                         writes reach-r0001.json (append-only: refuses to overwrite)
    python3 runs/T325/reach.py --check                   validates the record's shape (no originals needed)

The record holds counts, draw arguments and answers (the manager, the switch, the week, the held byte and the manager's three bytes at each entry), digests: no original byte (rule 14).
"""
import argparse
import fcntl
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / '.cache'
RECORD = HERE / 'reach-r0001.json'
SITES = {       # image address: what the visit means
    '01EF:29CE': 'entry',               # 29CE(i): the board's verdict for manager i (args: i, the switch byte, the week, the held byte, the manager's 3 bytes)
    '01EF:29E1': 'switch_on',           # the switch byte (table + 0xF3) is not 0
    '01EF:29EE': 'club_held',           # the manager holds a club
    '01EF:2A0E': 'counter_step',        # the counter is below 0x14: it counts up
    '01EF:2A15': 'counter_full',        # the counter is at 0x14 or more
    '01EF:2A25': 'verdict',             # the entry's week is the week: the expectation 26BD(club) is stored
    '01EF:2A3C': 'other_week',          # the entry's week is not the week
    '01EF:2A46': 'week_3a',             # the week is 0x3A: the dismissal test
    '01EF:2A7F': 'dismissed',           # 291E(i): the manager's leaving screen
    '1B55:26BD': 'expectation',         # 26BD(club) entered (arg: the club)
}
WEEKS = 4
PAIR = 'One-Nil96/SAVE1.1-0'


def sha(b):
    return hashlib.sha256(b).hexdigest()


def run():
    sys.path.insert(0, str(ROOT / 'runtime' / 'emul'))
    sys.path.insert(0, str(ROOT / 'tools' / 'data'))
    import configuration as cfg
    import oracle
    raw = (CACHE / PAIR).read_bytes()
    o = oracle.Oracle(raw)
    setting = cfg.set_watch(o, 0)
    g = o.g
    counts = {}

    def hook(site):
        def fn(guest):
            row = counts.setdefault(site, {'visits': 0, 'args': {}})
            row['visits'] += 1
            what = SITES[site]
            keys = []
            if what == 'entry':
                i = guest.stack_word(2) & 0xFFFF
                at = guest.far(0xD7D2)
                keys = [f'i={i}', f'switch={guest.mem(at + 0xF3, 1)[0]}', f'week={guest.mem(at, 1)[0]}', f'held={guest.mem(guest.DS * 16 + 0xDCB9 + i, 1)[0]}',
                        'entry=' + ','.join(str(b) for b in guest.mem(at + 0x18 + 3 * i, 3))]
            elif what == 'expectation':
                keys = [f'club={guest.stack_word(4) & 0xFFFF}']
            for key in keys:
                row['args'][key] = row['args'].get(key, 0) + 1
        return fn

    for site in SITES:
        g.code_hook(site, hook(site))
    weeks = []
    for number in range(1, WEEKS + 1):
        counts.clear()
        started = time.monotonic()
        image, info = o.week()
        weeks.append({'week': image[oracle.WEEK], 'seconds': round(time.monotonic() - started), 'draws': info['draws'], 'image_sha256': sha(image),
                      'sites': {SITES[s]: {'address': s, **v} for s, v in sorted(counts.items())}})
        print('week', weeks[-1]['week'], weeks[-1]['seconds'], 's', {k: v['visits'] for k, v in weeks[-1]['sites'].items()}, flush=True)
    return {'task': 'T325', 'source': PAIR, 'source_sha256': sha(raw), 'start_state_sha256': oracle.START, 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'after')},
            'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'weeks': weeks}


def check():
    rec = json.loads(RECORD.read_text())
    problems = []
    if rec.get('task') != 'T325' or rec['setting'] != {'setting': 'Watch match', 'want': 0, 'before': 1, 'after': 0}:
        problems.append('the record is not the shipped save with Watch match 1 -> 0')
    if [w['week'] for w in rec['weeks']] != list(range(1, WEEKS + 1)):
        problems.append('the weeks are not 1 ... 4')
    for w in rec['weeks']:
        if set(w['sites']) - set(SITES.values()):
            problems.append(f'week {w["week"]}: an unknown site')
        if not w['sites'].get('entry', {}).get('visits', 0):
            problems.append(f'week {w["week"]}: 29CE is not entered')
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T325 reach ok:', ', '.join(f'week {w["week"]}: ' + ' '.join(f'{k}={v["visits"]}' for k, v in w['sites'].items()) for w in rec['weeks']))
    return 1 if problems else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.run:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        with open(CACHE / 'capture.lock', 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            rec = run()
        RECORD.write_text(json.dumps(rec, indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
