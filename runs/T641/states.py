#!/usr/bin/env python3
"""T641: the start images of the runs, rebuilt from the shipped save and checked against the committed digests. Private output in .cache/oracle/T641.

    python3 runs/T641/states.py --weeks 11     play weeks 1-11 with Watch off (F426's weeks, T619's images) and keep week 11's image; takes the capture lock
"""
import argparse
import fcntl
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
OUT = ROOT / '.cache/oracle/T641'
SAVE = ROOT / '.cache/One-Nil96/SAVE1.1-0'
POLICY = 'first-eligible-remaining-v2'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--weeks', type=int, default=11)
    a = ap.parse_args()
    import oracle
    import configuration as cfg
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    off = json.loads((ROOT / 'runs/T431/census-r0001.json').read_text())['weeks']
    o = oracle.Oracle(SAVE.read_bytes(), team_policy=POLICY)
    cfg.set_watch(o, 0)
    for week in range(1, a.weeks + 1):
        img, info = o.week()
        same = info['image_sha256'] == off[str(week)]['image_sha256']
        print('week', week, info['draws'], info['image_sha256'][:8], 'as F426' if same else 'DIFFERENT', flush=True)
        if not same:
            return 1
        (OUT / f'off-week-{week:02d}.1-0').write_bytes(img)
    return 0


if __name__ == '__main__':
    sys.exit(main())
