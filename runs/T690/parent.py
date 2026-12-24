#!/usr/bin/env python3
"""T690: hold .cache/capture.lock, run the four runs of runs/T690/run.py side by side, and start again any that dies without its result (it goes on from its last snapshot).

    python3 runs/T690/parent.py [NAME ...]      logs in .cache/oracle/T690/<name>.log
"""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T690'
NAMES = ('after-first', 'after-second', 'twice-first', 'twice-second')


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
        if not (OUT / f'{name}.json').exists():
            start(name)
    while running:
        time.sleep(30)
        for name, child in list(running.items()):
            if child.poll() is None:
                continue
            print('ended', name, child.returncode, flush=True)
            del running[name]
            if not (OUT / f'{name}.json').exists() and tries[name] < 3:
                start(name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
