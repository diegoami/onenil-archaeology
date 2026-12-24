#!/usr/bin/env python3
"""T675: Friendlies (+F5) and Auto player select (+F6), on and off, with the routines that read them hooked.

    python3 runs/T675/settings.py --run JOB [JOB ...]     private output in .cache/oracle/T675; takes the capture lock; the jobs run in forked processes

Every job starts from a saved image (or the shipped save with Watch off), sets the configuration box's row through the original's own keys, and plays weeks.
Declared: every timed delay's length is set to 0 as it starts (24BC:19A6, F614: it runs out with no key either way; checked by the draws in waits.py), except at a
captain or taker screen in a job with `pick` keys, where the keys are queued into the delay.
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

OUT = h.ROOT / '.cache/oracle/T675'
W11 = h.ROOT / '.cache/oracle/T667/config-long-control-week11.1-0'      # runs/T667/config.py --long: the shipped career after 11 weeks, Watch off
FRIENDLIES, AUTOSELECT, GAME_STATE, CONFIG_ROW = 4, 5, 144042, 0x0020
# name: (start image, box row to turn off or None, weeks, keys at the captain and taker screens, a declared change)
JOBS = {
    'friendlies-on': (W11, None, 2, [], None),
    'friendlies-off': (W11, FRIENDLIES, 2, [], None),
    'autoselect-on': (None, None, 2, [], None),
    'autoselect-off': (None, AUTOSELECT, 2, [], None),
    'autoselect-off-picks': (None, AUTOSELECT, 2, ['Down', 'Return'], None),
}


def turn_off(o, row):
    """The box from the main menu: to `row`, Return (the toggle), Escape."""
    import configuration as cfg
    h.to_row(o, cfg.GAME_CONFIGURATION)
    steps = [h.press(o, 'Return')]
    steps += [h.press(o, key) for key in cfg.route(cfg.CONFIG_ROWS, o.w.g.rd(CONFIG_ROW, 1), row)]
    steps += [h.press(o, 'Return'), h.press(o, 'Escape')]
    return steps


def hooks(o, log):
    g = o.w.g

    def stack(n):
        return [g.word_at(g.reg('ss') * 16 + g.reg('sp') + 2 * i) for i in range(n)]

    def pairing(g):
        log('pairing', week=stack(3)[2] & 0xFF)                    # far, retf 2

    def ask(g):
        _, c, b, a = stack(4)                                       # near, ret 6: a, b (clubs) and the week pushed in this order
        log('friendly-asked', a=a & 0xFF, c=b & 0xFF, week=c & 0xFF)

    def answered(g):
        log('friendly-answer', answer=g.reg('ax') & 0xFF)

    def booked(g):
        log('captain-or-taker', mode=stack(2)[1] & 0xFF, club=stack(3)[2] & 0xFF)

    g.code_hook('1B55:3D6D', pairing)
    g.code_hook('1B55:3CE5', ask)
    g.code_hook('1B55:3D66', answered)
    g.code_hook('0AB9:B6BD', booked)


def job(name):
    image, row, weeks, picks, change = JOBS[name]
    o = h.build(image or h.SAVE)
    g = o.w.g
    events, path = [], OUT / f'{name}.json'
    out = {'job': name, 'start_image_sha256': h.sha(o.image()), 'turned_off': row, 'weeks': [], 'events': events}

    def log(kind, **facts):
        events.append({'kind': kind, 'week': len(out['weeks']) + 1, 'draws': o.w.draws, **facts} if 'week' not in facts
                      else {'kind': kind, 'run_week': len(out['weeks']) + 1, 'draws': o.w.draws, **facts})

    start = o.image()
    if row:
        turn_off(o, row)
    if change:
        change(o)
    out['setting_bytes'] = list(o.image()[GAME_STATE + 0xF2:GAME_STATE + 0xF7])
    out['changes_before_the_week'] = h.diff(start, o.image())
    hooks(o, log)
    def delay(g):
        stack = g.reg('ss') * 16 + g.reg('sp')
        screen = g.screen()
        text = screen.text()
        if 'SUBSTITUTION OPPORTUNITY' in text:
            what = 'notice'
        elif any(word in text for word in ('CAPTAIN', 'CORNER', 'PENALTY', 'FREE KICK', 'GOAL KICK')) and 'select' in text.lower():
            what = 'pick'
        else:
            what = 'other'
        facts = {'what': what, 'ticks_word': g.word_at(stack + 4), 'screen_sha256': screen.digest()}
        if what == 'pick':
            facts['private_text'] = text
        log('delay', **facts)
        if what == 'pick' and picks:
            g.press(*picks)
        else:
            g.put(stack + 4, bytes(2))

    g.code_hook('24BC:19A6', delay)
    for n in range(1, weeks + 1):
        try:
            img, info = o.week()
        except Exception as error:
            out['week_error'] = {'week': n, 'error': f'{type(error).__name__}: {str(error)[:200]}', 'private_screen': g.screen().text()}
            break
        (OUT / f'{name}-week{n}.1-0').write_bytes(img)
        out['weeks'].append({'week': n, 'week_byte': img[GAME_STATE], 'draws': info['draws'], 'image_sha256': info['image_sha256']})
        path.write_text(json.dumps(out))
        print(name, 'week', n, info['draws'], len(events), flush=True)
    path.write_text(json.dumps(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', nargs='+', choices=list(JOBS), required=True)
    a = ap.parse_args()
    lock = open(h.ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    OUT.mkdir(parents=True, exist_ok=True)
    children, failed, waiting = {}, [], list(a.run)
    while waiting or children:
        while waiting and len(children) < 4:
            name = waiting.pop(0)
            pid = os.fork()
            if not pid:
                job(name)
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
