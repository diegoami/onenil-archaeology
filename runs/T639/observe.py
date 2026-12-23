#!/usr/bin/env python3
"""T639 (F634): watch a week of the original in the oracle and record what the human's keys do.

    python3 runs/T639/observe.py --polls N      part 1: the polls of one stretch of play, the draws between them and
                                                 the match clock; writes polls-r000N.json (append-only)

The week is league8's with Watch match on (`runtime/emul`, the setting of runs/T494). The capture lock is taken
(rule 18). Only counts, addresses of code and data, and values of the game's own counters are recorded.
"""
import argparse
import collections
import fcntl
import hashlib
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT / 'runtime/emul'), str(ROOT / 'runtime/driver'), str(ROOT / 'tools/data')]
SAVE = 'league8'
POLICY = 'first-eligible-remaining-v2'


def machine():
    import oracle
    import configuration as cfg
    raw = (ROOT / '.cache/saves' / SAVE / 'SAVE1.1-0').read_bytes()
    o = oracle.Oracle(raw, team_policy=POLICY)
    cfg.set_watch(o, 1)
    return o, hashlib.sha256(raw).hexdigest()


def chain(g, depth=4):
    """The callers of the running routine, innermost first: the far or near return addresses as image addresses."""
    return [g.image_address(g.stack_word(2), g.stack_word(0))]


class Done(Exception):
    pass


def polls(first, last):
    """From tick `first` to tick `last` of `0AB9:7A02`: every poll of `24BC:0C58`, with its caller, and every draw."""
    o, save = machine()
    w, g = o.w, o.w.g
    state = {'tick': 0, 'start': None}
    rows, others = [], collections.Counter()

    def tick(g):
        state['tick'] += 1
        if state['tick'] == first:
            state['start'] = len(w.events)
        if state['tick'] > last:
            raise Done

    def poll(g):
        if state['tick'] < first:
            return
        caller = g.image_address(g.stack_word(2), g.stack_word(0))
        if caller == '0AB9:791B':
            rows.append({'tick': state['tick'], 'events_before': len(w.events) - state['start'], 'draws': w.draws,
                         'D0AE': g.rd(0xD0AE), 'D0B0': g.rd(0xD0B0), 'D0B8': g.rd(0xD0B8, 1),
                         'CF53': g.rd(0xCF53, 1)})
        else:
            others[caller] += 1

    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C58', poll)
    try:
        o.week()
    except Done:
        pass
    events = w.events[state['start']:]
    # the callers of each draw, and between which two polls of the key step it fell
    between = collections.Counter()
    first_after = collections.Counter()
    for at, row in enumerate(rows[:-1]):
        inside = [e for e in events[row['events_before']:rows[at + 1]['events_before']] if e['kind'] == 'draw']
        between[len(inside)] += 1
        if inside:
            first_after[' < '.join(inside[0]['callers'][:3])] += 1
    per_tick = collections.Counter(row['tick'] for row in rows)
    minutes = []
    for a, b in zip(rows, rows[1:]):
        if a['D0AE'] != b['D0AE']:
            minutes.append({'at_tick': b['tick'], 'from': a['D0AE'], 'to': b['D0AE']})
    return {'schema': 't639-polls/1', 'save': SAVE, 'save_sha256': save, 'ticks': [first, last],
            'polls_of_the_key_step': len(rows), 'polls_per_tick': dict(sorted(collections.Counter(per_tick.values()).items())),
            'ticks_with_the_ball_in_play': len({r['tick'] for r in rows if r['D0B8']}),
            'clock_changes': minutes, 'D0B0_values': sorted({r['D0B0'] for r in rows}),
            'draws_between_polls': dict(sorted(between.items())),
            'first_draw_after_a_poll': dict(first_after.most_common(12)),
            'other_polls_by_return_address': dict(sorted(others.items()))}


MEMORY = 0xA0000          # conventional memory: the program, its data segment, its stack and its heap
# the program's key codes (the handler's table at DS:A33F turns the scancode into them) by the key pressed
KEYS = {'none': None, 'none2': None, 'space': 0x20, 'Esc': 1, 'Return': 2, 'Up': 5, 'Down': 6, 'Left': 7,
        'Right': 8, 'F9': 0xD1, 'r': 0x72, 'F10': 0xD2}
