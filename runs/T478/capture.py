#!/usr/bin/env python3
"""T478: weeks of the shipped save with Watch match ON (onenil's Gate G oracle, the twin of T431's Watch-off run), every RNG draw's call chain kept.

    python3 runs/T478/capture.py [--first-week 1] [--weeks 9] [--resume-from <image>]
        takes .cache/capture.lock; about 2-3 hours of Unicorn per watched week; writes .cache/oracle/T478/week-NN.json.gz and images/week-NN-xx.1-0 (private) and appends a line to progress.log

Resume: a run that is cut (a worker restart) goes on from the image of the last week it finished: `--first-week <next> --weeks <last> --resume-from .cache/oracle/T478/images/week-<next-1>-<xx>.1-0`
(the image carries the Watch setting; the digest of every later week must equal the one an unbroken run gives, which `check.py` compares for the weeks two runs hold).

The oracle (T160/T167 harness) starts from the shipped save, turns Watch match on through the original's Game configuration (runtime/emul/configuration.py, T167), and plays the weeks with the declared team
policy `first-eligible-remaining-v2` (the repair a week that asks for a team needs). A screen no rule of the harness's `Week` knows stops the run (nothing is guessed).
"""
import argparse
import fcntl
import gzip
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T478'
IMAGES = OUT / 'images'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
POLICY = 'first-eligible-remaining-v2'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weeks', type=int, default=9, help='the last week to capture')
    ap.add_argument('--first-week', type=int, default=1)
    ap.add_argument('--resume-from', help='the image of this capture the week before --first-week: the run goes on from it')
    ap.add_argument('--shots', action='store_true', help='also log every shot (runs/T478/shots.py, observe-only hooks) into week-NN-shots.json.gz')
    ap.add_argument('--snapshot', action='store_true', help='write a snapshot inside each week every 15 minutes, and go on from one that is there (runs/T478/snapshot.py)')
    ap.add_argument('--lock-held', action='store_true', help='the parent (runs/T494/parent.py) holds .cache/capture.lock for this child')
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    OUT.mkdir(parents=True, exist_ok=True)
    IMAGES.mkdir(parents=True, exist_ok=True)
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    raw = Path(a.resume_from).read_bytes() if a.resume_from else SAVE.read_bytes()
    # which key rule these weeks run under, and what they started from: taken when the modules are loaded
    harness = {name: {'commit': subprocess.run(['git', 'log', '-1', '--format=%H', '--', name], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip(),
                      'sha256': hashlib.sha256((ROOT / name).read_bytes()).hexdigest()}
               for name in ('runtime/emul/match.py', 'runtime/emul/guest.py', 'runtime/emul/oracle.py')}
    o = oracle.Oracle(raw, team_policy=POLICY)
    with open(OUT / 'progress.log', 'a') as f:
        f.write(f"start at week {a.first_week} from image {hashlib.sha256(raw).hexdigest()}, match.py {harness['runtime/emul/match.py']['sha256'][:8]}\n")
    setting = cfg.set_watch(o, 1)
    rows, ranges, state = None, {}, {}
    sys.path.insert(0, str(HERE))
    if a.shots:
        import shots
        rows = shots.install(o.w, ranges, state)
    for week in range(a.first_week, a.weeks + 1):
        t = time.time()
        start = len(o.w.events)
        first_row, draws_at_start = len(rows or []), o.w.draws
        if rows is not None:
            ranges.clear()
        meta = None
        try:
            if a.snapshot:
                import snapshot
                img, info, meta = snapshot.run_week(o, OUT / f'snapshot-week-{week:02d}.pkl.gz', ranges, state, source=hashlib.sha256(raw).hexdigest() + f':{week}')
                start, first_row, draws_at_start = meta['start'], meta['first_row'], meta['draws_at_start']
            else:
                img, info = o.week()
        except Exception as error:
            with open(OUT / 'progress.log', 'a') as f:
                f.write(f'week {week}: STOPPED {type(error).__name__}: {str(error)[:200]}\n')
            raise
        ev = o.w.events[start:]
        chains, draws, marks = {}, [], []
        for e in ev:
            if e['kind'] == 'draw':
                i = chains.setdefault(tuple(e['callers'][:6]), len(chains))
                draws.append([i, e['n']])
            else:
                marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
        doc = {'week': info['week'], 'draws': len(draws), 'info_draws': info['draws'], 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks,
               'image_sha256': info['image_sha256'], 'image_size': len(img), 'team_selections': info['team_selections'], 'key_waits': info['key_waits'], 'actions': info['actions'],
               'save_sha256': hashlib.sha256(raw).hexdigest(), 'setting': {k: setting[k] for k in ('setting', 'want', 'before', 'before_sha256')}, 'policy': POLICY, 'harness': harness, 'seconds': meta['seconds'] if meta else round(time.time() - t)}
        if meta and meta['resumed_at']:
            doc['resumed_at'] = meta['resumed_at']
        (IMAGES / f'week-{week:02d}-{img[144042]:02d}.1-0').write_bytes(img)
        with gzip.open(OUT / f'week-{week:02d}.json.gz', 'wt') as f:
            json.dump(doc, f)
        if rows is not None:
            with gzip.open(OUT / f'week-{week:02d}-shots.json.gz', 'wt') as f:
                import save
                club = img[sum(size for _, size in save.BLOCKS[:[d for d, _ in save.BLOCKS].index('DS:DCBA')])]
                json.dump({'week': info['week'], 'club': club, 'image_sha256': info['image_sha256'], 'draws': len(draws),
                           'rows': [dict(r, draw=r['draw'] - draws_at_start) for r in rows[first_row:]], 'range_215D': ranges}, f)
        with open(OUT / 'progress.log', 'a') as f:
            f.write(f"week {week}: {len(draws)} draws (oracle {info['draws']}), image {info['image_sha256'][:8]}, {doc['seconds']} s\n")
        print('week', week, len(draws), info['image_sha256'][:8], flush=True)


if __name__ == '__main__':
    main()
