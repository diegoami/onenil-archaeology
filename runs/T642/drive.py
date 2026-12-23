#!/usr/bin/env python3
"""T642 (F637): one watched week, or a stretch of it, with a declared key script (runs/T642/keyscript.py).

    python3 runs/T642/drive.py --image IMAGE [--script FILE.json] [--plain] [--draws N] --out DIR [--lock-held]

IMAGE is a week-end image (a save). Watch match is turned on through the original's Game configuration; the week is played as runs/T638 plays it, with `match.py`'s own keys where the script has none.
`--script` omitted: an empty script (the hooks read, nothing is written); `--plain`: no hooks at all. `--draws N` stops the week after N draws (a stretch); else the whole week, with a snapshot every 15 minutes
in DIR (runs/T478/snapshot.py), from which a restarted run goes on. Writes DIR/result.json: the script's record, the draw sequence's and the image's digests, the loop's own keys. A script entry that is
never reached fails the run (exit 3) and says which. Takes .cache/capture.lock unless its parent holds it.
"""
import argparse
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data'), str(ROOT / 'runs/T478'), str(HERE)]
import keyscript  # noqa: E402

POLICY = 'first-eligible-remaining-v2'


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


class Stretch(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--image', required=True)
    ap.add_argument('--script')
    ap.add_argument('--plain', action='store_true')
    ap.add_argument('--draws', type=int)
    ap.add_argument('--out', required=True)
    ap.add_argument('--lock-held', action='store_true')
    a = ap.parse_args()
    ks = None if a.plain else keyscript.KeyScript(json.loads(Path(a.script).read_text()) if a.script else [])
    import oracle
    import configuration as cfg
    import snapshot
    if not a.lock_held:
        lock = open(ROOT / '.cache/capture.lock', 'w')
        fcntl.flock(lock, fcntl.LOCK_EX)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    raw = Path(a.image).read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    cfg.set_watch(o, 1)
    base = o.w.draws
    if ks:
        ks.install(o.w)
    if a.draws:
        def stop(g):
            if o.w.draws - base >= a.draws:
                raise Stretch
        o.w.g.code_hook('24BC:0CFD', stop)
    meta = {}
    stopped_at_stretch = False
    try:
        img, info, _ = snapshot.run_week(o, out / 'snapshot.pkl.gz', {}, {}, extra={'script': ks.box} if ks else {}, source=sha(raw), into=meta)
    except Stretch:
        img, stopped_at_stretch = o.image(), True
        (out / 'snapshot.pkl.gz').unlink(missing_ok=True)
    events = o.w.events[meta['start']:]
    sequence = [(e['callers'][:6], e['n']) for e in events if e['kind'] == 'draw']
    result = {'image_start_sha256': sha(raw), 'stretch_draws': a.draws, 'plain': a.plain, 'draws': len(sequence), 'stopped_at_the_stretch': stopped_at_stretch,
              'draw_sequence_sha256': sha(json.dumps(sequence, separators=(',', ':')).encode()), 'image_sha256': sha(img), 'resumed_at': meta.get('resumed_at', []),
              'loop_keys': [[e['draws'] - base, e.get('action')] for e in events if e['kind'] == 'screen']}
    if ks:
        result.update(ks.record())
    (out / 'result.json').write_text(json.dumps(result, indent=1) + '\n')
    print('draws', result['draws'], 'image', result['image_sha256'][:8], 'keys', len(result.get('keys', [])), flush=True)
    if ks:
        try:
            ks.finish()
        except keyscript.Unreached as error:
            print(error, flush=True)
            sys.exit(3)


if __name__ == '__main__':
    main()
