#!/usr/bin/env python3
"""T705: hold .cache/capture.lock and run the weeks named, `--slots` side by side (4 by default), in the order given; one that dies without its result is started again
and goes on from its snapshot.

    python3 runs/T705/parent.py NN [NN ...]        detached: nohup setsid ...; logs .cache/oracle/T705/week-NN.log
"""
import argparse
import fcntl
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T705'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('weeks', type=int, nargs='+')
    ap.add_argument('--slots', type=int, default=4)
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    waiting = [w for w in a.weeks if not (OUT / f'out-week-{w:02d}.json').exists()]
    running, tries = {}, {}

    def start(week):
        tries[week] = tries.get(week, 0) + 1
        log = open(OUT / f'week-{week:02d}.log', 'a')
        running[week] = subprocess.Popen([sys.executable, '-B', str(HERE / 'run.py'), str(week), '--lock-held'], stdout=log, stderr=log, cwd=ROOT)
        print('started', week, running[week].pid, 'try', tries[week], flush=True)
    while waiting or running:
        slots = OUT / 'slots'                             # the number side by side can be raised while running, as cores come free
        while waiting and len(running) < (int(slots.read_text()) if slots.exists() else a.slots):
            start(waiting.pop(0))
        time.sleep(30)
        for week, child in list(running.items()):
            if child.poll() is None:
                continue
            print('ended', week, child.returncode, flush=True)
            del running[week]
            if not (OUT / f'out-week-{week:02d}.json').exists() and tries[week] < 3:
                start(week)
    return 0


if __name__ == '__main__':
    sys.exit(main())
