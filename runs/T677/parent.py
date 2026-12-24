#!/usr/bin/env python3
"""T677: hold .cache/capture.lock and run the probes of runs/T677/probe.py, four at a time. A probe starts at a kept snapshot, so a probe cut off by a restart is run again whole (name it on the command line).

    python3 runs/T677/parent.py [NAME ...]      logs in .cache/oracle/T677/<name>.log
"""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ORDER = ('extra-first', 'r-first', 'r-second', 'extra-second', 'injury', 'result')


def main():
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    out = ROOT / '.cache/oracle/T677'
    out.mkdir(parents=True, exist_ok=True)
    waiting, running = list(sys.argv[1:] or ORDER), {}
    while waiting or running:
        while waiting and len(running) < 4:
            name = waiting.pop(0)
            log = open(out / f'{name}.log', 'w')
            running[name] = subprocess.Popen([sys.executable, '-B', str(HERE / 'probe.py'), name, '--lock-held'], stdout=log, stderr=log, cwd=ROOT)
            print('started', name, running[name].pid, flush=True)
        time.sleep(20)
        for name, child in list(running.items()):
            if child.poll() is not None:
                print('ended', name, child.returncode, flush=True)
                del running[name]
    return 0


if __name__ == '__main__':
    sys.exit(main())
