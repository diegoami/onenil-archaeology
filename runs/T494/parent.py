#!/usr/bin/env python3
"""T494/T478: the one process that holds .cache/capture.lock (rule 18) and runs T478's weeks and the T494 matches as its children. No child takes the lock.

    setsid nohup python3 -B runs/T494/parent.py --first-week 5 --resume-from .cache/oracle/T478/images/week-04-04.1-0 &

T478 runs for the whole time; beside it at most two other children (4 cores, one left free), and none is started with less than 3 GB available. A job whose output exists is skipped, so a restart goes on. Log: .cache/oracle/T494/parent.log.
"""
import argparse
import fcntl
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / '.cache/oracle/T494'
SAVES = ['league8', 'league12-cup-qf', 'interrupted-week-file', 'cup-winner', 'pre-league28', 'league-one-verified']
BESIDE = 2


def available_gb():
    for line in open('/proc/meminfo'):
        if line.startswith('MemAvailable'):
            return int(line.split()[1]) / 1e6


class Adopted:
    """A child of an earlier parent: its end is seen by its PID leaving; its status cannot be read."""

    def __init__(self, pid):
        self.pid, self.returncode = pid, 'unknown (adopted)'

    def poll(self):
        try:
            state = Path(f'/proc/{self.pid}/stat').read_text().rsplit(')', 1)[1].split()[0]
        except FileNotFoundError:
            return 0
        return 0 if state == 'Z' else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--first-week', type=int, required=True)
    ap.add_argument('--resume-from', required=True)
    ap.add_argument('--adopt', action='append', default=[], metavar='NAME:PID', help='a match an earlier parent started and left running: it keeps its slot and is not started again')
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)

    def log(text):
        with open(OUT / 'parent.log', 'a') as f:
            f.write(f"{time.strftime('%H:%M:%S', time.gmtime())} {text}\n")

    def start(name, args):
        log(f'start {name}')
        (OUT / name).mkdir(exist_ok=True)
        return subprocess.Popen([sys.executable, '-B', *args, '--lock-held'], stdout=open(OUT / name / 'out.log', 'a'), stderr=subprocess.STDOUT, cwd=ROOT)

    t478 = start('t478', [str(ROOT / 'runs/T478/capture.py'), '--first-week', str(a.first_week), '--weeks', '9', '--shots', '--snapshot', '--resume-from', a.resume_from])
    # the hooks as they are now (with 2CCD and 2D4B) against week 1 first, then the matches, then one repeat of the first save (no save has a Watch-on reference run)
    jobs = [('prefix', [str(ROOT / 'runs/T478/shots.py'), '--prefix-check', '--draws', '25000'])]
    jobs += [(s, [str(ROOT / 'runs/T494/match.py'), '--save', s]) for s in SAVES]
    jobs += [('repeat-' + SAVES[0], [str(ROOT / 'runs/T494/match.py'), '--save', SAVES[0], '--out', 'repeat-' + SAVES[0]])]
    jobs = [(n, x) for n, x in jobs if n == 'prefix' or not (OUT / n / 'match.json.gz').exists()]
    running = {name: Adopted(int(pid)) for name, pid in (x.rsplit(':', 1) for x in a.adopt)}
    jobs = [(n, x) for n, x in jobs if n not in running and n != 'prefix'] if a.adopt else jobs
    t478_logged = False
    while jobs or running or t478.poll() is None:
        for name, p in list(running.items()):
            if p.poll() is not None:
                log(f'end {name} status {p.returncode}')
                del running[name]
        if t478.poll() is not None and not t478_logged:
            log(f'end t478 status {t478.returncode}')
            t478_logged = True
        while jobs and len(running) < BESIDE and available_gb() > 3:
            name, args = jobs.pop(0)
            running[name] = start(name, args)
        time.sleep(20)
    log('all done')


if __name__ == '__main__':
    main()
