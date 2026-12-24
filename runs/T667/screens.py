#!/usr/bin/env python3
"""T667: the main menu's rows that should write nothing, from the shipped save with Watch off (T658's harness): open, turn pages, leave; the whole saved image,
the draws and the files after every key, then a second opening; a week only where a byte stayed changed. At week 1 and again after `LATER` weeks.

    python3 runs/T667/screens.py --run [--only a,b] [--states early,later]     private output in .cache/oracle/T667; takes the capture lock
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'T658'))
import harness as h  # noqa: E402
import guest  # noqa: E402  (on the path once the harness is imported)

for _name, _code in {'l': 0x26, 'f': 0x21, 'u': 0x16, 'c': 0x2E, 'e': 0x12}.items():
    guest.SCAN.setdefault(_name, _code)
OUT = h.ROOT / '.cache/oracle/T667'
LATER = 10          # weeks played before the second visit: the statistics are locked until league match 4 has been played

# name: (main menu row, keys). After the keys, Escape is pressed while the main menu is not up.
SCENARIOS = {
    'next-opponents': (4, ['Return', 'Right', 'Right', 'Left', 'Down', 'Down', 'Up', 'PgDn', 'PgUp', 'Home', 'End', 'Insert', 'Insert', 'Insert', 'space', 'Down', 'Escape']),
    'league-tables': (8, ['Return', 'Return', 'Return', 'Return', 'Up', 'Down', 'Right', 'Left']),
    'league-results': (9, ['Return', 'Return', 'Return', 'Up', 'Down']),
    'cup-results': (10, ['Return', 'Return', 'Return', 'Up', 'f', 'u', 'c', 'e', 'l']),
    'fixture-list': (12, ['Return', 'PgDn', 'PgDn', 'PgDn', 'PgUp', 'Down', 'Down', 'Right', 'Left', 'Up', 'Home', 'End']),
    'statistics': (13, ['Return', 'Return', 'Down', 'Right']),
    'history': (14, ['Return', 'Down', 'Up', 'Return', 'Down', 'Right', 'Down', 'Left']),
    'seasonal': (15, ['Return', 'space']),
    # the keys of these screens that act: named so that the conditions are runs too
    'next-opponents-bid': (4, ['Return', 'space', 'Return']),
    'fixture-list-watch': (12, ['Return', 'Down', 'Return']),
    'history-squad': (14, ['Return', 'Return', 'space', 'Return']),
}


def menu_up(o):
    return 'PLAY NEXT GAME' in o.w.g.screen().text()


def by_block(rows):
    out = {}
    for block, *_ in rows:
        out[block] = out.get(block, 0) + 1
    return out


def visit(o, row, keys, start):
    steps = []

    def press(key):
        step = h.press(o, key)
        rows = h.diff(start, o.image())
        step.update({'changed': by_block(rows), 'menu': menu_up(o), 'private_text': o.w.g.screen().text()})
        steps.append(step)

    h.to_row(o, row)
    for key in keys:
        press(key)
        if key != 'Return' and menu_up(o):
            break
        if len(steps) == 1 and menu_up(o):      # the row answered with a message over the menu: the next key takes it away
            press('space')
            break
    for _ in range(5):
        if menu_up(o):
            break
        press('Escape')
    return steps


def scenario(o, state, name):
    row, keys = SCENARIOS[name]
    files = {n: h.sha(d) for n, d in o.w.g.files.items()}
    start = o.image()
    out = {'scenario': name, 'state': state, 'row': row, 'steps': visit(o, row, keys, start)}
    end = o.image()
    out['on_main_menu'] = menu_up(o)
    out['changes'] = h.diff(start, end)
    out['files_changed'] = sorted(n for n, d in o.w.g.files.items() if files.get(n) != h.sha(d))
    if name.split('-')[-1] not in ('bid', 'watch', 'squad'):
        again = visit(o, row, keys[:1], end)
        out['reopened_screen'] = again[0]['screen_sha256']
    if out['changes']:
        img, info = o.week()
        control = (OUT / f'control-{state}.1-0').read_bytes()
        out['week'] = {'draws': info['draws'], 'image_sha256': info['image_sha256'], 'changes_from_control': h.diff(control, img)}
    (OUT / f'{state}-{name}.json').write_text(json.dumps(out))
    print(state, name, 'done', by_block(out['changes']), out['files_changed'], out['on_main_menu'], flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--only')
    ap.add_argument('--states', default='early,later')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    if h.sha(o.image()) != h.sha((h.OUT / 'start.1-0').read_bytes()):
        sys.exit('not the start image of the stadium run')
    failed = []
    names = a.only.split(',') if a.only else list(SCENARIOS)
    for state in a.states.split(','):
        if state == 'later':
            for n in range(1, LATER + 1):
                info = o.week()[1]
                print('week', n, info['draws'], flush=True)
        (OUT / f'start-{state}.1-0').write_bytes(o.image())
        pid = os.fork()
        if not pid:
            img, info = o.week()
            (OUT / f'control-{state}.1-0').write_bytes(img)
            (OUT / f'control-{state}.json').write_text(json.dumps({'draws': info['draws'], 'image_sha256': info['image_sha256']}))
            os._exit(0)
        if os.waitpid(pid, 0)[1]:
            sys.exit(f'the control week of {state} failed')
        children, waiting = {}, list(names)
        while waiting or children:
            while waiting and len(children) < 4:
                name = waiting.pop(0)
                pid = os.fork()
                if not pid:
                    scenario(o, state, name)
                    sys.stdout.flush()
                    os._exit(0)
                children[pid] = name
            pid, status = os.wait()
            name = children.pop(pid)
            if status:
                failed.append(f'{state}-{name}')
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
