#!/usr/bin/env python3
"""T667: the Game configuration box (row 17) from the shipped save with Watch off: what each key writes and when, then `WEEKS` weeks with each of the four settings
other than Watch match turned off, against the same weeks untouched.

    python3 runs/T667/config.py --run     private output in .cache/oracle/T667; takes the capture lock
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

OUT = h.ROOT / '.cache/oracle/T667'
ROW, ADDRESS_ROW, GAME_STATE = 17, 0x0020, 144042
SETTINGS = {1: 'watch', 2: 'sacking', 3: 'autosave', 4: 'friendlies', 5: 'autoselect'}      # box row: the setting, byte +0xF2 ... +0xF6 (F229)
WEEKS = 8
OTHER_KEYS = ['Up', 'Down', 'Left', 'Right', 'Home', 'End', 'PgUp', 'PgDn', 'Insert', 'space']


def settings(image):
    return list(image[GAME_STATE + 0xF2:GAME_STATE + 0xF7])


def offsets(a, b):
    return [[i, a[i], b[i]] for i in range(len(a)) if a[i] != b[i]]


def press(o, key, start, steps):
    step = h.press(o, key)
    image = o.image()
    step.update({'row': o.w.g.rd(ADDRESS_ROW, 1), 'changes': offsets(start, image), 'settings': settings(image), 'menu': 'PLAY NEXT GAME' in o.w.g.screen().text()
                 and 'Continue' not in o.w.g.screen().text()})
    steps.append(step)


def go_to(o, row, start, steps):
    import configuration as cfg
    for key in cfg.route(cfg.CONFIG_ROWS, o.w.g.rd(ADDRESS_ROW, 1), row):
        press(o, key, start, steps)


def visit(o, plan):
    """plan: a list of ('to', row) | ('key', name). The box is opened from the main menu first."""
    start, steps = o.image(), []
    h.to_row(o, ROW)
    press(o, 'Return', start, steps)
    for kind, value in plan:
        if kind == 'to':
            go_to(o, value, start, steps)
        else:
            press(o, value, start, steps)
    return {'before': settings(start), 'steps': steps, 'changes': offsets(start, o.image())}


LEAVE_CONTINUE = [('to', 6), ('key', 'Return')]
PLANS = {
    'other-keys': [('key', k) for k in OTHER_KEYS] + [('key', 'Escape')],
    **{f'{name}-continue': [('to', row), ('key', 'Return')] + LEAVE_CONTINUE for row, name in SETTINGS.items()},
    **{f'{name}-escape': [('to', row), ('key', 'Return'), ('key', 'Escape')] for row, name in SETTINGS.items()},
    **{f'{name}-twice': [('to', row), ('key', 'Return'), ('key', 'Return'), ('key', 'Escape')] for row, name in SETTINGS.items()},
}


def weeks(o, tag, files, count=WEEKS):
    out = []
    for n in range(1, count + 1):
        try:
            img, info = o.week()
        except Exception as error:
            out.append({'week': n, 'error': f'{type(error).__name__}: {str(error)[:200]}'})
            break
        (OUT / f'config-{tag}-week{n:02d}.1-0').write_bytes(img)
        written = sorted(name for name, data in o.w.g.files.items() if files.get(name) != h.sha(data))
        files.update({name: h.sha(o.w.g.files[name]) for name in written})
        saved = [name for name in written if h.sha(o.w.g.files[name]) == h.sha(img)]
        out.append({'week': n, 'draws': info['draws'], 'image_sha256': info['image_sha256'], 'files_written': written, 'files_holding_the_state': saved})
        print(tag, 'week', n, info['draws'], written, flush=True)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--long', type=int, help='only the control and Friendlies off, this many weeks (config-long<tag>-*)')
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    o = h.build(h.SAVE)
    if h.sha(o.image()) != h.sha((h.OUT / 'start.1-0').read_bytes()):
        sys.exit('not the start image of the stadium run')
    failed, children = [], {}

    def fork(name, work):
        pid = os.fork()
        if not pid:
            (OUT / f'config-{name}.json').write_text(json.dumps(work()))
            print(name, 'done', flush=True)
            sys.stdout.flush()
            os._exit(0)
        children[pid] = name
        while len(children) >= 4:
            wait()

    def wait():
        pid, status = os.wait()
        name = children.pop(pid)
        if status:
            failed.append(name)

    if a.long:
        for row in (None, 4):
            tag = 'long-control' if row is None else 'long-friendlies'

            def work(row=row, tag=tag):
                doc = visit(o, [('to', row), ('key', 'Return'), ('key', 'Escape')]) if row else {'before': settings(o.image()), 'steps': [], 'changes': []}
                doc['weeks'] = weeks(o, tag, {name: h.sha(data) for name, data in o.w.g.files.items()}, a.long)
                return doc

            fork(f'weeks-{tag}', work)
        while children:
            wait()
        print('failed', failed)
        return 1 if failed else 0
    for name, plan in PLANS.items():
        fork(name, lambda plan=plan: visit(o, plan))
    for row in (None, 2, 3, 4, 5):
        tag = 'control' if row is None else SETTINGS[row]

        def work(row=row, tag=tag):
            doc = visit(o, [('to', row), ('key', 'Return'), ('key', 'Escape')]) if row else {'before': settings(o.image()), 'steps': [], 'changes': []}
            doc['weeks'] = weeks(o, tag, {name: h.sha(data) for name, data in o.w.g.files.items()})
            return doc

        fork(f'weeks-{tag}', work)
    while children:
        wait()
    print('failed', failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
