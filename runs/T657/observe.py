#!/usr/bin/env python3
"""T657 (F652): the player's own actions at the main menu, as runs of the original (needs the private cache; takes
the capture lock).

    python3 runs/T657/observe.py SCRATCH STEM VISIT ...    write STEM-rNNNN.json (append-only)

The image is the save shipped with the game, loaded into the pinned post-load state (`runtime/emul/oracle.py`), Watch
match off. A visit is a list of the program's key codes, given through its own queue at the key reader `24BC:0C17`
(the first one put there directly: the main menu is already waiting). For each key: the draws so far and the digest of
the screen that waits for it. Then one week (`Oracle.week`). Images stay in SCRATCH."""
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
sys.dont_write_bytecode = True
import save  # noqa: E402

POLICY = 'first-eligible-remaining-v2'
QUEUE_COUNT, QUEUE = 0xDE8E, 0xDE90
WATCH = 144042 + 0xF2
ESC, RETURN, LEFT, RIGHT, UP, DOWN, SPACE = 1, 2, 7, 8, 5, 6, 0x20
F, H, N, S, T, U, Y, NO = (ord(c) for c in 'FHNSTUyn')


def at(row):
    """Space (the squad list) and Down to the row (1 ... 11 the eleven, 12 ... 14 the substitutes, 15 ... the rest)."""
    return [SPACE] + [DOWN] * (row - 1)


def staff(down):
    """Down on the main menu to `New staff`, Return, then `down` moves in the assistants' list."""
    return [DOWN] * 7 + [RETURN] + [DOWN] * down


# name: (keys, the visit it is compared with)
VISITS = {
    'none': ([], None),
    # 1. release: a reserve under contract, a younger reserve, and a youth on trial (hired here, so its control too)
    'squad-look': ([SPACE, ESC], 'none'),
    'release-15-no': (at(15) + [F, NO, ESC], 'squad-look'),
    'release-15': (at(15) + [F, Y, Y, ESC], 'release-15-no'),
    'release-17-no': (at(17) + [F, NO, ESC], 'squad-look'),
    'release-17': (at(17) + [F, Y, Y, ESC], 'release-17-no'),
    'youth-hire': ([SPACE, H, RETURN, RETURN, ESC], 'squad-look'),
    'youth-release': ([SPACE, H, RETURN, RETURN, F, SPACE, ESC], 'youth-hire'),
    # 3. the transfer list
    'list-15-no': (at(15) + [S, NO, ESC], 'squad-look'),
    'list-15': (at(15) + [S, Y, RETURN, ESC], 'list-15-no'),
    'unlist-10-no': (at(10) + [ESC], 'squad-look'),
    'unlist-10': (at(10) + [U, ESC], 'unlist-10-no'),
    # 4. a player's own tactics
    'own-look': (at(15) + [T, ESC, ESC], 'squad-look'),
    'own-row1': (at(15) + [T, RETURN, ESC, ESC], 'own-look'),
    # 5. a new contract
    'contract-look': (at(15) + [N, ESC, ESC], 'squad-look'),
    'contract-15': (at(15) + [N] + [RETURN] * 5 + [SPACE, ESC, ESC], 'contract-look'),
    # 2. staff (the assistants)
    'staff-look': (staff(0) + [ESC], 'none'),
    'hire-refused': (staff(0) + [RETURN, SPACE, ESC], 'staff-look'),
    'hire-from-club': (staff(38) + [RETURN, Y, ESC], 'staff-look'),
    'hire-unemployed': (staff(177) + [RETURN, Y, ESC], 'staff-look'),
    'sack': (staff(37) + [RETURN, Y, ESC], 'staff-look'),
    'sack-then-hire': (staff(37) + [RETURN, Y, DOWN, RETURN, Y, ESC], 'sack'),
}

# A player under 18 under contract: no save or image at hand has one, so it is made by a declared change to a copy of
# the shipped save - the age byte (+1 of the 8-byte row) of the player in row 15, 29 to 17 - and the release is run on
# that copy with its own controls.
YOUNG = {'player': 2595, 'offset': 1, 'from': 29, 'to': 17}
VISITS.update({'young-none': ([], None), 'young-look': ([SPACE, ESC], 'young-none'),
               'young-release-no': (at(15) + [F, NO, ESC], 'young-look'),
               'young-release': (at(15) + [F, Y, Y, ESC], 'young-release-no')})

# the save's blocks as tables: destination -> (name, bytes a row)
TABLES = {'[DS:D7BA]': ('players8', 8), '[DS:D7BE]': ('players15', 15), '[DS:D7C2]': ('clubs', 62),
          '[DS:D7C6]': ('D7C6', 12), '[DS:D7CA]': ('D7CA', 174), '[DS:D7CE]': ('D7CE', 58), '[DS:D7D2]': ('game', 0),
          '[DS:DCC0]': ('best', 46), '[DS:DCC4]': ('finance', 94), '[DS:DCC8]': ('staff', 4),
          '[DS:DE84]': ('seed', 0)}


