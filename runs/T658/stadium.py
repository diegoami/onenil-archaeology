#!/usr/bin/env python3
"""T658: stadium work from the cash flow (1B55:38EF, 2DB9, 2B43), then weeks, against the same weeks without it.

    python3 runs/T658/stadium.py --run [--weeks 6]     from the shipped save with Watch off; one forked process per scenario; private output in .cache/oracle/T658; takes the capture lock

Keys go to the program's own queue at the main menu: the bar to row 18 (cash flow), Return; Insert opens the stadium work; Right adds a unit of 1,000 seats, Return buys, any key leaves the message.
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402

BUY = ['Insert', 'Right', 'Right', 'Return', 'space']          # three units
SCENARIOS = {'control': None, 'look': ['Return'], 'insert-escape': ['Insert', 'Escape'], 'buy': BUY, 'buy-visits': BUY, 'buy-insert': BUY}


def visit(o, keys):
    """Main menu -> cash flow -> the keys."""
    steps = h.to_row(o, 18) + [h.press(o, 'Return')]
    return steps + [h.press(o, k) for k in keys]


def scenario(o, name, weeks):
    start = o.image()
    out = {'scenario': name, 'keys': SCENARIOS[name], 'before': h.stadium(o), 'overdraft_before': h.money(o), 'weeks': []}
    if SCENARIOS[name] is not None:
        out['steps'] = visit(o, SCENARIOS[name])
        out['after_visit'] = {'stadium': h.stadium(o), 'image_sha256': h.sha(o.image()), 'changes': h.diff(start, o.image())}
        (h.OUT / f'{name}-visit.1-0').write_bytes(o.image())
    if name == 'buy-insert':          # Insert while the work goes on: the weeks left are shown
        before = o.image()
        steps = visit(o, ['Insert', 'space'])
        out['insert_in_progress'] = {'steps': steps, 'stadium': h.stadium(o), 'changes': h.diff(before, o.image())}
        (h.OUT / f'stadium-{name}.json').write_text(json.dumps(out))
        print(name, 'done', out['insert_in_progress']['stadium']['weeks_left'], flush=True)
        return
    if name == 'buy-visits':
        out['visits'] = []
        while h.stadium(o)['weeks_left'] > 2:
            before = o.image()
            steps = visit(o, ['Return'])
            out['visits'].append({'draws': sum(s['draws'] for s in steps), 'weeks_left': h.stadium(o)['weeks_left'], 'changes': len(h.diff(before, o.image()))})
        out['after_visits'] = {'stadium': h.stadium(o), 'image_sha256': h.sha(o.image()), 'changes': h.diff(start, o.image())}
        done = 0
        while done < 1 or len(out['weeks']) < 2:                 # to the end of the work and one week after
            out['weeks'].append(h.week(o, name))
            if out['weeks'][-1]['stadium']['weeks_left'] == 0:
                done += 1
            if done == 1 and len(out['weeks']) >= 1 and out['weeks'][-1]['stadium']['weeks_left'] == 0:
                out['weeks'].append(h.week(o, name))
                break
    else:
        for _ in range(1 if name == 'insert-escape' else weeks):
            out['weeks'].append(h.week(o, name))
    (h.OUT / f'stadium-{name}.json').write_text(json.dumps(out))
    print(name, 'done', [w['stadium']['weeks_left'] for w in out['weeks']], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--weeks', type=int, default=6)
    ap.add_argument('--only')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    (h.OUT / 'start.1-0').write_bytes(o.image())
    print('start', h.sha(o.image()), h.stadium(o), flush=True)
    names = a.only.split(',') if a.only else list(SCENARIOS)
    children = {}
    for name in names:
        while len(children) >= 4:
            pid, status = os.wait()
            children.pop(pid)
        pid = os.fork()
        if not pid:
            scenario(o, name, a.weeks)
            sys.stdout.flush()
            os._exit(0)
        children[pid] = name
    failed = []
    while children:
        pid, status = os.wait()
        name = children.pop(pid)
        if status:
            failed.append(name)
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
