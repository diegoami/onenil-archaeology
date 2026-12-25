#!/usr/bin/env python3
"""T691: hold .cache/capture.lock, run the three runs of runs/T691/run.py side by side, and start again any that dies without its result (it goes on from its last snapshot).

    python3 runs/T691/parent.py [NAME ...]      logs in .cache/oracle/T691/<name>.log
"""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T691'
NAMES = ('a', 'b', 'c')


def main():
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    tries, running = {}, {}

    def start(name):
        tries[name] = tries.get(name, 0) + 1
        log = open(OUT / f'{name}.log', 'a')
        running[name] = subprocess.Popen([sys.executable, '-B', str(HERE / 'run.py'), name, '--lock-held'], stdout=log, stderr=log, cwd=ROOT)
        print('started', name, running[name].pid, 'try', tries[name], flush=True)
    for name in sys.argv[1:] or NAMES:
        if not list(HERE.glob(f'{name}-r*.json')):
            start(name)
    while running:
        time.sleep(30)
        for name, child in list(running.items()):
            if child.poll() is None:
                continue
            print('ended', name, child.returncode, flush=True)
            del running[name]
            if not list(HERE.glob(f'{name}-r*.json')) and tries[name] < 3:
                start(name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
