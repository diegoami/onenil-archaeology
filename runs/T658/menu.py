#!/usr/bin/env python3
"""T658: the transfer market (01EF:0EA4), the scout (01EF:1569), the watch mark (1B55:42D7) and the job application (0006:01D0) from the main menu, each followed by a week.

    python3 runs/T658/menu.py --run [--only a,b]     from the shipped save with Watch off; one forked process per scenario; private output in .cache/oracle/T658; takes the capture lock

The week without any action is the stadium run's control (stadium.py, same start image): control-01.1-0.
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import harness as h  # noqa: E402

MARKET, SCOUT, FIXTURES, OTHERS = 5, 6, 11, 16           # rows of the main menu (DS:00E0)
TO_NORWICH = ['Return', 'Right', 'Down', 'Down', 'Down', 'Return']          # Other teams, the next division, the fourth club, apply
SCENARIOS = {
    'market-look': (MARKET, ['Return', 'Escape']),
    'market-next-league': (MARKET, ['Return', 'Right', 'Escape']),
    'market-browse': (MARKET, ['Return', 'Down', 'Down', 'Escape']),
    'market-bid-abort': (MARKET, ['Return', 'Return', 'Escape', 'Escape']),
    'market-offer-abort': (MARKET, ['Return', 'Return', 'Return', 'Escape', 'Escape', 'Escape']),
    'market-buy': (MARKET, ['Return'] * 8 + ['space', 'Escape', 'Escape']),          # bid, the value offered, the contract as proposed, the list, the main menu
    'scout-look': (SCOUT, ['Return', 'Escape']),
    'scout-toggle': (SCOUT, ['Return', 'Left', 'Return', 'Escape']),
    'scout-search': (SCOUT, ['Return', 'Return', 'Escape', 'Escape']),
    'watch-look': (FIXTURES, ['Return', 'Escape']),
    'watch-set': (FIXTURES, ['Return', 'Down', 'Return', 'Escape']),
    'watch-set-clear': (FIXTURES, ['Return', 'Down', 'Return', 'Return', 'Escape']),
    'teams-look': (OTHERS, ['Return', 'Escape']),
    'job-refused': (OTHERS, ['Return', 'Down', 'Return', 'space', 'Escape']),
    'job-declined': (OTHERS, TO_NORWICH + ['n', 'Escape']),
    'job-taken': (OTHERS, TO_NORWICH + ['y', 'space', 'Escape']),
}


def scenario(o, name):
    row, keys = SCENARIOS[name]
    start = o.image()
    out = {'scenario': name, 'row': row, 'keys': keys, 'steps': []}
    out['steps_to_row'] = [s['key'] for s in h.to_row(o, row)]
    for key in keys:
        before = o.image()
        step = h.press(o, key)
        step['changed_bytes'] = len(h.diff(before, o.image()))
        out['steps'].append(step)
        if not out.get('main_menu_again') and 'PLAY NEXT GAME' in o.w.g.screen().text() and key == 'Escape':
            out['main_menu_again'] = len(out['steps'])
    after = o.image()
    out['on_main_menu'] = 'PLAY NEXT GAME' in o.w.g.screen().text()
    out['changes'] = h.diff(start, after)
    out['image_sha256'] = h.sha(after)
    out['club'] = o.w.g.rd(0xDCBA, 1)
    (h.OUT / f'{name}-visit.1-0').write_bytes(after)
    try:
        img, info = o.week()
        control = (h.OUT / 'control-01.1-0').read_bytes()
        out['week'] = {'week': img[144042], 'draws': info['draws'], 'image_sha256': info['image_sha256'], 'changes_from_control': h.diff(control, img)}
        (h.OUT / f'{name}-{img[144042]:02d}.1-0').write_bytes(img)
    except Exception as error:
        out['week_error'] = f'{type(error).__name__}: {str(error)[:200]}'
        out['week_error_screen'] = o.w.g.screen().digest()
    (h.OUT / f'menu-{name}.json').write_text(json.dumps(out))
    print(name, 'done', len(out['changes']), out.get('week', {}).get('draws'), out.get('week_error'), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--only')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    h.OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    if h.sha(o.image()) != h.sha((h.OUT / 'start.1-0').read_bytes()):
        sys.exit('not the start image of the stadium run')
    names = a.only.split(',') if a.only else list(SCENARIOS)
    children, failed = {}, []
    while names or children:
        while names and len(children) < 4:
            name = names.pop(0)
            pid = os.fork()
            if not pid:
                scenario(o, name)
                sys.stdout.flush()
                os._exit(0)
            children[pid] = name
        pid, status = os.wait()
        name = children.pop(pid)
        if status:
            failed.append(name)
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
