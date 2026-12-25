#!/usr/bin/env python3
"""T694: the three runs that go to the week's end, side by side; one that dies without its result is started again and goes on from its snapshot.

    python3 runs/T694/long.py      detached: nohup setsid ... ; logs .cache/oracle/T694/long-<name>.log
"""
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1] / '.cache/oracle/T694'
RUNS = {'way-out': (['explore.py', 'finish'], {}, 'keeper-none-way-out.json'),
        'bench-full': (['probe.py', 'keeper-bench', '--lock-held'], {'T694_FULL': '1', 'T694_VARIANTS': 'change'}, 'keeper-bench-change-full.json.gz'),
        'r-second': (['probe.py', 'r-second-extra', '--lock-held'], {}, 'r-second-extra-run.json.gz')}


def main():
    running, tries = {}, {}

    def start(name):
        args, env, _ = RUNS[name]
        tries[name] = tries.get(name, 0) + 1
        log = open(OUT / f'long-{name}.log', 'a')
        running[name] = subprocess.Popen([sys.executable, '-B', str(HERE / args[0])] + args[1:], env={**os.environ, **env}, stdout=log, stderr=log, cwd=HERE.parents[1])
        print('started', name, running[name].pid, 'try', tries[name], flush=True)
    for name, (_, _, result) in RUNS.items():
        if not (OUT / result).exists():
            start(name)
    while running:
        time.sleep(30)
        for name, child in list(running.items()):
            if child.poll() is None:
                continue
            print('ended', name, child.returncode, flush=True)
            del running[name]
            if not (OUT / RUNS[name][2]).exists() and tries[name] < 3:
                start(name)
    return 0


if __name__ == '__main__':
    sys.exit(main())
