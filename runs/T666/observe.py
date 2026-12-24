#!/usr/bin/env python3
"""T666: the screens a human gets between the end of a drawn cup match and the first kick of its shoot-out.

    python3 runs/T666/observe.py        write waits-rNNNN.json (append-only; takes the capture lock)

It resumes T397's private checkpoint (`.cache/T397/`: league16's week-37 final forced level, the declared
intervention of `runs/T397/trial.py`; taken at a key wait before `8434`), plays with the week's own key rules (Escape
at a screen they do not know) and notes every key wait up to the first kick (`0AB9:8354`): the routines entered since
the wait before, the draw count, a tag of what the screen says (no text of the original is recorded), the key."""
import fcntl
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / p) for p in ('runs/T397', 'runtime/emul', 'runtime/driver', 'tools/data')]

SEED = 1
ROUTINES = {'0AB9:CBF0': 'CBF0', '0AB9:D5D6': 'D5D6', '0AB9:E0F4': 'E0F4', '0AB9:8434': '8434', '0AB9:847B': '847B',
            '0AB9:8256': '8256', '0AB9:7EF0': '7EF0', '0AB9:8354': '8354'}
# (tag, words looked for on the screen)
SAYS = (('make-substitution', 'MAKE SUBSTITUTION'), ('play-game', 'PLAY GAME'), ('shoot-out-message', 'penalty shoot out'),
        ('order', 'select the order'), ('esc-exit', 'Esc-exit'), ('esc-undo', 'Esc-undo'), ('any-key', 'hit any key'))


class FirstKick(Exception):
    pass


def main():
    import checkpoint
    import match
    import shootout
    import trial
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    events = []
    week = checkpoint.restore(checkpoint.read_private(shootout.CKPT), match.Week, events)
    g = week.g
    g.put(g.DS * 16 + trial.SEED_AT, SEED.to_bytes(2, 'little'))
    trial.make_hooks(g, {'events': [], 'cur': {'club': 130, 'week': 37}}, shootout.FORCE, SEED)
    entered, waits = [], []

    def enter(name):
        def hook(g):
            entered.append([name, week.draws])
            if name == '8354':
                raise FirstKick
        return hook

    def wait(g):
        screen = g.screen()
        text = screen.text()
        if waits and not entered and waits[-1]['screen_sha256'] == screen.digest():
            return                                              # the same wait, polled again
        waits.append({'entered': list(entered), 'draws': week.draws, 'screen_sha256': screen.digest(),
                      'says': [tag for tag, words in SAYS if words in text],
                      'read_by': g.image_address(g.stack_word(2), g.stack_word(0))})
        entered.clear()

    for address, name in ROUTINES.items():
        g.code_hook(address, enter(name))
    g.code_hook('24BC:0C17', wait)

    def keys(screen, text, highlighted):
        if 'select the order' in text:
            return ['Return']
        if 'Esc-exit' in text:
            return ['Escape']
        return None

    week.screen_keys = keys
    seen = [0]

    def boundary(w):
        given = [e for e in events if e.get('kind') == 'screen']
        for event in given[seen[0]:]:
            for row in reversed(waits):
                if row['screen_sha256'] == event['digest'] and 'key' not in row:
                    row['key'] = event.get('action')
                    break
        seen[0] = len(given)

    try:
        week.play(max_screens=600, on_boundary=boundary)
        raise SystemExit('the week ended before a kick')
    except FirstKick:
        boundary(week)
    record = {'schema': 'onenil-arch/t666-waits/1', 'checkpoint_sha256': hashlib.sha256(shootout.CKPT.read_bytes()).hexdigest(),
              'seed': SEED, 'waits': waits, 'first_kick_after': entered}
    n = 1
    while (HERE / f'waits-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'waits-r{n:04d}.json', 'x') as out:
        json.dump(record, out, indent=1)
        out.write('\n')


if __name__ == '__main__':
    main()
