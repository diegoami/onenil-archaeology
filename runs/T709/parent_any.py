#!/usr/bin/env python3
"""T709: one further start image under week_chain.py, taking .cache/capture.lock when it is free and restarting a child that dies (three tries).

    setsid nohup python3 -B runs/T709/parent_any.py mNN <sha256> [mNN <sha256> ...] > .cache/oracle/T709/parent-any.log 2>&1
"""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / '.cache/oracle/T709'


def main():
    images = dict(zip(sys.argv[1::2], sys.argv[2::2]))
    lock = open(ROOT / '.cache/capture.lock', 'w')
    running, tries = {}, {}

    def start(name):
        tries[name] = tries.get(name, 0) + 1
        log = open(OUT / f'week-{name}.log', 'a')
        running[name] = subprocess.Popen([sys.executable, '-B', str(HERE / 'week_chain.py'), name, images[name]], stdout=log, stderr=log, cwd=ROOT)
        print('started', name, running[name].pid, 'try', tries[name], flush=True)
    for name in images:
        start(name)
    while running:
        try:                                               # another run of this session may hold it now; take it once that one is through
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            pass
        time.sleep(30)
        for name, child in list(running.items()):
            if child.poll() is not None:
                print('ended', name, child.returncode, flush=True)
                del running[name]
                if child.returncode and tries[name] < 3:
                    start(name)


if __name__ == '__main__':
    main()