QUEUE_COUNT, QUEUE = 0xDE8E, 0xDE90
# the two snapshots: (name, tick from which, player, the byte D0B8 wanted)
SNAPSHOTS = (('clock-running', 60, 11, 1), ('clock-stopped', 60, 11, 0))
AFTER_TICKS = 20
# the routines a key's action may enter, noted when a child enters them
ROUTINES = ('0AB9:0B53', '0AB9:03BB', '0AB9:D5D6', '0AB9:DB68', '232A:0256', '1998:00AB', '26C9:0116', '0AB9:CBF0',
            '0AB9:966F', '0AB9:C3C6', '0AB9:AEB8', '0AB9:6B2F', '1998:045C',
            '0AB9:C866', '0AB9:6A7A', '0AB9:B271', '0AB9:AC52', '0AB9:D1DD', '0AB9:164F', '232A:0144')
# state bytes and words read in each child at the key step's return and at the end (name: DS offset, size)
STATE = {'D074': (0xD074, 1), 'D075': (0xD075, 1), 'D1CC': (0xD1CC, 1), 'D0B8': (0xD0B8, 1), 'D0AE': (0xD0AE, 2),
         'D0B0': (0xD0B0, 2), 'D0C4': (0xD0C4, 2), 'A2EC': (0xA2EC, 1), '0380': (0x0380, 1), '0D18': (0x0D18, 1),
         '0D91': (0x0D91, 1), 'D0BA': (0xD0BA, 1), 'D6E2': (0xD6E2, 1), 'D6DD': (0xD6DD, 1), 'D6DE': (0xD6DE, 2),
         'D6E0': (0xD6E0, 2), '037E': (0x037E, 1)}


def read_state(g):
    out = {name: g.rd(off, n) for name, (off, n) in STATE.items()}
    out['speed'] = g.mem(g.far(0xD7D2) + 2, 1)[0]
    out['view'] = g.mem(g.far(0xD0C0), 1)[0]
    # the shown club (DS:D6E6): its tactics byte (+0x39 of its 62-byte record), its twenty squad words (player
    # numbers, in order) and each of those players' byte +0xA of the 15-byte record (the taker bits)
    club = g.rd(0xD6E6, 1)
    record = g.far(0xD7C2) + 62 * (club - 1)
    out['club'] = club
    out['tactics'] = g.mem(record + 0x39, 1)[0]
    out['squad'] = [g.word_at(record + 2 * k) for k in range(20)]
    out['taker_bits'] = [g.mem(g.far(0xD7BE) + 15 * player + 0xA, 1)[0] for player in out['squad']]
    return out


def differing(a, b):
    """The runs of bytes that differ between two dumps, as [start, length]."""
    out, i, n = [], 0, len(a)
    while i < n:
        if a[i:i + 256] == b[i:i + 256]:
            i += 256
        elif a[i] == b[i]:
            i += 1
        else:
            j = i + 1
            while j < n and a[j:j + 4] != b[j:j + 4]:
                j += 1
            while a[j - 1] == b[j - 1]:
                j -= 1
            out.append([i, j - i])
            i = j
    return out


def classify(runs, where):
    """Split the differing runs by region: the data segment (as DS offsets), the stack below the pointer, and the
    rest (linear addresses)."""
    out = {'ds': [], 'stack': 0, 'other': []}
    ds, stack_low, stack_high = where['ds'], where['ss'], where['ss'] + where['sp']
    for start, length in runs:
        if stack_low <= start < stack_high:
            out['stack'] += length
        elif ds <= start < ds + 0x10000:
            out['ds'].append([start - ds, length])
        else:
            out['other'].append([start, length])
    return out


