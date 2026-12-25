#!/usr/bin/env python3
"""T680 (F675): whose role the list's `r` and `C` change. From forks.py's state, each script is played and the shown
club's list is read before it and at the next match tick (needs the private cache; takes the capture lock).

    python3 runs/T680/list.py SCRATCH       write list-rNNNN.json (append-only)"""
import fcntl
import importlib.util
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
_spec = importlib.util.spec_from_file_location('t680_forks', HERE / 'forks.py')
F = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(F)
NAMES = ('c-place5', 'r-place5', 'r-c-place5')


def places(g):
    """The shown club's list: per place the player, his role and club position."""
    record = g.far(0xD7C2) + 62 * (g.rd(0xD6E6, 1) - 1)
    out = []
    for place in range(1, 21):
        player = g.word_at(record + 2 * (place - 1))
        row = g.far(0xD7BA) + 8 * player
        out.append([player, g.mem(row + 6, 1)[0], g.mem(row + 7, 1)[0]] if player else [0, 0, 0])
    return out


def run(out):
    o, save = F.T639.machine()
    w, g = o.w, o.w.g
    state = {'tick': 0, 'k': 0, 'child': None, 'polls': [], 'waits': []}

    def give(code):
        ds = g.DS * 16
        g.put(ds + 0xDE8E, (1).to_bytes(2, 'little'))
        g.put(ds + 0xDE90, code.to_bytes(2, 'little'))

    def tick(g):
        state['tick'] += 1
        state['k'] = 0
        child = state['child']
        if child and not state['polls'] and not state['waits']:
            child['after'] = places(g)
            (out / f"{child['key']}.list.json").write_text(json.dumps(child))
            os._exit(0)

    def poll(g):
        if g.image_address(g.stack_word(2), g.stack_word(0)) != '0AB9:791B':
            return
        state['k'] += 1
        if (state['child'] is None and state['tick'] >= F.TICK and state['k'] == F.PLAYER and g.rd(0xD0B8, 1)
                and not g.rd(0xCF53, 1) and 1 <= g.rd(0xD09F, 1) <= 11):
            for name in NAMES:
                pid = os.fork()
                if pid == 0:
                    script = F.TABLE[name]
                    state['child'] = {'key': name, 'save_sha256': save, 'tick': state['tick'], 'before': places(g)}
                    state['polls'], state['waits'] = list(script['polls']), list(script['waits'])
                    break
                os.waitpid(pid, 0)
            else:
                os._exit(0)
        if state['child'] and state['polls']:
            give(state['polls'].pop(0))

    def waits(g):
        if state['child'] and not g.word_at(g.DS * 16 + 0xDE8E):
            give(state['waits'].pop(0) if state['waits'] else F.RETURN)

    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C58', poll)
    g.code_hook('24BC:0C17', waits)
    o.week()


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    lock = open(HERE.parents[1] / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    pid = os.fork()
    if pid == 0:
        run(out)
        os._exit(1)
    os.waitpid(pid, 0)
    runs = {name: json.loads((out / f'{name}.list.json').read_text()) for name in NAMES}
    for run_ in runs.values():
        del run_['key']
    n = 1
    while (HERE / f'list-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'list-r{n:04d}.json', 'x') as f:
        json.dump({'schema': 'onenil-arch/t680-list/1', 'runs': runs}, f, separators=(',', ':'))
        f.write('\n')
    print('done list', n)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
