#!/usr/bin/env python3
"""T694: run the probes of runs/T694/probe.py, two at a time, beside T690's runs (whose parent holds .cache/capture.lock in this container)."""
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    out = ROOT / '.cache/oracle/T694'
    out.mkdir(parents=True, exist_ok=True)
    waiting, running = list(sys.argv[1:] or ('keeper-bench', 'r-first-extra', 'keeper-none', 'r-second-extra')), {}
    while waiting or running:
        while waiting and len(running) < 2:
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