def snapshot_runs(tick_at, player_at, d0b8, out_dir, table=None, after=AFTER_TICKS):
    """Run to the first poll of player `player_at` at or after tick `tick_at` where DS:D0B8 is non-zero (`d0b8` = 1) or
    zero, then fork once per key. Each child puts its key in the program's queue before the poll, dumps conventional
    memory when `78B7` returns and again AFTER_TICKS ticks later, and writes what it saw. A screen that then waits is
    given Return."""
    o, save = machine()
    w, g = o.w, o.w.g
    state = {'tick': 0, 'k': 0, 'child': None, 'phase': 0, 'from': 0, 'ticks': 0, 'script': [], 'last': ''}
    table = table if table is not None else {k: ([] if v is None else [v]) for k, v in KEYS.items()}

    def dump(name, suffix):
        (out_dir / f'{name}.{suffix}').write_bytes(bytes(g.mem(0, MEMORY)))

    def finish(why):
        child = state['child']
        child['end'] = why
        child['ticks_after'] = state['ticks']
        child['draws_after'] = w.draws - state['from']
        after = [e for e in w.events[child.pop('events_from'):] if e['kind'] == 'draw']
        child['draw_digest'] = hashlib.sha256(json.dumps([[e['n'], e['callers'][:4]] for e in after]).encode()
                                              ).hexdigest()
        child['draw_callers'] = dict(collections.Counter(e['callers'][0] for e in after).most_common(12))
        child['state_at_end'] = read_state(g)
        # of the 22 on-pitch records (25 bytes each from DS:CCEF), how many draw a character in the set DS:0D36
        blocking = g.mem(g.DS * 16 + 0xD36, 32)
        glyphs = [g.mem(g.DS * 16 + 0xCCEF + 25 * i + 4, 1)[0] for i in range(1, 23)]
        child['markers_in_the_set'] = sum(blocking[c >> 3] >> (c & 7) & 1 for c in glyphs)
        dump(child['key'], 'later')
        # every draw with its callers, for a look in the scratch directory
        (out_dir / f"{child['key']}.draws").write_text(json.dumps([[e['n'], e['callers'][:6]] for e in after]))
        (out_dir / f"{child['key']}.json").write_text(json.dumps(child))
        sys.stdout.flush()
        os._exit(0)

    def tick(g):
        state['tick'] += 1
        state['k'] = 0
        if state['child']:
            if state['ticks'] >= after:
                finish('ran on')
            state['ticks'] += 1

    def give(code):
        ds = g.DS * 16
        g.put(ds + QUEUE_COUNT, (1).to_bytes(2, 'little'))
        g.put(ds + QUEUE, code.to_bytes(2, 'little'))

    def fork_here():
        where = {'ds': g.DS * 16, 'ss': g.reg('ss') * 16, 'sp': g.reg('sp'), 'tick': state['tick'],
                 'player': state['k'], 'draws_before': w.draws, 'save_sha256': save,
                 'pointers': {name: g.far(off) for name, off in (('speed', 0xD7D2), ('view', 0xD0C0), ('D08A', 0xD08A),
                                                                 ('D092', 0xD092), ('D096', 0xD096),
                                                                 ('DD58', 0xDD58), ('DD60', 0xDD60), ('D7BE', 0xD7BE),
                                                                 ('D7C2', 0xD7C2))},
                 'state': read_state(g)}
        where['pointers']['speed'] += 2
        (out_dir / 'where.json').write_text(json.dumps(where))
        for name, codes in table.items():
            pid = os.fork()
            if pid == 0:
                state['child'] = {'key': name, 'events_from': len(w.events), 'routines': [], 'screens_waited': 0,
                                  'trail': [], 'notices': []}
                state['from'] = w.draws
                state['script'] = list(codes[1:])
                if codes:
                    give(codes[0])
                return
            os.waitpid(pid, 0)
        os._exit(0)

    def poll(g):
        if g.image_address(g.stack_word(2), g.stack_word(0)) != '0AB9:791B':
            return
        state['k'] += 1
        if (state['child'] is None and state['tick'] >= tick_at and state['k'] == player_at
                and (g.rd(0xD0B8, 1) != 0) == bool(d0b8)):
            fork_here()

    def returned(g):
        child = state['child']
        if child and state['phase'] == 0:
            state['phase'] = 1
            child['draws_in_step'] = w.draws - state['from']
            child['state_at_return'] = read_state(g)
            child['routines_in_step'] = list(child['routines'])
            dump(child['key'], 'step')

    def waits(g):
        child = state['child']
        if child and not g.word_at(g.DS * 16 + QUEUE_COUNT):
            # the screen as it waits stays in the scratch directory (it is the original's text: never in a record)
            (out_dir / f"{child['key']}.screen{len(child['trail']):02d}").write_bytes(
                bytes(g.mem(g.far(0xDD58), 4000)))
            if state['script']:
                code = state['script'].pop(0)
            else:
                child['screens_waited'] += 1
                if child['screens_waited'] > 4:
                    finish('waits for a key')
                code = 2
            child['trail'].append([state['ticks'], state['last'], code, g.rd(0x037E, 1), g.rd(0xD0BA, 1),
                                   g.rd(0xD6E2, 1)])
            give(code)

    def notice(g):
        # the timed notice of the stoppage pass (6A7A calls 24BC:19A6 and then asks whether a key waits): a key only
        # counts when it is pressed within the time, so the next scripted key is given as the wait begins
        child = state['child']
        if child and g.image_address(g.stack_word(2), g.stack_word(0)) == '0AB9:6AFE':
            code = state['script'].pop(0) if state['script'] else None
            child['notices'].append([state['ticks'], code, g.rd(0xD6E2, 1), g.rd(0xD0BA, 1)])
            if code is not None:
                give(code)

    def halt(g):
        if state['child']:
            state['child']['state_at_return'] = state['child'].get('state_at_return')
            finish('ends the program')

    def entered(g, address):
        child = state['child']
        state['last'] = address
        if child and address not in child['routines']:
            child['routines'].append(address)

    g.code_hook('0AB9:7A02', tick)
    g.code_hook('24BC:0C58', poll)
    g.code_hook('0AB9:79EC', returned)
    g.code_hook('24BC:0C17', waits)
    g.code_hook('24BC:19A6', notice)
    g.code_hook('26C9:0116', halt)
    for address in ROUTINES:
        g.code_hook(address, lambda g, a=address: entered(g, a))
    o.week()
    if state['child']:
        finish('the week ended')


