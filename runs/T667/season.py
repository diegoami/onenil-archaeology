#!/usr/bin/env python3
"""T667: Seasonal history with a season completed. Declared: the week byte of the shipped save (Watch off) set to 0x39, the season's last week (F240), and `y` to
the seasonal-save question (the week loop answers n). Then the list alone, and the list with the viewer.

    python3 runs/T667/season.py --run     private output in .cache/oracle/T667; takes the capture lock
"""
import argparse
import fcntl
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import screens  # noqa: E402

h, OUT = screens.h, screens.OUT
GAME_STATE, LAST_WEEK, HISTORY_ROW = 144042, 0x39, 15
LIST_KEYS = ['Return', 'Up', 'Down', 'Left', 'Right', 'Home', 'End', 'PgUp', 'PgDn']
# the viewer: Return on the list's record, then its menu (seven items, the last Continue): Down to each item and Return, Escape out of the screen it opens
VIEWER = ['Return', 'Return', 'Insert', 'Return', 'Escape', 'Down', 'Return', 'Escape', 'Down', 'Return', 'Escape', 'Down', 'Return', 'Escape', 'Down', 'Return', 'Escape',
          'Down', 'Return', 'Escape', 'Down', 'Return']


def visit(o, keys, start, files):
    steps = []
    h.to_row(o, HISTORY_ROW)
    for key in keys + ['Escape'] * 4:
        if screens.menu_up(o) and steps:
            break
        step = h.press(o, key)
        written = sorted(n for n, d in o.w.g.files.items() if files.get(n) != h.sha(d))
        files.update({n: h.sha(o.w.g.files[n]) for n in written})
        step.update({'changed': screens.by_block(h.diff(start, o.image())), 'menu': screens.menu_up(o), 'files_written': written, 'private_text': o.w.g.screen().text()})
        steps.append(step)
    return steps


def season_end(o):
    """One week from the last week, the seasonal save asked for and answered yes."""
    g = o.w.g
    g.put(o._addr('[DS:D7D2]'), bytes([LAST_WEEK]))
    press, asked = g.press, []

    def declared(*keys):
        text = g.screen().text()
        if keys == ('n',) and 'seasonal information' in text:
            asked.append(g.screen().digest())
            keys = ('y',)
        return press(*keys)

    g.press = declared
    try:
        img, info = o.week()
    finally:
        g.press = press
    return img, info, asked


def scenario(o, name, keys):
    start = o.image()
    files = {n: h.sha(d) for n, d in o.w.g.files.items()}
    out = {'scenario': name, 'steps': visit(o, keys, start, files)}
    end = o.image()
    out['on_main_menu'] = screens.menu_up(o)
    out['changes'] = h.diff(start, end)
    if out['changes']:
        img, info = o.week()
        out['week'] = {'draws': info['draws'], 'image_sha256': info['image_sha256'], 'changes_from_control': h.diff((OUT / 'control-season.1-0').read_bytes(), img)}
    (OUT / f'season-{name}.json').write_text(json.dumps(out))
    print(name, 'done', screens.by_block(out['changes']), out['on_main_menu'], sorted({f for s in out['steps'] for f in s['files_written']}), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    if h.sha(o.image()) != h.sha((h.OUT / 'start.1-0').read_bytes()):
        sys.exit('not the start image of the stadium run')
    before = {n: h.sha(d) for n, d in o.w.g.files.items()}
    img, info, asked = season_end(o)
    written = sorted(n for n, d in o.w.g.files.items() if before.get(n) != h.sha(d))
    (OUT / 'start-season.1-0').write_bytes(img)
    meta = {'declared': [[GAME_STATE, 1, LAST_WEEK]], 'asked': len(asked), 'draws': info['draws'], 'image_sha256': info['image_sha256'], 'files_written': written,
            'week_byte': img[GAME_STATE], 'season_byte': img[GAME_STATE + 1]}
    (OUT / 'season-start.json').write_text(json.dumps(meta))
    print('season', meta, flush=True)
    pid = os.fork()
    if not pid:
        image, week = o.week()
        (OUT / 'control-season.1-0').write_bytes(image)
        os._exit(0)
    if os.waitpid(pid, 0)[1]:
        sys.exit('the control week failed')
    failed = []
    for name, keys in (('list', LIST_KEYS), ('viewer', VIEWER)):
        pid = os.fork()
        if not pid:
            scenario(o, name, keys)
            os._exit(0)
        if os.waitpid(pid, 0)[1]:
            failed.append(name)
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
