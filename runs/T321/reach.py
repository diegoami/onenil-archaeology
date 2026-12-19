#!/usr/bin/env python3
"""T321: does the shipped SAVE1.1-0 with Watch match off reach the drawing paths of `01EF:3A66` (the job offers to human managers) in weeks 1 to 4? (settled from the oracle's trace, not by reasoning)

    .cache/venv/bin/python runs/T321/reach.py --run      play weeks 1-4 of the original from the shipped save with Watch match set to 0 (T167's route), counting the visits of 3A66's sites; takes .cache/capture.lock;
                                                         writes reach-r0001.json (append-only: refuses to overwrite)
    python3 runs/T321/reach.py --check                   validates the record's shape (no originals needed)

The record holds counts, draw arguments and answers (a draw site's argument and the low byte of the answer), digests: no original byte (rule 14).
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
    '01EF:3A66': 'entry',
    '01EF:3A7D': 'count',               # AX = the number of managers
    '01EF:3A9F': 'question',            # an offer is pending: 3A21 (the yes/no question) is called
    '01EF:3AD0': 'no_offer',            # no offer pending: the draws are considered
    '01EF:3AD9': 'limit_below_37',      # byte 0 of the job table is below 0x37 (the test `jae` falls through)
    '01EF:3AE3': 'first_draw',          # `0D1C(5)`
    '01EF:3AEA': 'first_answer',        # AL = the answer
    '01EF:3AEE': 'second_test',         # the first draw is skipped or failed: the second is considered
    '01EF:3AF7': 'limit_above_6',       # byte 0 above 6: the second draw is reached
    '01EF:3B1C': 'second_draw',         # `0D1C(0xB0 - class + 0x20)`
    '01EF:3B21': 'second_answer',
    '01EF:3B25': 'offer',               # 3622 picks a club
    '01EF:3B48': 'announce',            # an offer was made: 39F7
    '01EF:3ABD': 'accepted',            # 38C0: the manager takes the job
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
            if SITES[site] in ('first_draw', 'second_draw'):
                key = str(guest.stack_word(0) & 0xFFFF)
                row['args'][key] = row['args'].get(key, 0) + 1
            if SITES[site] in ('first_answer', 'second_answer'):
                key = str(guest.reg('ax') & 0xFF)
                row['args'][key] = row['args'].get(key, 0) + 1
            if SITES[site] == 'no_offer':
                for what, value in (('limit', guest.mem(guest.far(0xD7D2), 1)[0]), ('held', guest.mem(guest.DS * 16 + 0xDCB9 + 1, 1)[0])):
                    key = f'{what}={value}'
                    row['args'][key] = row['args'].get(key, 0) + 1
            if SITES[site] == 'count':
                key = str(guest.reg('ax') & 0xFF)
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
    return {'task': 'T321', 'source': PAIR, 'source_sha256': sha(raw), 'start_state_sha256': oracle.START, 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'after')},
            'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'weeks': weeks}


def check():
    rec = json.loads(RECORD.read_text())
    problems = []
    if rec.get('task') != 'T321' or rec['setting'] != {'setting': 'Watch match', 'want': 0, 'before': 1, 'after': 0}:
        problems.append('the record is not the shipped save with Watch match 1 -> 0')
    if [w['week'] for w in rec['weeks']] != list(range(1, WEEKS + 1)):
        problems.append('the weeks are not 1 ... 4')
    for w in rec['weeks']:
        if set(w['sites']) - set(SITES.values()):
            problems.append(f'week {w["week"]}: an unknown site')
        if w['sites'].get('entry', {}).get('visits', 0) != 1:
            problems.append(f'week {w["week"]}: 3A66 is not entered once')
    for p in problems:
        print('FAIL', p)
    if not problems:
        print('T321 reach ok:', ', '.join(f'week {w["week"]}: ' + ' '.join(f'{k}={v["visits"]}' for k, v in w['sites'].items()) for w in rec['weeks']))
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
