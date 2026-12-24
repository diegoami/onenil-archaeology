#!/usr/bin/env python3
"""T670 (F665): the squad screen's actions and the team's tactics from the main menu (needs the private cache; takes
the capture lock).

    python3 runs/T670/observe.py SCRATCH STEM VISIT ...     write STEM-rNNNN.json (append-only)

The method of T657: the shipped save, Watch match off (switched off through the program's own screen), keys as the
program's codes put in its queue at `24BC:0C17` (the first directly), then one week. Here every wait also records
what the saved image changed since the wait before, so a write is placed at its key."""
import fcntl
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t670_t657', ROOT / 'runs/T657/observe.py')
T657 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T657)

ESC, RETURN, DOWN, SPACE = T657.ESC, T657.RETURN, T657.DOWN, T657.SPACE
LOWER_R, UPPER_R, C, T = ord('r'), ord('R'), ord('C'), ord('T')
at = T657.at                                        # Space (the squad list) and Down to the row

# the declared change for the under-18 cases: the age byte of the player in row 5 (player 2585), 25 to 17
YOUNG = {'player': 2585, 'offset': 1, 'from': 25, 'to': 17}


def swap(a, b):
    """Return on row a, Down to row b, Return, Esc."""
    return at(a) + [RETURN] + [DOWN] * (b - a) + [RETURN, ESC]


def tactics(row, returns=1):
    """`T` on the main menu, Down to the row, Return, Esc."""
    return [T] + [DOWN] * (row - 1) + [RETURN] * returns + [ESC]


VISITS = {
    'none': ([], None),
    'squad-look': ([SPACE, ESC], 'none'),
    # 1. exchanges
    'swap-2-3': (swap(2, 3), 'squad-look'),                     # inside the eleven
    'swap-10-12': (swap(10, 12), 'squad-look'),                 # one of the eleven and one of the bench
    'swap-1-2': (swap(1, 2), 'squad-look'),                     # the goalkeeper and the next
    'swap-15-20': (swap(15, 20), 'squad-look'),                 # onto an empty row
    'pick-empty': (at(20) + [RETURN, ESC], 'squad-look'),
    # reposition and club position
    'r-row5': (at(5) + [LOWER_R, ESC], 'squad-look'),
    'R-row5': (at(5) + [UPPER_R, ESC], 'squad-look'),
    'r-keeper': (at(1) + [LOWER_R, SPACE, ESC], 'squad-look'),
    'club-position': (at(5) + [LOWER_R, C, ESC], 'r-row5'),
    'young-none': ([], None),
    'young-look': ([SPACE, ESC], 'young-none'),
    'young-r': (at(5) + [LOWER_R, ESC], 'young-look'),
    'young-club-position': (at(5) + [LOWER_R, C, ESC], 'young-r'),
    # 2. the team's tactics
    'tactics-look': ([T, ESC], 'none'),
    'tactics-row1': (tactics(1), 'tactics-look'),
    'tactics-row4': (tactics(4), 'tactics-look'),
    'tactics-row8': (tactics(8), 'tactics-look'),
    'tactics-row8-twice': (tactics(8, 2), 'tactics-look'),
}


def image(name):
    raw = T657.shipped()
    if not name.startswith('young-'):
        return raw
    at_byte = 0
    for destination, size in T657.save.BLOCKS:
        if destination == '[DS:D7BA]':
            break
        at_byte += size
    at_byte += 8 * YOUNG['player'] + YOUNG['offset']
    assert raw[at_byte] == YOUNG['from']
    return raw[:at_byte] + bytes([YOUNG['to']]) + raw[at_byte + 1:]


def run(name, out):
    import configuration
    import oracle
    o = oracle.Oracle(image(name), team_policy=T657.POLICY)
    g = o.w.g
    if o.image()[T657.WATCH]:
        configuration.set_watch(o, 0)
    assert o.image()[T657.WATCH] == 0
    start, ds = o.w.draws, g.DS * 16
    todo, keys = list(VISITS[name][0]), []
    before = o.image()
    last = [before]

    def note():
        now = o.image()
        found = T657.differing(last[0], now)
        last[0] = now
        return found

    def give():
        if keys:
            keys[-1]['changes'] = note()               # what the key before wrote, up to this wait
        keys.append({'key': todo[0], 'draws': o.w.draws - start, 'screen_sha256': g.screen().digest()})
        g.put(ds + T657.QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + T657.QUEUE, todo.pop(0).to_bytes(2, 'little'))

    def waits(g):
        if todo and not g.word_at(ds + T657.QUEUE_COUNT):
            give()

    g.code_hook('24BC:0C17', waits)
    if todo:
        give()
        assert g.run(max_steps=600_000_000), 'no key wait at the end of the visit'
    text = g.screen().text()
    assert not todo, f'keys left: {todo}'
    assert 'PLAY NEXT GAME' in text and 'SPACEBAR-Squad' in text, 'the visit does not end at the main menu'
    after = o.image()
    if keys:
        keys[-1]['changes'] = note()
    result = {'keys': keys, 'draws': o.w.draws - start, 'start_image_sha256': T657.sha(before),
              'image_sha256': T657.sha(after), 'changes': T657.differing(before, after),
              'unsupported': len(g.unsupported)}
    (out / f'{name}.after').write_bytes(after)
    o.draws_before = o.w.draws
    week, info = o.week()
    (out / f'{name}.week').write_bytes(week)
    result['week'] = {k: info[k] for k in ('week', 'draws', 'result', 'unsupported', 'image_sha256',
                                           'team_selections')}
    (out / f'{name}.json').write_text(json.dumps(result))


def main():
    out, stem, names = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    running = []
    for name in names:
        while len(running) >= 4:
            running.remove(os.wait()[0])
        pid = os.fork()
        if pid == 0:
            run(name, out)
            sys.stdout.flush()
            os._exit(0)
        running.append(pid)
    while running:
        running.remove(os.wait()[0])
    record = {'schema': 'onenil-arch/t670-visits/1', 'image': 'the shipped SAVE1.1-0, or a declared copy of it',
              'image_sha256': T657.sha(T657.shipped()), 'policy': T657.POLICY, 'visits': {}}
    for name in names:
        visit = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        control = VISITS[name][1]
        if control:
            visit['control'] = control
            mine, other = out / f'{name}.after', out / f'{control}.after'
            if mine.exists() and other.exists():
                visit['against_control_after_visit'] = T657.differing(other.read_bytes(), mine.read_bytes())
            mine, other = out / f'{name}.week', out / f'{control}.week'
            if mine.exists() and other.exists():
                tables = {}
                for table, *_ in T657.differing(other.read_bytes(), mine.read_bytes()):
                    tables[table] = tables.get(table, 0) + 1
                visit['against_control_after_week'] = tables
        visit['declared_keys'] = VISITS[name][0]
        if name.startswith('young-'):
            visit['image_change'] = dict(YOUNG, save_sha256=T657.sha(image(name)))
        record['visits'][name] = visit
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
