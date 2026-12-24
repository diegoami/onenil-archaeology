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
FRIENDLIES, AUTOSELECT, GAME_STATE, CONFIG_ROW, HUMAN = 4, 5, 144042, 0x0020, 130
# name: (start image, box row to turn off or None, weeks, keys at the captain and taker screens, a declared change)
JOBS = {
    'friendlies-on': (W11, None, 2, [], None),
    'friendlies-off': (W11, FRIENDLIES, 2, [], None),
    'free-on': (W11, None, 2, [], 'free'),
    'free-off': (W11, FRIENDLIES, 2, [], 'free'),
    'autoselect-on': (None, None, 2, [], None),
    'autoselect-off': (None, AUTOSELECT, 2, [], None),
    'autoselect-off-stray': (None, AUTOSELECT, 2, ['Down', 'Return', 'Down'], None),      # one key more than the screen takes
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


def hooks(o, log, free=False):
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

    def pair(g):      # 3E63: a pair of the drawn round has passed the level test; [bp-0xA], [bp-0xC] the clubs, [bp+6] the week; the calendar tests follow
        frame = g.reg('ss') * 16 + g.reg('bp')
        a, c, week, round_ = (g.word_at(frame + at) for at in (-0xA, -0xC, 6, -8))
        if HUMAN not in (a, c):
            return
        calendar = g.far(0xD7CA)
        cells = {club: calendar + 0xAE * club + 3 * (week & 0xFF) - 0xB0 for club in (a, c)}
        marks = {club: g.mem(cell, 1)[0] for club, cell in cells.items()}
        log('pair-of-the-human', a=a, c=c, week=week & 0xFF, round=round_, calendar=[marks[a], marks[c]])
        if free:      # declared: the two clubs' week is emptied, so the pairing reaches the friendly's test
            for club, cell in cells.items():
                if marks[club]:
                    log('declared-free', club=club, week=week & 0xFF, was=marks[club])
                    g.put(cell, bytes(1))

    from unicorn import UC_HOOK_MEM_WRITE
    address = g.far(0xDCC0) + 0x17      # F423's byte: block [DS:DCC0] offset 0x17

    def written(uc, access, at, size, value, data):
        frames, bp, ss = [], g.reg('bp'), g.reg('ss') * 16
        for _ in range(4):      # the far frames above the writer: [bp] the caller's bp, [bp+2] IP, [bp+4] CS
            caller, ip, cs = (g.word_at(ss + bp + 2 * i) for i in range(3))
            frames.append(g.image_address(cs, ip))
            bp = caller
        log('byte-17-written', where=g.where(), value=value & 0xFF, size=size, frames=frames)

    g.mu.hook_add(UC_HOOK_MEM_WRITE, written, begin=address, end=address)
    g.code_hook('1B55:3D6D', pairing)
    g.code_hook('1B55:3E63', pair)
    g.code_hook('1B55:3CE5', ask)
    g.code_hook('1B55:3D69', answered)      # after MOV AL, the routine's answer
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
    out['setting_bytes'] = list(o.image()[GAME_STATE + 0xF2:GAME_STATE + 0xF7])
    out['changes_before_the_week'] = h.diff(start, o.image())
    hooks(o, log, change == 'free')
    state = {}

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
        if what == 'pick' and picks and state.get('picked') != o.w.draws:      # once a screen: a second queueing would leave keys over for the match
            state['picked'] = o.w.draws
            g.press(*picks)
        elif what == 'pick' and picks:
            pass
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
