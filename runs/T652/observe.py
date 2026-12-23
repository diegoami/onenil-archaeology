#!/usr/bin/env python3
"""T652 (F647): forks from states inside a watched match, one for each of the eight tactics and each of the views
(harness of T639: `runs/T639/observe.py`; needs the private cache; takes the capture lock).

    python3 runs/T652/observe.py --tactics SCRATCH     write tactics-rNNNN.json (append-only)

At a key poll the process forks once for each script. A script is the keys given at successive key polls (`polls`)
and the keys given each time a screen then waits (`waits`). Each child runs `AFTER` ticks and notes every question
`0AB9:1A4C` ("tactic n for this player") with its caller and the draw count, the draws themselves, and the calls of
`0AB9:10B9` (the marking assignments)."""
import argparse
import collections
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
_spec = importlib.util.spec_from_file_location('t652_t639_observe', ROOT / 'runs/T639/observe.py')
T639 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(T639)

AFTER = 200
JOBS = 4
QUEUE_COUNT, QUEUE = 0xDE8E, 0xDE90
# the two start states: (name, the side that has the ball: records 1 ... 11 are the human's, 12 ... 22 the other's)
STATES = (('ball-human', 60, 11, True), ('ball-other', 60, 11, False))

ESC, RETURN, UP, DOWN, HOME = 1, 2, 5, 6, 9


def tactic(row):
    """Esc, down to `Change tactics`, Return; Home, down to the row, Return (the flip), Esc; up to PLAY GAME, Return."""
    return {'polls': [ESC], 'waits': [DOWN, RETURN, HOME] + [DOWN] * (row - 1) + [RETURN, ESC, UP, RETURN]}


TACTICS = {'none': {'polls': [], 'waits': []},
           'looked': {'polls': [ESC], 'waits': [DOWN, RETURN, ESC, UP, RETURN]},
           **{f'row{n}': tactic(n) for n in range(1, 9)}}


# views 2 and 3 (one key at each of two successive polls), views 1 and 4 again, and one player's own tactic: Space to
# the players, down to place 11, `T` (the player's panel), Home, Return (row 1: the own value 0), out, PLAY GAME
MORE = {'none': {'polls': [], 'waits': []},
        'view1': {'polls': [DOWN], 'waits': []}, 'view2': {'polls': [DOWN, DOWN], 'waits': []},
        'view3': {'polls': [UP, UP], 'waits': []}, 'view4': {'polls': [UP], 'waits': []},
        'own-row1': {'polls': [ESC], 'waits': [0x20] + [DOWN] * 10 + [0x74, HOME, RETURN, ESC, ESC, RETURN]}}
# a match between two computer clubs: the same keys a manager would use
COMPUTER = {'none': {'polls': [], 'waits': []},
            'team-screen': {'polls': [ESC], 'waits': [RETURN]},
            'tactics-row1': tactic(1),
            'other-side-tactics': {'polls': [ESC], 'waits': [UP, UP, RETURN, DOWN, DOWN, DOWN, RETURN, UP, RETURN]},
            'players': {'polls': [ESC], 'waits': [0x20, ESC, RETURN]},
            'view1': {'polls': [DOWN], 'waits': []},
            'r': {'polls': [0x72], 'waits': []}}
# the image at the end of T619's week 36 (private; `onenildrive:T619-week-36-c69d5448.1-0`): week 37 shows 11 v 104
IMAGE = ('.cache/oracle/T619/images/week-36-c69d5448.1-0',
         'c69d5448112d2b353abef42e003702565286e85e2ded5058aed8c8ec7a5c4963')


def computer_machine():
    import configuration
    import oracle
    raw = (ROOT / IMAGE[0]).read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == IMAGE[1], 'not the image named'
    o = oracle.Oracle(raw, team_policy=T639.POLICY)
    configuration.set_watch(o, 1)
    return o, digest


def on_ball(g):
    return g.rd(0xD09F, 1)