# part 3: the team screen opened by Esc during play, then the keys given each time a screen waits. Codes: Esc 1,
# Return 2, Up 5, Down 6, Home 9, Space 0x20, t 0x74. The team screen's cursor starts on its third row (PLAY GAME).
_PLAYERS = [1, 0x20]                                  # Esc at the poll, then Space: the Players list, cursor on 1
_OUT = [1, 2]                                         # leave the list (Esc), then Return on PLAY GAME
_SWAP = [6] * 10 + [2, 6, 2]                          # Return on place 11, down one, Return on place 12
SCREENS = {
    'none': [], 'none2': [],
    'leave': [1, 2],
    'other-side': [1, 5, 5, 2, 6, 6, 2],
    'match-stats': [1, 5, 2, 2, 6, 2],
    'tactics-toggle': [1, 6, 2, 9, 2, 1, 5, 2],
    'tactics-twice': [1, 6, 2, 9, 2, 2, 1, 5, 2],
    'players-look': _PLAYERS + _OUT,
    'taker': _PLAYERS + [6] * 10 + [0x74, 9, 2, 1] + _OUT,
    'captain': _PLAYERS + [6] * 9 + [0x63] + _OUT,
    'ask-substitution': _PLAYERS + [2] + _OUT,
    'ask-twice': _PLAYERS + [2, 2] + _OUT,
}
# the request and, at the stoppage that follows, its notice (Return), the team screen (Space) and the swap
SUBSTITUTION = {'none': [],                                       # nothing asked
                'notice-let-pass': _PLAYERS + [2] + _OUT,          # asked; no key at the notice
                'opened-and-left': _PLAYERS + [2] + _OUT + [2, 2],  # a key at the notice; PLAY GAME
                'substitute': _PLAYERS + [2] + _OUT + [2, 0x20] + _SWAP + _OUT}
SUBSTITUTION_TICKS = 250


# Down once, Down twice (two keys, read at two polls) ...: the four other views, by the number of presses
VIEWS = {'none': [], 'view1': [6], 'view4': [5]}
VIEWS_TICKS = 40
PAUSE = {'none': [], 'r': [0x72]}
PAUSE_TICKS = 250


