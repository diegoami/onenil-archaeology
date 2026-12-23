#!/usr/bin/env python3
"""T638: the one process that holds .cache/capture.lock (rule 18) and runs the three watched weeks as its children; a landed run's record is committed and pushed. A run with its output is skipped,
so a restart goes on (each run from its snapshot). No run starts with less than 3 GB available. Log: .cache/oracle/T638/parent.log.

    setsid nohup python3 -B runs/T638/parent.py >/dev/null 2>&1 &
"""
import fcntl
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '.cache/oracle/T638'
TRAILER = 'Co-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01DzM9LMc4Zj5Fr1odGcbuzL'


def available_gb():
    for line in open('/proc/meminfo'):
        if line.startswith('MemAvailable'):
            return int(line.split()[1]) / 1e6


def log(text):
    with open(OUT / 'parent.log', 'a') as f:
        f.write(f"{time.strftime('%H:%M:%S', time.gmtime())} {text}\n")


def publish(run):
    record = f'runs/T638/run-{run}-r0001.json'
    if subprocess.run([sys.executable, '-B', 'runs/T638/record.py', '--record', run], cwd=ROOT).returncode:
        return log(f'record {run} failed')
    subprocess.run(['git', 'add', record], cwd=ROOT, check=True)
    subprocess.run(['git', 'commit', '-qm', f'T638: run {run} recorded\n\n{TRAILER}', '--', record], cwd=ROOT, check=True)
    for wait in (5, 15, 45, 0):
        if subprocess.run(['git', 'push', '-q', '-u', 'origin', 'claude/t638-watched-weeks'], cwd=ROOT).returncode == 0:
            return log(f'pushed {run}')
        time.sleep(wait)
    log(f'push {run} failed')


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    jobs = [r for r in 'ABC' if not (OUT / r / 'match.json.gz').exists()]
    running = {}
    while jobs or running:
        for run, p in list(running.items()):
            if p.poll() is not None:
                log(f'end {run} status {p.returncode}')
                del running[run]
                if p.returncode == 0:
                    publish(run)
        while jobs and available_gb() > 3:
            run = jobs.pop(0)
            (OUT / run).mkdir(exist_ok=True)
            running[run] = subprocess.Popen([sys.executable, '-B', 'runs/T638/match.py', '--run', run, '--lock-held'], stdout=open(OUT / run / 'out.log', 'a'), stderr=subprocess.STDOUT, cwd=ROOT)
            log(f'start {run} pid {running[run].pid}')
            time.sleep(60)      # let it take its memory before the next is measured
        time.sleep(20)
    log('all done')


if __name__ == '__main__':
    main()
