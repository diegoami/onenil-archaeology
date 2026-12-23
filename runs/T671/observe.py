#!/usr/bin/env python3
"""T671 (F666): the week's contract questions answered the other way (needs the private cache; takes the capture
lock).

    python3 runs/T671/observe.py SCRATCH STEM VISIT ...     write STEM-rNNNN.json (append-only)

A visit plays two weeks from a corpus save, Watch match off, with the week's usual answers (`runtime/emul`: N at a
question, Return through the contract screen) except where it declares keys: from the first entry of the 10-week
notice `06E8:3082` or of the contract screen `0AB9:C0A3`, its keys go into the program's queue at each key wait
(`24BC:0C17`), until that contract screen returns. Each such wait records what the saved image changed since the one
before."""
import fcntl
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t671_t657', ROOT / 'runs/T657/observe.py')
T657 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T657)

ESC, RETURN, UP, DOWN, SPACE = T657.ESC, T657.RETURN, T657.UP, T657.DOWN, T657.SPACE
YES = ord('y')

# the saves (private, `.cache/saves/`): the week's pass makes player 2592's 11 weeks 10, or player 2596's 1 week 0
NOTICE, EXPIRY = ('league8', 2592), ('interrupted-week-file', 2596)

# the contract screen's fields: 1 the length, 2 the wage, 3 internationals, 4 the fee, 5 `OFFER CONTRACT`
AS_PROPOSED = [RETURN] * 5 + [SPACE]
# one more year, the wage up ten steps, then the offer
OTHER = [UP, RETURN] + [UP] * 10 + [RETURN] * 4 + [SPACE]
# Up on the length field wraps from 1 to 4: three Ups from 1 year make 2 (the visit `notice-yes-up3` shows it).
# The length stepped three times and the wage down thirty; offered again (five Returns) until the screen leaves
LOW = [UP] * 3 + [RETURN] + [DOWN] * 30 + [RETURN] * 4 + [SPACE] + ([RETURN] * 5 + [SPACE]) * 4

# name: (save and player, the declared keys, the visit it is compared with)
VISITS = {
    'notice-no': (NOTICE, [], None),
    'notice-yes': (NOTICE, [YES] + AS_PROPOSED, 'notice-no'),
    'notice-yes-other': (NOTICE, [YES] + OTHER, 'notice-no'),
    'notice-yes-refused': (NOTICE, [YES] + LOW, 'notice-no'),
    'notice-yes-up3': (NOTICE, [YES] + [UP] * 3 + AS_PROPOSED, 'notice-no'),
    'expiry-usual': (EXPIRY, [], None),
    'expiry-other': (EXPIRY, OTHER, 'expiry-usual'),
    'expiry-refused': (EXPIRY, LOW, 'expiry-usual'),
}


# what a waiting screen says, as tags of this task (no text of the original is recorded)
SAYS = (('question', 'Do you want to offer'), ('rejected', 'REJECTED'), ('disagreement', 'DISAGREEMENT'),
        ('accepted', 'CONTRACT ACCEPTED'), ('contract', 'OFFER CONTRACT'), ('any-key', 'hit any key'))


def read(save_name):
    return (ROOT / '.cache/saves' / save_name / 'SAVE1.1-0').read_bytes()


def of_player(rows, pid):
    """The differing bytes of the player's two rows, the finance records and the human club's squad record."""
    return [r for r in rows if (r[0] in ('players8', 'players15') and r[1] == pid) or r[0] == 'finance'
            or (r[0] == 'clubs' and r[1] == 129)]


def counted(rows):
    found = {}
    for table, *_ in rows:
        found[table] = found.get(table, 0) + 1
    return found


def run(name, out):
    import configuration
    import oracle
    (save_name, pid), keys_declared, _ = VISITS[name]
    o = oracle.Oracle(read(save_name), team_policy=T657.POLICY)
    g = o.w.g
    if o.image()[T657.WATCH]:
        configuration.set_watch(o, 0)
    ds = g.DS * 16
    o.draws_before = o.w.draws
    first = o.w.draws
    todo, keys, calls = list(keys_declared), [], []
    state = {'on': False, 'done': False, 'last': None, 'entry': None}
    start = o.image()

    def note(now):
        found = T657.differing(state['last'], now)
        state['last'] = now
        return found

    def notice(g):
        calls.append(['3082', o.w.draws - first])
        if not state['done'] and todo:
            state['on'] = True
            state['last'] = o.image()

    def contract(g):
        who = g.stack_word(8)
        calls.append(['C0A3', o.w.draws - first, who])
        if who == pid and not state['done']:
            state['entry'] = (o.image(), o.w.draws - first)
            if todo:
                state['on'] = True
                state['last'] = state['last'] or o.image()

    def leaves(g):
        if state['entry'] and not state['done']:
            now = o.image()
            if keys and state['on']:
                keys[-1]['changes'] = note(now)
            calls.append(['C335', o.w.draws - first, g.reg('ax') & 0xFF if False else None])
            state['screen'] = {'draws': [state['entry'][1], o.w.draws - first],
                               'changes': T657.differing(state['entry'][0], now)}
            state['on'], state['done'] = False, True

    def waits(g):
        if state['on'] and todo and not g.word_at(ds + T657.QUEUE_COUNT):
            now = o.image()
            if keys:
                keys[-1]['changes'] = note(now)
            else:
                state['before_first_key'] = note(now)
            screen = g.screen()
            keys.append({'key': todo[0], 'draws': o.w.draws - first, 'screen_sha256': screen.digest(),
                         'says': [tag for tag, words in SAYS if words in screen.text()]})
            g.put(ds + T657.QUEUE_COUNT, (1).to_bytes(2, 'little'))
            g.put(ds + T657.QUEUE, todo.pop(0).to_bytes(2, 'little'))

    g.code_hook('06E8:3082', notice)
    g.code_hook('0AB9:C0A3', contract)
    g.code_hook('0AB9:C335', leaves)
    g.code_hook('24BC:0C17', waits)
    weeks = []
    for number in (1, 2):
        image, info = o.week()
        (out / f'{name}.week{number}').write_bytes(image)
        weeks.append({k: info[k] for k in ('week', 'draws', 'result', 'unsupported', 'image_sha256',
                                           'team_selections')})
        state['done'] = True
        state['on'] = False
    assert calls, 'no contract question came'
    for call in calls:
        if call[0] == 'C335':
            del call[2]
    result = {'save': save_name, 'save_sha256': T657.sha(read(save_name)), 'player': pid,
              'start_image_sha256': T657.sha(start), 'keys': keys, 'keys_not_asked': todo,
              'before_first_key': state.get('before_first_key', []), 'calls': calls, 'screen': state.get('screen'),
              'weeks': weeks}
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
    record = {'schema': 'onenil-arch/t671-weeks/1', 'policy': T657.POLICY, 'visits': {}}
    for name in names:
        visit = json.loads((out / f'{name}.json').read_text()) if (out / f'{name}.json').exists() else {'failed': True}
        visit['declared_keys'] = VISITS[name][1]
        control = VISITS[name][2]
        if control and not visit.get('failed'):
            visit['control'] = control
            against = []
            for number in (1, 2):
                rows = T657.differing((out / f'{control}.week{number}').read_bytes(),
                                      (out / f'{name}.week{number}').read_bytes())
                against.append({'tables': counted(rows), 'player_club_finance': of_player(rows, VISITS[name][0][1])})
            visit['against_control'] = against
        record['visits'][name] = visit
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as handle:
        json.dump(record, handle, separators=(',', ':'))
        handle.write('\n')


if __name__ == '__main__':
    main()
