#!/usr/bin/env python3
"""T512: the differential oracle on the saves of the owner's cache, the first four weeks played from each, Watch match OFF (the setting onenil's Gates B and C compare), every RNG draw's call chain kept.

    python3 runs/T512/capture.py SAVE [SAVE ...] [--weeks 4]     takes .cache/capture.lock; about 40-60 s per week of Unicorn; writes .cache/oracle/T512/<save>/week-NN.json.gz (private)

The oracle (T160/T167 harness; T423 and T431 are the same method on the shipped save) starts from `.cache/saves/<save>/SAVE1.1-0`, turns Watch match off through the original's Game configuration
(runtime/emul/configuration.py), and plays up to `--weeks` weeks with the declared team policy `first-eligible-remaining-v2`. A week that stops on an input the oracle does not give (a screen rule it lacks,
a week the loop cannot finish) is recorded as it is and the run of that save ends: no key is guessed. The weeks are numbered by the game's own week byte of the state the week ends in.
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T512'
POLICY = 'first-eligible-remaining-v2'
SAVES = ['cup-winner', 'interrupted-week-file', 'league-four-reloaded', 'league-one-verified', 'league10', 'league12-cup-qf', 'league16', 'league24', 'league8', 'new-season', 'post-league30',
         'post-league30-t115', 'post-league30-t116', 'post-purchase-t126', 'pre-league28']


def save_path(name):
    return ROOT / '.cache/saves' / name / 'SAVE1.1-0'


def capture_save(name, weeks):
    import oracle
    import configuration as cfg
    out = OUT / name
    (out / 'images').mkdir(parents=True, exist_ok=True)
    raw = save_path(name).read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 0)
    start_week = raw[oracle.WEEK]
    stopped = None
    for k in range(1, weeks + 1):
        t = time.time()
        first = len(o.w.events)
        try:
            img, info = o.week()
        except Exception as error:          # a week the oracle cannot finish: recorded as it is
            stopped = {'after_weeks': k - 1, 'type': type(error).__name__, 'message_sha256': hashlib.sha256(str(error).encode()).hexdigest(), 'message_length': len(str(error))}
            (out / f'stopped-after-{k - 1}.txt').write_text(f'{type(error).__name__}: {str(error)[:400]}\n')
            with open(OUT / 'progress.log', 'a') as f:
                f.write(f'{name} week {k}: STOPPED {type(error).__name__}: {str(error)[:200]}\n')
            break
        chains, draws, marks = {}, [], []
        for e in o.w.events[first:]:
            if e['kind'] == 'draw':
                i = chains.setdefault(tuple(e['callers'][:6]), len(chains))
                draws.append([i, e['n']])
            else:
                marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
        doc = {'save': name, 'k': k, 'start_week': start_week, 'week': info['week'], 'draws': len(draws), 'info_draws': info['draws'], 'chains': [list(c) for c in chains], 'draw_chain_n': draws,
               'marks': marks, 'image_sha256': info['image_sha256'], 'image_size': len(img), 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'actions': info['actions'],
               'save_sha256': hashlib.sha256(raw).hexdigest(), 'setting': {x: setting[x] for x in ('setting', 'want', 'before', 'before_sha256')}, 'policy': POLICY}
        (out / 'images' / f'week-{k:02d}-{img[oracle.WEEK]:02d}.1-0').write_bytes(img)
        with gzip.open(out / f'week-{k:02d}.json.gz', 'wt') as f:
            json.dump(doc, f)
        with open(OUT / 'progress.log', 'a') as f:
            f.write(f"{name} week {k} (game week {info['week']}): {len(draws)} draws (oracle {info['draws']}), image {info['image_sha256'][:8]}, {round(time.time() - t)} s\n")
        print(name, 'week', k, info['week'], len(draws), info['image_sha256'][:8], flush=True)
    if stopped:
        (out / 'stopped.json').write_text(json.dumps(stopped))
    else:
        (out / 'stopped.json').unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('saves', nargs='+')
    ap.add_argument('--weeks', type=int, default=4)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    for name in a.saves:
        if name not in SAVES:
            raise SystemExit(f'unknown save {name}')
        capture_save(name, a.weeks)


if __name__ == '__main__':
    main()
