#!/usr/bin/env python3
"""T640 (F635): make the watched match's screens again from the listings and compare them with the records.

    python3 runs/T640/check.py --check           draw every state of the newest record of each screen and compare
    python3 runs/T640/check.py --record N [SCREEN ...]   write <screen>-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't640_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
_MACHINE = []
CACHE = {}


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def run_state(m, screen, name, patches=()):
    routine, words, table = STATES.SCREENS[screen]
    world, keys, extra = (tuple(table[name]) + ({},))[:3]
    ds, regions = STATES.world(ORACLE, **world)
    m.presses = list(extra.get('presses', ()))
    m.pokes = extra.get('pokes', {})
    m.stops = tuple(extra.get('stops', ()))
    m.printer = extra.get('printer', 0x90)
    m.watch(list(m.pokes) + list(m.stops))
    words = extra.get('words', words)
    keys = list(keys)
    if 'queue' in extra:                        # a key already waiting when the routine asks for one
        patches = tuple(patches) + ((ORACLE.DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little')),
                                    (ORACLE.DS_SEG * 16 + 0xDE90, extra['queue'][0].to_bytes(2, 'little')))
    m.stopped = False
    result = m.run(routine, words, ds, regions, keys, patches=patches, near=routine in STATES.NEAR)
    result['returned'] = result['returned'] or m.stopped
    if extra.get('final') and result['returned']:        # the screen as the routine leaves it
        m.take(m.uc, None)
        m.shots[-1]['caller'] = 'returned'
        result['shots'] = m.shots
    return world, keys, extra, result


def draw(screen, states=None, patches=()):
    """The record of one screen: one entry for each place the screen is taken (a key read, or a timed delay)."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    routine, _, table = STATES.SCREENS[screen]
    out, used = [], set()
    for name in states or table:
        world, keys, extra, result = run_state(m, screen, name, patches)
        shots, taken = result['shots'], []
        for at, shot in enumerate(shots):
            inputs = {'world': world, 'keys_before': list(taken)}
            inputs.update({k: v for k, v in extra.items() if k in ('presses', 'queue', 'words', 'printer')})
            if extra.get('pokes'):
                inputs['frame'] = [[a - ORACLE.SS_SEG * 16, d] for items in extra['pokes'].values() for a, d in items]
            if 'entry' in extra:
                inputs['entry'] = extra['entry']
            entry = {'name': name, 'capture': at, 'inputs': inputs,
                     'caller': shot['caller'], 'cursor_before': shot['cursor'], 'key': shot['key'],
                     'cursor_after': shots[at + 1]['cursor'] if at + 1 < len(shots) else None}
            if shot['key'] is not None:
                taken.append(shot['key'])
            if 'n' in shot:
                entry['n'] = shot['n']
            if at + 1 == len(shots):
                entry['ends'] = {'returned': result['returned'], 'keys_left': len(m.keys)}
            entry.update(ORACLE.split(shot['screen'], shot['origin']))
            used.update(entry['screens'].values())
            out.append(entry)
    return {'task': 'T640', 'edition': '96', 'screen': screen, 'routine': routine,
            'stored_screens': [stored_screen(at) for at in sorted(used)], 'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest_path(screen):
    return sorted(HERE.glob(f'{screen}-r*.json'))[-1]


def latest(screen):
    return json.loads(latest_path(screen).read_text())


def captures(record, state):
    return [s for s in record['states'] if s['name'] == state]


def printed_text(capture, row):
    """The printed characters of one row of a capture, a blank where nothing was printed."""
    line = [' '] * 80
    for r, column, code, _ in capture['cells']:
        if r == row and code is not None:
            line[column - 1] = bytes([code or 32]).decode('cp437')
    return ''.join(line)


def differences(record, fresh):
    """What in `record` the fresh drawing does not give."""
    out = []
    if record['stored_screens'] != fresh['stored_screens']:
        out.append('the stored screens differ')
    a = {(s['name'], s['capture']): s for s in record['states']}
    b = {(s['name'], s['capture']): s for s in fresh['states']}
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            out.append(f'{key}: only on one side')
            continue
        for field in sorted(set(a[key]) | set(b[key])):
            if a[key].get(field) != b[key].get(field):
                out.append(f'{key}: {field} differs')
    return out


def altered_stored_screens(blocks):
    """Patches that change every character byte of these stored screens (to another printable character)."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for block in sorted(blocks):
        for at in ORACLE.walk_block(ds, block)[1]:
            patches.append((ORACLE.DS_SEG * 16 + at, bytes([0x7E if ds[at] != 0x7E else 0x7D])))
    return patches


def leaks(screen):
    """The recorded cells that change when the stored screens' characters are changed: they came from a stored screen
    after all. None is allowed (rule 14)."""
    record = latest(screen)
    m = machine()
    m.decoded = set()
    draw(screen)                        # every stored screen the states decode, whether or not a cell of it is left
    blocks = m.decoded | {s['ds'] for s in record['stored_screens']}
    fresh = json.loads(json.dumps(draw(screen, patches=altered_stored_screens(blocks))))
    after = {(s['name'], s['capture']): {(c[0], c[1]): c[2] for c in s['cells']} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['capture'])
        for row, column, code, _ in state['cells']:
            if code is not None and after.get(key, {}).get((row, column), code) != code:
                out.append((key, row, column))
    return out


def drawing_problems(screen):
    """The screen's newest record against a fresh drawing of it."""
    return [f'{screen}: {x}' for x in differences(latest(screen), json.loads(json.dumps(draw(screen))))]


def leak_problems(screen):
    return [f'{screen}: a stored screen\'s cell is written out: {x}' for x in leaks(screen)[:5]]


def record_problems(screens=None):
    out = []
    for screen in screens or STATES.SCREENS:
        out += drawing_problems(screen)
        out += leak_problems(screen)
    return out


# ---------------------------------------------------------------- the model of the keys against the machine code

U, D, R, E, H = 5, 6, 2, 1, ord('H')
SQUAD = 16
CLUB = 'MADE UP TOWN'
ORDER_LINK = 0x7000


def position_names():
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    return [bytes(ds[a + 1:a + 1 + ds[a]]).decode('cp437') for a in range(0x8724, 0x8724 + 14 * 0x13, 0x13)]


def players(marks, squad=SQUAD):
    """The made-up squad as the model reads it: place -> player (places from 1; player `place` of the human club)."""
    out = {}
    for place in range(1, squad + 1):
        position = STATES.T629.POSITIONS[(place - 1) % 16]
        out[place] = {'pos': position, 'natural': position, 'fitness': 20, 'status': 0}
    field = {('p8', 6): 'pos', ('p8', 7): 'natural', ('p15', 8): 'fitness', ('p15', 0x0B): 'status'}
    for table, place, offset, value in marks:
        out[place][field[table, offset]] = value
    return out


def names(squad=SQUAD):
    return {place: f'PLAYER {chr(64 + place)}' for place in range(1, squad + 1)}


def row25(shot):
    """The printed cells of row 25 of a shot."""
    line = [' '] * 80
    for column in range(80):
        at = 160 * 24 + 2 * column
        if shot['origin'][at] == 'P':
            line[column] = bytes([shot['screen'][at] or 32]).decode('cp437')
    return ''.join(line)


def observe(case):
    """What the machine code shows for one case (cached: the model is not asked)."""
    key = repr(case)
    if key in CACHE:
        return CACHE[key]
    kind = case[0]
    if len(_MACHINE) < 2:
        _MACHINE[:] = [machine(), ORACLE.Machine(track_stack=False)]
    m = _MACHINE[1]
    m.presses, m.pokes, m.stops, m.printer = [], {}, (), 0x90
    if kind == 'list':
        _, world, keys = case
        ds, regions = STATES.world(ORACLE, **world)
        result = m.run('0AB9:CBF0', [1], ds, regions, list(keys))
        out = []
        for shot in result['shots']:
            cursor = shot['cursor']
            full, picked = row25(shot).strip(), cursor['picked']
            text = full if 'hit any key' in full else (None if picked else row25(shot)[:23].strip())
            out.append((cursor['DS:037E'], picked, cursor['first'] if picked else None, text))
    elif kind == 'menu':
        _, keys = case
        ds, regions = STATES.world(ORACLE, **case_world(case))
        result = m.run('0AB9:D5D6', [1], ds, regions, list(keys), near=True)
        out = [(s['cursor']['item'], s['cursor']['side'], 'hit any key' in row25(s)) for s in result['shots']]
    elif kind == 'verdict':
        _, world = case
        ds, regions = STATES.world(ORACLE, **world)
        m.pokes = {0x0AB9 * 16 + 0xD29E: [(STATES.SS + ORDER_LINK - 4, [STATES.OTHER])]}
        m.watch(list(m.pokes))
        result = m.run('0AB9:D29E', [ORDER_LINK], ds, regions, [E], near=True)
        assert result['returned']
        message = [row25(s).strip() for s in result['shots']]
        out = (bool(result['al']), message[0] if message else None)
    elif kind == 'order':
        _, marks, keys = case
        ds, regions = STATES.world(ORACLE, squad=SQUAD, marks=marks)
        m.pokes = {STATES.ORDER_ENTRY: [(STATES.SS + ORDER_LINK - 0x1F, [1])]}
        m.watch(list(m.pokes))
        result = m.run('0AB9:7EF0', [ORDER_LINK], ds, regions, list(keys), near=True)
        out = [(s['cursor']['selection'], s['cursor']['picked']) for s in result['shots']]
    else:
        _, number, pressed = case
        ds, regions = STATES.world(ORACLE, records=[('game', 2, [number])])
        patches = () if pressed is None else ((ORACLE.DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little')),
                                              (ORACLE.DS_SEG * 16 + 0xDE90, pressed.to_bytes(2, 'little')))
        result = m.run('0AB9:78B7', [], ds, regions, [], patches=patches, near=True)
        assert result['returned']
        m.take(m.uc, None)
        shot = m.shots[-1]
        shown = ''.join(chr(shot['screen'][160 * 24 + 2 * c]) for c in range(80) if shot['origin'][160 * 24 + 2 * c] == 'P')
        out = (shown.strip(), shot['n'])
    CACHE[key] = out
    return out


def case_world(case):
    """The menu's cases run in the plain match day."""
    return {}


def rule(case, model):
    kind = case[0]
    if kind == 'list':
        _, world, keys = case
        state = {'over': world.get('over', 0), 'mode': world.get('mode', 0), 'subs': world.get('subs', 9),
                 'used': world.get('used', 0), 'requested': world.get('requested', 0), 'offered': world.get('offered', 0)}
        return model.squad_list(state, players(world.get('marks', ())), names(), keys)
    if kind == 'menu':
        got = model.menu(case[1], model.verdict(list(players(()).values()), position_names()))
        return got
    if kind == 'verdict':
        squad = players(case[1].get('marks', ()), case[1].get('squad', SQUAD))
        suffix = model.verdict([squad.get(p) for p in range(1, 12)], position_names())
        return (suffix is None, None if suffix is None else f'{CLUB}{suffix} : hit any key')
    if kind == 'order':
        _, marks, keys = case
        squad = players(marks)
        unfit = {place for place in range(1, 12) if model.unavailable(squad[place])}
        return model.order(unfit, keys)
    shown, number = model.line(case[1], case[2])
    return (f'{shown}', number)


def walk(row, last):
    """The keys that take the list's cursor from row 1 to `row`, down or up."""
    return [D] * (row - 1) if row - 1 <= last - row + 1 else [U] * (last - row + 1)


def list_cases():
    last = {0: 20, 1: 14}

    def pair(world, first, second):
        a = walk(first, last[world.get('mode', 0)])
        rows = last[world.get('mode', 0)]
        step = (second - first) % rows
        b = [D] * step if step <= rows - step else [U] * (rows - step)
        return ('list', dict(world, offered=1), tuple(a + [R] + b + [R, E, E, E]))

    cases = [('list', {}, (D, D, U, U, U, D, R, R, R, H, E, E)),
             ('list', {'mode': 1}, (U, D, D, U, E)),
             ('list', {'over': 1}, (R, E)), ('list', {'subs': 0}, (R, R, E)), ('list', {'subs': 1, 'used': 1}, (R, E)),
             ('list', {'subs': 0, 'offered': 1}, (R, E)), ('list', {'requested': 1}, (R, E)),
             ('list', {'offered': 1}, (R, E, E, E))]
    cases += [pair({}, 2, 12), pair({}, 12, 2), pair({}, 2, 3), pair({}, 13, 14), pair({}, 11, 12), pair({}, 12, 11),
              pair({}, 2, 11), pair({}, 11, 13), pair({}, 1, 13), pair({}, 19, 2), pair({}, 2, 19)]
    # the keeper coming on for an outfield player; for the keeper; with the keeper at another place of the eleven
    cases += [pair({}, 11, 12), pair({}, 1, 12), pair({'marks': [('p8', 1, 6, 3), ('p8', 1, 7, 3), ('p8', 11, 7, 0)]}, 2, 12),
              pair({'marks': [('p8', 1, 7, 3), ('p8', 11, 7, 0)]}, 11, 12),
              pair({'marks': [('p8', 1, 7, 3), ('p8', 11, 7, 0), ('p15', 11, 8, 0)]}, 2, 12),
              pair({'marks': [('p15', 1, 8, 0)]}, 2, 12), pair({'mode': 1}, 1, 12), pair({'mode': 1, 'used': 1}, 1, 12),
              pair({'mode': 1}, 2, 13), pair({'mode': 1, 'subs': 0}, 12, 2), pair({'mode': 1, 'subs': 0}, 13, 2),
              pair({'subs': 1}, 1, 12)]
    # the goalkeeper's place used, then a second pick of an outfield player: the count left in `D6E0` is what refuses
    on_then_off = walk(1, 14) + [R] + [D] * 11 + [R] + [U] * 10 + [R, E, E]
    cases.append(('list', {'offered': 1, 'mode': 1, 'subs': 1}, tuple(on_then_off)))
    for value in (0, 1, 127, 128, 255):
        cases.append(pair({'marks': [('p15', 13, 8, value)]}, 2, 13))
    for bit in (0x80, 0x40, 0x20, 0x10, 0x08, 0x04, 0x02, 0x01):
        cases.append(pair({'marks': [('p15', 13, 0x0B, bit)]}, 2, 13))
    for bit in (0x20, 0x10, 0x80):
        cases.append(pair({'marks': [('p15', 2, 0x0B, bit)]}, 2, 13))
    cases.append(pair({'marks': [('p8', 2, 7, 0)]}, 2, 13))
    return cases


def verdict_cases():
    base = [('verdict', {}), ('verdict', {'squad': 10}), ('verdict', {'squad': 1})]
    for place, position in ((2, 0), (11, 0), (12, 0), (1, 3)):
        base.append(('verdict', {'marks': [('p8', place, 6, position)]}))
    for position in (1, 2, 12, 13):
        for count in (3, 4):
            base.append(('verdict', {'marks': [('p8', place, 6, position if place < 2 + count else 5)
                                              for place in range(2, 12)]}))
    base.append(('verdict', {'marks': [('p8', 2, 6, 0), ('p15', 1, 8, 0)]}))
    base.append(('verdict', {'marks': [('p8', 2, 6, 0), ('p15', 2, 0x0B, 0x20)]}))
    base.append(('verdict', {'marks': [('p8', 2, 6, 0), ('p15', 2, 8, 128)]}))
    return base


def menu_cases():
    return [('menu', (D, D, D, D, U, U, U, U, U, E)), ('menu', (U, U, R, R, R)), ('menu', (R,))]


def order_cases():
    cases = [('order', (), (D, D, U, U, U, 7, 8, 8, E, R, E, E, E)), ('order', (), (R,) * 11),
             ('order', (), (R, R, R, E, U, R, 8, 8, R)), ('order', (), (R, R, U, U, R, 7, 8, R, E, D, U)),
             ('order', (('p15', 5, 0x0B, 0x20),), (R,) * 10), ('order', (('p15', 11, 8, 0),), (U, D, R, D, D)),
             ('order', (('p15', 2, 8, 0), ('p15', 3, 8, 0)), (D, U, R, R, E, 7, 8)),
             ('order', (('p15', 1, 8, 0),), (R, U, D, R))]
    rng = random.Random(640)
    for _ in range(3):
        unfit = rng.sample(range(2, 12), rng.choice([0, 1, 2]))
        cases.append(('order', tuple(('p15', p, 8, 0) for p in unfit),
                      tuple(rng.choice([R, R, R, E, U, D, 7, 8]) for _ in range(12))))
    return cases


def line_cases():
    return [('line', n, k) for n in (0, 1, 29, 30, 31) for k in (None, 7, 8)]


def random_list_cases(count=10):
    rng = random.Random(641)
    cases = []
    for _ in range(count):
        world = {'offered': rng.choice([0, 1, 1]), 'subs': rng.choice([0, 1, 9]), 'mode': rng.choice([0, 1]),
                 'used': rng.choice([0, 0, 1]), 'requested': rng.choice([0, 1])}
        if world['mode'] and world['used'] > world['subs']:
            world['used'] = 0                           # the count is a word that would wrap below zero
        keys = tuple(rng.choice([D, D, D, U, R, R, E]) for _ in range(20))
        cases.append(('list', world, keys))
    return cases


def all_cases():
    return verdict_cases() + line_cases() + menu_cases() + order_cases() + list_cases() + random_list_cases()


def comparison_problems(model=MODEL, cases=None):
    """The model against the machine code."""
    problems = []
    for case in all_cases() if cases is None else cases:
        want = observe(case)
        try:
            got = rule(case, model)
        except Exception as e:            # a model that fails is a problem found
            got = f'fails with {e!r}'
        if got != want:
            problems.append(f'{case}: the machine code shows {want}, the model {got}')
            if len(problems) >= 5:
                break
    return problems


def problems():
    return comparison_problems() + record_problems()


# ---------------------------------------------------------------- the parts of `--check`, run side by side

PART_JOBS = 4


def parts():
    """The independent parts of `problems()`: the model, and for every screen its drawing and its leak check (the slow screens first)."""
    screens = sorted(STATES.SCREENS, key=lambda screen: -latest_path(screen).stat().st_size)
    return ['model'] + [f'{kind}:{screen}' for screen in screens for kind in ('leaks', 'drawing')]


def part_problems(part):
    if part == 'model':
        return comparison_problems()
    kind, screen = part.split(':')
    return {'drawing': drawing_problems, 'leaks': leak_problems}[kind](screen)


def run_part(part, script):
    """One part in a process of its own: its problem lines; a part that does not end with its own `done` line is a problem too."""
    got = subprocess.run([sys.executable, '-B', str(script), '--part', part], capture_output=True, text=True)
    lines = got.stdout.splitlines()
    if got.returncode == 0 and lines == [f'done {part}']:
        return []
    found = [line for line in lines if line != f'done {part}']
    return found or [f'{part}: the part did not finish (exit {got.returncode}): {got.stderr.strip()[-300:]}']


def side_by_side(script=None):
    """What `problems()` finds, from at most PART_JOBS processes at once."""
    with ThreadPoolExecutor(PART_JOBS) as pool:
        return [line for lines in pool.map(lambda part: run_part(part, script or HERE / 'check.py'), parts()) for line in lines]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
    parser.add_argument('--part')
    parser.add_argument('screens', nargs='*')
    args = parser.parse_args()
    if args.record:
        for screen in args.screens or STATES.SCREENS:
            path = HERE / f'{screen}-r{args.record:04d}.json'
            if not path.exists():
                with open(path, 'x') as out:
                    out.write(text(draw(screen)))
                print(path.name, path.stat().st_size)
        return 0
    if args.part:
        found = part_problems(args.part)
        for line in found:
            print(line)
        print('done', args.part)
        return 1 if found else 0
    found = side_by_side()
    for line in found[:30]:
        print(line)
    print('T640 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