def screens_record(scratch, table, after, snapshot='clock-running'):
    """The same as `keys_record`, one snapshot, over the scripted screens."""
    _, tick_at, player_at, d0b8 = next(s for s in SNAPSHOTS if s[0] == snapshot)
    out = Path(scratch)
    out.mkdir(parents=True, exist_ok=True)
    pid = os.fork()
    if pid == 0:
        snapshot_runs(tick_at, player_at, d0b8, out, table, after)
        os._exit(1)
    os.waitpid(pid, 0)
    return {'schema': 'onenil-arch/t639-screens/1', 'save': SAVE, 'policy': POLICY, 'after_ticks': after,
            'scripts': table, 'snapshot': read_runs(out, table)}


def read_runs(out, names):
    """The children's files of one snapshot, each dump replaced by how it differs from the no-key child's."""
    where = json.loads((out / 'where.json').read_text())
    where.pop('save_sha256')
    plain = json.loads((out / 'none.draws').read_text())
    base = {s: (out / f'none.{s}').read_bytes() for s in ('step', 'later')}
    runs = {}
    for key in names:
        child = json.loads((out / f'{key}.json').read_text())
        del child['key']
        for suffix, dumped in base.items():
            path = out / f'{key}.{suffix}'
            if path.exists():
                child[f'differs_{suffix}'] = classify(differing(dumped, path.read_bytes()), where)
        own = json.loads((out / f'{key}.draws').read_text())
        first = next((i for i, (x, y) in enumerate(zip(plain, own)) if x != y), None)
        child['first_differing_draw'] = first if first is None else {'index': first, 'none': plain[first],
                                                                    'this': own[first]}
        runs[key] = child
    return {'where': where, 'runs': runs}


def keys_record(scratch):
    """One snapshot per child process of this one (the emulator is not reusable after a run)."""
    record = {'schema': 'onenil-arch/t639-keys/1', 'save': SAVE, 'policy': POLICY, 'after_ticks': AFTER_TICKS,
              'keys': KEYS, 'snapshots': {}}
    for name, tick_at, player_at, d0b8 in SNAPSHOTS:
        out = Path(scratch) / name
        out.mkdir(parents=True, exist_ok=True)
        pid = os.fork()
        if pid == 0:
            snapshot_runs(tick_at, player_at, d0b8, out)
            os._exit(1)
        os.waitpid(pid, 0)
        record['save_sha256'] = json.loads((out / 'where.json').read_text())['save_sha256']
        record['snapshots'][name] = read_runs(out, KEYS)
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--polls', type=int)
    parser.add_argument('--keys', help='a scratch directory for the dumps: fork a run per key, write keys-rNNNN.json')
    parser.add_argument('--screens', help='a scratch directory: part 3, write screens-rNNNN.json')
    parser.add_argument('--substitution', help='a scratch directory: the whole substitution, write sub-rNNNN.json')
    parser.add_argument('--views', help='a scratch directory: the views over a longer run, write views-rNNNN.json')
    parser.add_argument('--pause', help='a scratch directory: R with the clock stopped, write pause-rNNNN.json')
    args = parser.parse_args()
    lock = open(ROOT / '.cache/capture.lock', 'w')
    fcntl.flock(lock, fcntl.LOCK_EX)
    if args.polls:
        record = polls(10, 130)
        with open(HERE / f'polls-r{args.polls:04d}.json', 'x') as out:
            json.dump(record, out, separators=(',', ':'))
            out.write('\n')
    if args.keys:
        n = 1
        while (HERE / f'keys-r{n:04d}.json').exists():
            n += 1
        record = keys_record(args.keys)
        with open(HERE / f'keys-r{n:04d}.json', 'x') as out:
            json.dump(record, out, separators=(',', ':'))
            out.write('\n')
    for scratch, stem, table, after in ((args.screens, 'screens', SCREENS, AFTER_TICKS),
                                        (args.substitution, 'sub', SUBSTITUTION, SUBSTITUTION_TICKS),
                                        (args.views, 'views', VIEWS, VIEWS_TICKS),
                                        (args.pause, 'pause', PAUSE, PAUSE_TICKS)):
        if scratch:
            n = 1
            while (HERE / f'{stem}-r{n:04d}.json').exists():
                n += 1
            record = screens_record(scratch, table, after, 'clock-stopped' if stem == 'pause' else 'clock-running')
            with open(HERE / f'{stem}-r{n:04d}.json', 'x') as out:
                json.dump(record, out, separators=(',', ':'))
                out.write('\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
