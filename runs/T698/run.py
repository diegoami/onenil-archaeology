#!/usr/bin/env python3
"""T698 (F693): selling and releasing a player at the half-time team screen of a watched match.

    python3 runs/T698/run.py --run

The week-7 image (the shipped save, Watch off to week 7) with Watch match on, week 8 played once to the call of the half-time team screen (`0AB9:7E4C`); there the process
forks, one child a scenario, so that only the second half is played twice. A child gives its keys at the screen's waits, then the loop's usual answers go on to the week's
end. A and B play the week out; the two `F` runs stop after their keys. Records `runs/T698/<name>-r0001.json`; images under `.cache/oracle/T698`."""
import argparse
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
import guest  # noqa: E402
import save  # noqa: E402

IMAGE = ROOT / '.cache/oracle/T641/off-week-07.1-0'
IMAGE_SHA = 'aa118b459585056b0c104fc2fa00d35805d02387d405adf654a307c31687b3fd'
OUT = ROOT / '.cache/oracle/T698'
POLICY = 'first-eligible-remaining-v2'
CURSOR = 0x037E
# the harness's tables lack these letters; their scan codes and BIOS words
LETTERS = {'s': (0x1F, 0x1F73), 'f': (0x21, 0x2166)}
# name: (the keys at the team screen's waits, whether the week is played out)
SCENARIOS = {'A': (['space', 's', 'n', 'Escape', 'Return'], True), 'B': (['space', 's', 'y', 'space', 'Escape', 'Return'], True),
             'release-on-the-squad-page': (['space', 'f', 'Escape', 'Return'], False), 'release-in-the-player-panel': (['space', 'space', 'f', 'Escape', 'Escape', 'Return'], False)}


def sha(b):
    return hashlib.sha256(bytes(b)).hexdigest()


def blocks():
    out, at = {}, 0
    for dest, size in save.BLOCKS:
        out[dest] = (at, size)
        at += size
    return out


def facts(g):
    """What stands at a key wait: the last row as words of this task, the list's cursor, and a digest of the screen."""
    text = g.screen().text()
    rows = [r.strip() for r in text.splitlines() if r.strip()]
    bottom = rows[-1] if rows else ''
    message = next((tag for key, tag in (('Sell ', 'the sale question'), ('transfer market', 'placed on the market message'), ('Get rid of', 'the release question'),
                                         ('hit any key', 'another message')) if key in bottom), '')
    return {'message': message, 'cursor': g.rd(CURSOR, 1), 'menu_stands': 'PLAY GAME' in text, 'screen_sha256': g.screen().digest()}


def child(o, name):
    keys, play_out = SCENARIOS[name]
    g = o.w.g
    log, queue, out = [], list(keys), {'task': 'T698', 'scenario': name, 'keys': keys, 'start_image_sha256': IMAGE_SHA, 'watch': 1, 'team_policy': POLICY,
                                       'minutes_left': g.rd(0xD0AE), 'draws_at_the_screen': o.w.draws, 'image_at_the_screen_sha256': sha(o.image())}
    before = o.image()
    path = HERE / f'{name}-r0001.json'

    def write():
        out['waits'] = log
        with open(path, 'x') as f:
            f.write(json.dumps(out, separators=(',', ':')) + '\n')

    def wait(g):
        if not queue or g.scancodes or g.image_address(g.stack_word(2), g.stack_word(0)) != guest.READKEY_LOOP:
            return
        log.append({**facts(g), 'key': queue[0]})
        g.press(queue.pop(0))

    def back(g):
        if 'returned' in out:
            return
        now = o.image()
        out['returned'] = True
        out['keys_left'] = len(queue)
        out['changed_at_the_screen'] = [[d, i, before[a + i], now[a + i]] for d, (a, size) in blocks().items() for i in range(size) if before[a + i] != now[a + i]]
        if not play_out:
            write()
            os._exit(0)

    g.code_hook(guest.KEYPRESSED, wait)
    g.code_hook('0AB9:7E4F', back)
    o.pending = (out, log, queue, write, play_out)


def run():
    import oracle
    import configuration as cfg
    for letter, (scan, word) in LETTERS.items():
        guest.SCAN[letter], guest.KEYS[letter] = scan, word
    raw = IMAGE.read_bytes()
    assert sha(raw) == IMAGE_SHA
    OUT.mkdir(parents=True, exist_ok=True)
    o = oracle.Oracle(raw, team_policy=POLICY)
    cfg.set_watch(o, 1)
    forked = []

    def interval(g):
        if forked:
            return
        forked.append(1)
        # the two short runs first, one at a time; then A and B side by side: a watched half takes hours
        running = {}
        for name in sorted(SCENARIOS, key=lambda n: SCENARIOS[n][1]):
            if (HERE / f'{name}-r0001.json').exists():
                continue
            pid = os.fork()
            if not pid:
                forked.append(name)
                child(o, name)
                return
            running[pid] = name
            if not SCENARIOS[name][1]:
                _, status = os.waitpid(pid, 0)
                print(running.pop(pid), 'exit', status, flush=True)
        while running:
            pid, status = os.wait()
            print(running.pop(pid), 'exit', status, flush=True)
        os._exit(0)

    o.w.g.code_hook('0AB9:7E4C', interval)
    info = None
    try:
        _, info = o.week()
    except BaseException as error:  # noqa: BLE001
        if len(forked) < 2:
            raise
        o.pending[0]['error'] = f'{type(error).__name__}: {str(error)[:300]}'
    if len(forked) < 2:
        sys.exit('no half-time team screen in this week')
    out, log, queue, write, _ = o.pending
    name = forked[1]
    if info:
        image = o.image()
        (OUT / f'{name}.1-0').write_bytes(image)
        out.update(draws=info['draws'], image_sha256=info['image_sha256'], result=info['result'], actions=info['actions'], team_selections=info['team_selections'])
    write()
    os._exit(0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', action='store_true', required=True)
    ap.parse_args()
    # the lock of rule 18 is held by this session's T692 supervisor when it runs; else it is taken here
    lock = open(ROOT / '.cache/capture.lock', 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('the capture lock is held by T692 of this session: running beside it', flush=True)
    run()


if __name__ == '__main__':
    main()
