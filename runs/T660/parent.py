#!/usr/bin/env python3
"""T660/T661: the one process that holds .cache/capture.lock (rule 18) and runs both scripted weeks as its children; a child that ends with its capture gets its record committed and pushed (also
when drive.py ends 3 for a script point never reached). Log: .cache/oracle/T660/parent.log.

    setsid nohup python3 -B runs/T660/parent.py >/dev/null 2>&1 &
"""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / '.cache/oracle'
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LMc4Zj5Fr1odGcbuzL'


def log(text):
    with open(CACHE / 'T660/parent.log', 'a') as f:
        f.write(f"{time.strftime('%H:%M:%S', time.gmtime())} {text}\n")


def publish(task):
    record = f'runs/{task}/run-r0001.json'
    if subprocess.run([sys.executable, '-B', 'runs/T660/record.py', '--task', task], cwd=ROOT).returncode:
        return log(f'record {task} failed')
    subprocess.run(['git', 'add', record], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-qm', f'{task}: the scripted match recorded\n\n{TRAILER}', '--', record], cwd=ROOT, check=True)
    for wait in (5, 15, 45, 0):
        if subprocess.run(['git', 'push', '-q'], cwd=ROOT).returncode == 0:
            return log(f'pushed {task}')
        time.sleep(wait)
    log(f'push {task} failed')


def main():
    (CACHE / 'T660').mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = {}
    for task in ('T660', 'T661'):
        out = CACHE / task / 'run'
        out.mkdir(parents=True, exist_ok=True)
        if not (out / 'match.json.gz').exists():
            running[task] = subprocess.Popen([sys.executable, '-B', 'runs/T660/run.py', '--task', task, '--lock-held'], stdout=open(out / 'out.log', 'a'), stderr=subprocess.STDOUT, cwd=ROOT)
            log(f'start {task} pid {running[task].pid}')
    while running:
        for task, p in list(running.items()):
            if p.poll() is not None:
                log(f'end {task} status {p.returncode}')
                del running[task]
                if (CACHE / task / 'run/match.json.gz').exists():
                    publish(task)
        time.sleep(20)
    log('all done')


if __name__ == '__main__':
    main()