def run_state(tick_at, player_at, human, table, out, after=AFTER):
    """Fork at the first poll of `player_at` from tick `tick_at` where the clock runs, nobody's kick is waiting
    (`CF53` = 0) and the actor `D09F` is on the wanted side."""
    o, save = computer_machine() if human is None else T639.machine()
    w, g = o.w, o.w.g
    state = {'tick': 0, 'k': 0, 'child': None, 'from': 0, 'ticks': 0, 'polls': [], 'waits': [], 'ask': None}
    pids = []

    def draws():
        return w.draws - state['from']

    def finish(why):
        child = state['child']
        child['end'], child['ticks'], child['draws'] = why, state['ticks'], draws()
        seen = [[e['n'], e['callers'][:6]] for e in w.events[child.pop('events_from'):] if e['kind'] == 'draw']
        (out / f"{child['key']}.draws").write_text(json.dumps(seen))
        record = g.far(0xD7C2) + 62 * (g.rd(0xD6E6, 1) - 1)
        child['tactics_at_end'] = g.mem(record + 0x39, 1)[0]
        child['marks_at_end'] = [int.from_bytes(g.mem(g.DS * 16 + 0xCCEF + 25 * i + 0x14, 2), 'little')
                                 for i in range(1, 23)]
        child['club_tactics_at_end'] = [g.mem(g.far(0xD7C2) + 62 * (g.rd(at) - 1) + 0x39, 1)[0]
                                        for at in (0xD6E4, 0xD6E6)]
        child['asked'] = [[caller, row, side, *v] for (caller, row, side), v in sorted(child['asked'].items())]
        (out / f"{child['key']}.json").write_text(json.dumps(child))
        sys.stdout.flush()
        os._exit(0)

    def give(code):
        ds = g.DS * 16
        g.put(ds + QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + QUEUE, code.to_bytes(2, 'little'))

    def tick(g):
        state['tick'] += 1
        state['k'] = 0
        if state['child']:
            if state['ticks'] >= after:
                finish('ran on')
            state['ticks'] += 1

    def fork_here():
        record = g.far(0xD7C2) + 62 * (g.rd(0xD6E6, 1) - 1)
        squad = [g.word_at(record + 2 * k) for k in range(20)]
        where = {'save_sha256': save, 'tick': state['tick'], 'player': state['k'], 'draws_before': w.draws,
                 'actor': on_ball(g), 'D0B8': g.rd(0xD0B8, 1), 'clubs': [g.rd(0xD6E4), g.rd(0xD6E6)],
                 'slot_base': [g.rd(0x0D56, 1), g.rd(0x0D57, 1)], 'D6DD': g.rd(0xD6DD, 1),
                 'tactics': g.mem(record + 0x39, 1)[0],
                 'club_tactics': [g.mem(g.far(0xD7C2) + 62 * (g.rd(at) - 1) + 0x39, 1)[0] for at in (0xD6E4, 0xD6E6)],
                 'player_bytes': [g.mem(g.far(0xD7BE) + 15 * p + 0xA, 1)[0] for p in squad[:11]]}
        (out / 'where.json').write_text(json.dumps(where))
        for name, script in table.items():
            while len(pids) >= JOBS:
                pids.remove(os.wait()[0])
            pid = os.fork()
            if pid == 0:
                state['child'] = {'key': name, 'events_from': len(w.events), 'asked': {}, 'assignments': [],
                                  'screens': 0, 'engine_sets': []}
                state['from'], state['polls'], state['waits'] = w.draws, list(script['polls']), list(script['waits'])
                return
            pids.append(pid)
        while pids:
            pids.remove(os.wait()[0])
        os._exit(0)

    def poll(g):
        if g.image_address(g.stack_word(2), g.stack_word(0)) != '0AB9:791B':
            return
        state['k'] += 1
        if (state['child'] is None and state['tick'] >= tick_at and state['k'] == player_at and g.rd(0xD0B8, 1)
                and not g.rd(0xCF53, 1) and 1 <= on_ball(g) <= 22 and (human is None or (on_ball(g) < 12) == human)):
            fork_here()
        if state['child'] and state['polls']:
            give(state['polls'].pop(0))

    def waits(g):
        if state['child'] and not g.word_at(g.DS * 16 + QUEUE_COUNT):
            state['child']['screens'] += 1
            if state['child']['screens'] > 20:
                finish('waits for a key')
            give(state['waits'].pop(0) if state['waits'] else RETURN)

    def asked(g):
        """`1A4C(record, row)` entered: the caller, the row and the side of the record."""
        if state['child']:
            caller = g.image_address(g.stack_word(2), g.stack_word(0))
            record = g.stack_word(6) * 16 + g.stack_word(4)
            index = g.mem(record + 7, 1)[0]
            state['ask'] = (caller, g.stack_word(8), 'human' if index < 12 else 'other')

    def answered(g):
        """`1A4C` leaves (1ADE) with its answer in AL: calls, calls answered yes, draw count at the first."""
        if state['child'] and state['ask']:
            found = state['child']['asked'].setdefault(state['ask'], [0, 0, draws()])
            found[0] += 1
            found[1] += 1 if g.reg('al') else 0
            state['ask'] = None

    def assigned(g):
        if state['child']:
            state['child']['assignments'].append(draws())

    def engine_set(g):
        """`1998:0C23(club, byte)`: the engine writes a club's tactics byte."""
        if state['child']:
            state['child']['engine_sets'].append([draws(), g.stack_word(6), g.stack_word(4) & 0xFF])

    g.code_hook('1998:0C23', engine_set)
    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C58', poll)
    g.code_hook('24BC:0C17', waits)
    g.code_hook('0AB9:1A4C', asked)
    g.code_hook('0AB9:1ADE', answered)
    g.code_hook('0AB9:10B9', assigned)
    o.week()
    if state['child']:
        finish('the week ended')


def collect(out, table):
    where = json.loads((out / 'where.json').read_text())
    where.pop('save_sha256')
    plain = json.loads((out / 'none.draws').read_text())
    runs = {}
    for name in table:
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
    return {'where': where, 'runs': runs}


def record(scratch, table, states, after):
    out = {'schema': 'onenil-arch/t652-forks/1', 'save': T639.SAVE, 'policy': T639.POLICY, 'after_ticks': after,
           'scripts': table, 'states': {}}
    for name, tick_at, player_at, human in states:
        directory = Path(scratch) / name
        directory.mkdir(parents=True, exist_ok=True)
        pid = os.fork()
        if pid == 0:
            run_state(tick_at, player_at, human, table, directory, after)
            os._exit(1)
        os.waitpid(pid, 0)
        out['save_sha256'] = json.loads((directory / 'where.json').read_text())['save_sha256']
        out['states'][name] = collect(directory, table)
    return out


def write(stem, data):
    n = 1
    while (HERE / f'{stem}-r{n:04d}.json').exists():
        n += 1
    with open(HERE / f'{stem}-r{n:04d}.json', 'x') as out:
        json.dump(data, out, separators=(',', ':'))
        out.write('\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tactics')
    parser.add_argument('--more')
    parser.add_argument('--computer')
    parser.add_argument('--after', type=int, default=AFTER)
    args = parser.parse_args()
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    if args.tactics:
        write('tactics', record(args.tactics, TACTICS, STATES, args.after))
    if args.more:
        write('more', record(args.more, MORE, STATES, args.after))
    if args.computer:
        write('computer', record(args.computer, COMPUTER, (('computer', 40, 11, None),), args.after))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
