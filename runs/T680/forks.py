#!/usr/bin/env python3
"""T680 (F675) part 2: the panel's Mark row and the players list's `C` (and `r`, `R`) from one state of a watched
match, each fork followed to the end of the match (needs the private cache; takes the capture lock).

    python3 runs/T680/forks.py SCRATCH       write forks-rNNNN.json (append-only)

T652's forks (`runs/T652/observe.py`, state `ball-human`: tick 61, player 11): at the key poll the process forks once
a script. Each child runs until the result screen `0AB9:E008` (or the week's end) and notes every draw, the screens
that waited, and at the start and the end the chosen players' rows: the 8-byte row's `+1`, `+6`, `+7`, the 15-byte
record's `+0xB`, the on-pitch record's word `+0x14`."""
import fcntl
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t680_t652', ROOT / 'runs/T652/observe.py')
T652 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T652)
T639 = T652.T639

ESC, RETURN, DOWN, HOME, SPACE = 1, 2, 6, 9, 0x20
TICK, PLAYER = 61, 11
SCREENS = 400


def listed(downs, *keys):
    """Esc to the team screen, Space the players, `downs` Downs, the keys, Esc, PLAY GAME."""
    return {'polls': [ESC], 'waits': [SPACE] + [DOWN] * downs + list(keys) + [ESC, RETURN]}


def mark(*returns):
    """Down to place 2, `T` the panel, four Downs to `Mark`, the Returns, out."""
    return {'polls': [ESC], 'waits': [SPACE, DOWN, 0x74] + [DOWN] * 4 + list(returns) + [ESC, ESC, RETURN]}


# places are 1-based in the shown club's list: Downs = place - 1
TABLE = {'none': {'polls': [], 'waits': []},
         'looked': {'polls': [ESC], 'waits': [SPACE, ESC, RETURN]},
         'mark-once': mark(RETURN),
         'mark-twice': mark(RETURN, RETURN),
         'c-place5': listed(4, 0x63),
         'r-place5': listed(4, 0x72),
         'r-c-place5': listed(4, 0x72, 0x63)}
PLACES = (2, 5)


def rows(g):
    record = g.far(0xD7C2) + 62 * (g.rd(0xD6E6, 1) - 1)
    out = {}
    for place in PLACES:
        player = g.word_at(record + 2 * (place - 1))
        row, long = g.far(0xD7BA) + 8 * player, g.far(0xD7BE) + 15 * player
        out[str(place)] = {'player': player, 'age_byte': g.mem(row + 1, 1)[0], 'role': g.mem(row + 6, 1)[0],
                           'club_position': g.mem(row + 7, 1)[0], 'byte_0b': g.mem(long + 0xB, 1)[0]}
    # the word +0x14 of the 22 on-pitch records (which opponent each marks)
    out['marks'] = [int.from_bytes(g.mem(g.DS * 16 + 0xCCEF + 25 * i + 0x14, 2), 'little') for i in range(1, 23)]
    return out


def run(out):
    o, save = T639.machine()
    w, g = o.w, o.w.g
    state = {'tick': 0, 'k': 0, 'child': None, 'from': 0, 'polls': [], 'waits': []}
    pids = []

    def finish(why):
        child = state['child']
        seen = [[e['n'], e['callers'][:6]] for e in w.events[child.pop('events_from'):] if e['kind'] == 'draw']
        (out / f"{child['key']}.draws").write_text(json.dumps(seen))
        child['end'], child['ticks'], child['draws'] = why, state['tick'] - TICK, len(seen)
        child['rows_at_end'] = rows(g)
        (out / f"{child['key']}.json").write_text(json.dumps(child))
        sys.stdout.flush()
        os._exit(0)

    def give(code):
        ds = g.DS * 16
        g.put(ds + 0xDE8E, (1).to_bytes(2, 'little'))
        g.put(ds + 0xDE90, code.to_bytes(2, 'little'))

    def tick(g):
        state['tick'] += 1
        state['k'] = 0

    def fork_here():
        (out / 'where.json').write_text(json.dumps({'save_sha256': save, 'tick': state['tick'], 'player': state['k'],
                                                    'draws_before': w.draws, 'rows': rows(g)}))
        for name, script in TABLE.items():
            while len(pids) >= 4:
                pids.remove(os.wait()[0])
            pid = os.fork()
            if pid == 0:
                state['child'] = {'key': name, 'events_from': len(w.events), 'screens': [], 'unused_keys': 0}
                state['polls'], state['waits'] = list(script['polls']), list(script['waits'])
                return
            pids.append(pid)
        while pids:
            pids.remove(os.wait()[0])
        os._exit(0)

    def poll(g):
        if g.image_address(g.stack_word(2), g.stack_word(0)) != '0AB9:791B':
            return
        state['k'] += 1
        if (state['child'] is None and state['tick'] >= TICK and state['k'] == PLAYER and g.rd(0xD0B8, 1)
                and not g.rd(0xCF53, 1) and 1 <= g.rd(0xD09F, 1) <= 11):
            fork_here()
        if state['child'] and state['polls']:
            give(state['polls'].pop(0))

    def waits(g):
        if state['child'] and not g.word_at(g.DS * 16 + 0xDE8E):
            child = state['child']
            child['screens'].append([state['tick'], g.image_address(g.stack_word(2), g.stack_word(0))])
            if len(child['screens']) > SCREENS:
                finish('waits for a key')
            key = state['waits'].pop(0) if state['waits'] else RETURN
            give(key)

    def result(g):
        if state['child']:
            finish('the result screen')

    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C58', poll)
    g.code_hook('24BC:0C17', waits)
    g.code_hook('0AB9:E008', result)
    o.week()
    if state['child']:
        finish('the week ended')


def collect(out):
    where = json.loads((out / 'where.json').read_text())
    plain = json.loads((out / 'none.draws').read_text())
    runs = {}
    for name in TABLE:
        child = json.loads((out / f'{name}.json').read_text())
        del child['key']
        own = json.loads((out / f'{name}.draws').read_text())
        child['draw_digest'] = hashlib.sha256(json.dumps(own).encode()).hexdigest()
        at = next((i for i, (a, b) in enumerate(zip(plain, own)) if a != b), None)
        if at is None and len(plain) != len(own):
            at = min(len(plain), len(own))
        child['first_differing_draw'] = None if at is None else {
            'index': at, 'none': plain[at] if at < len(plain) else None, 'this': own[at] if at < len(own) else None}
        runs[name] = child
    return {'schema': 'onenil-arch/t680-forks/1', 'save': T639.SAVE, 'policy': T639.POLICY, 'scripts': TABLE,
            'where': where, 'runs': runs}


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    pid = os.fork()
    if pid == 0:
        run(out)
        os._exit(1)
    os.waitpid(pid, 0)
    data = collect(out)
    n = 1
    while (HERE / f'forks-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'forks-r{n:04d}.json', 'x') as f:
        json.dump(data, f, separators=(',', ':'))
        f.write('\n')
    print('done forks', n)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