def differing(before, after):
    """[table, row, offset in the row, before, after] for every differing byte of two saved images; rows are counted
    from 0 (a club's number is row + 1; a player's and a staff member's number is the row)."""
    out, start = [], 0
    for destination, size in save.BLOCKS:
        name, width = TABLES.get(destination, (destination, 0))
        for i in range(size):
            a, b = before[start + i], after[start + i]
            if a != b:
                out.append([name, i // width if width else 0, i % width if width else i, a, b])
        start += size
    return out


def sha(data):
    return hashlib.sha256(data).hexdigest()


def shipped():
    import match
    import oracle
    return match.Week(match.find_state(oracle.START)[1]).g.files['SAVE1.1-0']


def image(name):
    """The save the visit starts from: the shipped one, or for `young-` visits the copy with the declared change."""
    raw = shipped()
    if not name.startswith('young-'):
        return raw
    at_byte = 0
    for destination, size in save.BLOCKS:
        if destination == '[DS:D7BA]':
            break
        at_byte += size
    at_byte += 8 * YOUNG['player'] + YOUNG['offset']
    assert raw[at_byte] == YOUNG['from']
    return raw[:at_byte] + bytes([YOUNG['to']]) + raw[at_byte + 1:]


def run(name, out):
    import oracle
    raw = image(name)
    import configuration
    o = oracle.Oracle(raw, team_policy=POLICY)
    g = o.w.g
    setting = configuration.set_watch(o, 0) if o.image()[WATCH] else None
    assert o.image()[WATCH] == 0, 'Watch match is on'
    start, o.draws_before = o.w.draws, o.w.draws
    ds = g.DS * 16
    todo, keys = list(VISITS[name][0]), []

    def give():
        keys.append([todo[0], o.w.draws, g.screen().digest()])
        g.put(ds + QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + QUEUE, todo.pop(0).to_bytes(2, 'little'))

    def waits(g):
        if todo and not g.word_at(ds + QUEUE_COUNT):
            give()

    g.code_hook('24BC:0C17', waits)
    before = o.image()
    if todo:
        give()
        assert g.run(max_steps=600_000_000), 'no key wait at the end of the visit'
    text = g.screen().text()
    assert not todo, f'keys left: {todo}'
    assert 'PLAY NEXT GAME' in text and 'SPACEBAR-Squad' in text, 'the visit does not end at the main menu'
    after = o.image()
    made = [[e['n'], e['callers'][:4]] for e in o.w.events if e['kind'] == 'draw' and e['i'] >= start]
    result = {'draw_calls': made, 'keys': [[k, d - start, s] for k, d, s in keys], 'draws': o.w.draws - start, 'end_screen_sha256': g.screen().digest(),
              'start_image_sha256': sha(before), 'watch_set_off': bool(setting), 'image_sha256': sha(after), 'changes': differing(before, after), 'unsupported': len(g.unsupported)}
    (out / f'{name}.after').write_bytes(after)
    o.draws_before, seen = o.w.draws, len(o.w.events)
    try:
        week, info = o.week()
    except Exception as error:  # noqa: BLE001 - recorded as it happened
        result['week'] = {'error': f'{type(error).__name__}: {error}'}
    else:
        (out / f'{name}.week').write_bytes(week)
        result['week'] = {k: info[k] for k in ('week', 'draws', 'key_waits', 'actions', 'result', 'unsupported',
                                               'image_sha256', 'team_selections')}
        first = next(e for e in o.w.events[seen:] if e['kind'] == 'draw')
        result['week']['first_draw'] = {'seed_before': first['seed_before'], 'n': first['n'],
                                        'callers': first['callers'][:4]}
    (out / f'{name}.json').write_text(json.dumps(result))


def main():
    out, stem, names = Path(sys.argv[1]), sys.argv[2], sys.argv[3:] or list(VISITS)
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
    record = {'schema': 'onenil-arch/t657-actions/1', 'image': 'the shipped SAVE1.1-0', 'image_sha256': sha(shipped()),
              'policy': POLICY, 'visits': {}}
    for name in names:
        visit = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        control = VISITS[name][1]
        if control:
            visit['control'] = control
        for label, suffix in (('against_control_after_visit', 'after'), ('against_control_after_week', 'week')):
            mine, other = out / f'{name}.{suffix}', out / f'{control}.{suffix}'
            if control and mine.exists() and other.exists():
                found = differing(other.read_bytes(), mine.read_bytes())
                if suffix == 'after':
                    visit[label] = found
                else:
                    tables = {}
                    for table, *_ in found:
                        tables[table] = tables.get(table, 0) + 1
                    visit[label] = tables
        visit['declared_keys'] = VISITS[name][0]
        if name.startswith('young-'):
            visit['image_change'] = dict(YOUNG, save_sha256=sha(image(name)))
        record['visits'][name] = visit
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
