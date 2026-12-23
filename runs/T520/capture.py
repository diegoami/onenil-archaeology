#!/usr/bin/env python3
"""T520: weeks from a saved image of the oracle, Watch match OFF (the continuation of T512's captures; T524 uses the same script).

    python3 runs/T520/capture.py --image .cache/oracle/T512/post-league30/images/week-04-02.1-0 --out post-league30 --weeks 2     takes .cache/capture.lock; writes .cache/oracle/T520/<out>/week-NN.json.gz (private)

The oracle (T160/T167 harness, T423/T431/T512's method) starts from the image (the state a T512 week ended in: the image carries the Watch setting, which is set to 0 again), plays `--weeks` weeks with the
declared team policy `first-eligible-remaining-v2`; a week it cannot finish is recorded as it is and the run ends (no key is guessed).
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
OUT = ROOT / '.cache/oracle/T520'
POLICY = 'first-eligible-remaining-v2'


def capture(image, name, weeks, out_root=OUT):
    import oracle
    import configuration as cfg
    out = out_root / name
    (out / 'images').mkdir(parents=True, exist_ok=True)
    raw = Path(image).read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    setting = cfg.set_watch(o, 0)
    start_week = raw[oracle.WEEK]
    stopped = None
    for k in range(1, weeks + 1):
        t = time.time()
        first = len(o.w.events)
        try:
            img, info = o.week()
        except Exception as error:
            stopped = {'after_weeks': k - 1, 'type': type(error).__name__, 'message_sha256': hashlib.sha256(str(error).encode()).hexdigest(), 'message_length': len(str(error))}
            (out / f'stopped-after-{k - 1}.txt').write_text(f'{type(error).__name__}: {str(error)[:400]}\n')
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
        with open(out_root / 'progress.log', 'a') as f:
            f.write(f"{name} week {k} (game week {info['week']}): {len(draws)} draws, image {info['image_sha256'][:8]}, {round(time.time() - t)} s\n")
        print(name, 'week', k, info['week'], len(draws), info['image_sha256'][:8], flush=True)
    if stopped:
        (out / 'stopped.json').write_text(json.dumps(stopped))
    else:
        (out / 'stopped.json').unlink(missing_ok=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--weeks', type=int, default=2)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    capture(a.image, a.out, a.weeks)


if __name__ == '__main__':
    main()
