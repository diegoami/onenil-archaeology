#!/usr/bin/env python3
"""T709: hold the capture lock when it is free and run both new-game weeks side by side, restarting one that dies (three tries). Detached: setsid nohup ..."""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T709'


def main():
    running, tries = {}, {}

    def start(name):
        tries[name] = tries.get(name, 0) + 1
        log = open(OUT / f'week-{name}.log', 'a')
        running[name] = subprocess.Popen([sys.executable, '-B', str(HERE / 'week.py'), name], stdout=log, stderr=log, cwd=ROOT)
        print('started', name, running[name].pid, 'try', tries[name], flush=True)
    for name in ('m01', 'm02'):
        start(name)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    while running:
        try:                                               # other runs of this session hold it now; take it once they are through
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            pass
        time.sleep(30)
        for name, child in list(running.items()):
            if child.poll() is not None:
                print('ended', name, child.returncode, flush=True)
                del running[name]
                if not (HERE / f'newgame-{name}-r0001.json').exists() and tries[name] < 3:
                    start(name)


if __name__ == '__main__':
    main()
