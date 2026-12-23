#!/usr/bin/env python3
"""T524: weeks 5-8 from the saves that are distinct states, Watch match OFF, continued from the last image of the earlier captures (T512's weeks 1-4; for `post-league30` T520's weeks 3-4).

    python3 runs/T524/capture.py SAVE [SAVE ...]     takes .cache/capture.lock; writes .cache/oracle/T524/<save>/week-NN.json.gz (private); week k here is the k-th week after the start image

Each save starts from the image its last earlier week ended in (`start_image`), plays four weeks through the oracle with the declared policy `first-eligible-remaining-v2` and Watch 0 (runs/T520/capture.py's
`capture`); a week the oracle cannot finish is recorded as it is and the run of that save ends (no key is guessed).
"""
import argparse
import fcntl
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T524'
SAVES = ['league-four-reloaded', 'league8', 'league10', 'league12-cup-qf', 'league16', 'league24', 'cup-winner', 'new-season', 'post-purchase-t126', 'post-league30']
WEEKS = 4


def start_image(save):
    """The image the earlier capture of the save ended in: T512's week 4, or for post-league30 T520's week 2."""
    base, pat = ((ROOT / '.cache/oracle/T520' / save / 'images', 'week-02-*.1-0') if save == 'post-league30' else (ROOT / '.cache/oracle/T512' / save / 'images', 'week-04-*.1-0'))
    found = sorted(base.glob(pat))
    return found[0] if found else None


def _t520():
    spec = importlib.util.spec_from_file_location('t524_t520_capture', ROOT / 'runs/T520/capture.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('saves', nargs='+')
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    t520 = _t520()
    for name in a.saves:
        if name not in SAVES:
            raise SystemExit(f'unknown save {name}')
        image = start_image(name)
        if image is None:
            raise SystemExit(f'{name}: no start image in .cache (run T512 / T520 first)')
        t520.capture(image, name, WEEKS, out_root=OUT)


if __name__ == '__main__':
    main()
