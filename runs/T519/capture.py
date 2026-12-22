#!/usr/bin/env python3
"""T519: the season end and season 2's weeks 1-4, Watch match off: the differential oracle from T431's week-56 image (the shipped career).

    python3 runs/T519/capture.py [--calls 1]      takes .cache/capture.lock; each call is one `Week.week()` (to the next main menu); writes .cache/oracle/T519/call-NN.json.gz and images/ (private)
    python3 runs/T519/capture.py --from IMAGE     the image to start from when no call of this run is in the cache (default: .cache/oracle/T431/images/week-56-56.1-0)

The harness, policy and Watch setting are T431's (`runtime/emul/oracle.py`, `first-eligible-remaining-v2`). A call that stops on a screen the loop does not know is recorded as it is and the run ends: no key is guessed.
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
OUT = ROOT / '.cache/oracle/T519'
START = ROOT / '.cache/oracle/T431/images/week-56-56.1-0'
POLICY = 'first-eligible-remaining-v2'


def done():
    return sorted(OUT.glob('call-??.json.gz'))


def one_call(o, match, raw, k):
    """one week() call; returns the private document (the image as a second value)"""
    hl = {}
    orig = match.screens.highlighted

    def spy(sc):
        r = orig(sc)
        hl[len(o.w.events)] = [t for _, t in r]
        return r
    match.screens.highlighted = spy
    first = len(o.w.events)
    t = time.time()
    try:
        img, info = o.week()
        stopped = None
    except Exception as error:
        img, info = o.image(), None
        stopped = {'type': type(error).__name__, 'message': str(error)[:400]}
    finally:
        match.screens.highlighted = orig
    chains, draws, marks, screens = {}, [], [], []
    for i, e in enumerate(o.w.events[first:], first):
        if e['kind'] == 'draw':
            j = chains.setdefault(tuple(e['callers'][:6]), len(chains))
            draws.append([j, e['n']])
        else:
            marks.append([len(draws), e['kind'], {kk: str(v)[:60] for kk, v in e.items() if kk not in ('kind', 'callers')}])
            if e['kind'] == 'screen':
                screens.append({'i': e['i'], 'at_draw': len(draws), 'digest': e['digest'], 'keys': e.get('action'), 'highlighted': hl.get(i, [])})
    doc = {'call': k, 'seconds': round(time.time() - t), 'start_image_sha256': hashlib.sha256(raw).hexdigest(), 'week_before': raw[o_week], 'week_after': img[o_week],
           'draws': len(draws), 'info_draws': info['draws'] if info else None, 'chains': [list(c) for c in chains], 'draw_chain_n': draws, 'marks': marks, 'screens': screens,
           'image_sha256': hashlib.sha256(img).hexdigest(), 'image_size': len(img), 'team_selections': info['team_selections'] if info else [], 'actions': info['actions'] if info else None,
           'stopped': stopped, 'policy': POLICY}
    return doc, img


def main():
    global o_week
    ap = argparse.ArgumentParser()
    ap.add_argument('--calls', type=int, default=1)
    ap.add_argument('--from', dest='start', default=str(START))
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    import match
    o_week = oracle.WEEK
    (OUT / 'images').mkdir(parents=True, exist_ok=True)
    with open(ROOT / '.cache/capture.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        old = done()
        k = len(old) + 1
        raw = (OUT / 'images' / f'call-{k - 1:02d}.1-0').read_bytes() if old else Path(a.start).read_bytes()
        o = oracle.Oracle(raw, team_policy=POLICY)
        setting = cfg.set_watch(o, 0)
        for _ in range(a.calls):
            doc, img = one_call(o, match, raw, k)
            doc['setting'] = {x: setting[x] for x in ('setting', 'want', 'before', 'before_sha256')}
            (OUT / 'images' / f'call-{k:02d}.1-0').write_bytes(img)
            with gzip.open(OUT / f'call-{k:02d}.json.gz', 'wt') as f:
                json.dump(doc, f)
            line = f"call {k} week {doc['week_before']}->{doc['week_after']}: {doc['draws']} draws, image {doc['image_sha256'][:8]}, {doc['seconds']} s" + (f", STOPPED {doc['stopped']}" if doc['stopped'] else '')
            with open(OUT / 'progress.log', 'a') as f:
                f.write(line + '\n')
            print(line, flush=True)
            if doc['stopped']:
                break
            if doc['week_after'] == 4 and doc['week_before'] < 10:
                break                                   # season 2 has reached its week 4
            raw, k = img, k + 1


if __name__ == '__main__':
    main()
