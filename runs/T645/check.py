#!/usr/bin/env python3
"""T645 (F640): make the captain and set-piece screens again from the listings and compare them with the records.

    python3 -B runs/T645/check.py --check        every part, side by side (the parts: records, leak, model)
    python3 -B runs/T645/check.py --part NAME    one part
    python3 -B runs/T645/check.py --record N     write screens-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

from unicorn import x86_const as X

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't645_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
PARTS = ('records', 'leak', 'model')
_MACHINE, CACHE = [], {}
# routine -> its length: the listing's bytes the screens and the model rest on are pinned by digest in `pins.json`
PINS = {
    '0AB9:B6BD': 1054,
    '0AB9:1539': 278,
    '0AB9:13B8': 157,
    '0AB9:1455': 228,
    '0AB9:577F': 100,
    '0AB9:5902': 148,
    '24BC:19A6': 71,
    '24BC:042B': 97,
    '232A:099B': 36,
    '232A:0E60': 100,
    '232A:0EC4': 82,
}


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def routine_bytes(where):
    seg, off = (int(part, 16) for part in where.split(':'))
    code = ORACLE.BASE.image()
    return bytes(code.get(seg * 16 + off + k, 0x100) & 0xFF for k in range(PINS[where]))


def pin_problems():
    pins = json.loads((HERE / 'pins.json').read_text())
    return [f'the bytes of {w} differ' for w in PINS if hashlib.sha256(routine_bytes(w)).hexdigest() != pins[w]]


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def run(m, routine, words, world, keys, extra, patches=()):
    ds, regions = STATES.world(ORACLE, **world)
    if 'queue' in extra:                        # a key already waiting when the screen opens
        patches = tuple(patches) + ((ORACLE.DS_SEG * 16 + 0xDE8E, (1).to_bytes(2, 'little')),
                                    (ORACLE.DS_SEG * 16 + 0xDE90, extra['queue'].to_bytes(2, 'little')))
    result = m.run(routine, list(words), ds, regions, list(keys), patches=patches, near=True, max_steps=ORACLE.MAX_STEPS)
    result['ax'] = m.uc.reg_read(X.UC_X86_REG_AX)
    result['keys_left'] = len(m.keys)
    return result


def draw(patches=(), states=None):
    """The record: one entry for each place the screen is taken (the start of a timed delay, or a wait for a key)."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    out, used = [], set()
    for name in states or STATES.STATES:
        world, routine, words, keys, extra = STATES.STATES[name]
        result = run(m, routine, words, world, keys, extra, patches)
        ends = {'returned': result['returned'], 'keys_left': result['keys_left']}
        if routine == STATES.B6BD:
            ends['ax'] = result['ax']
        if not result['shots']:
            out.append({'name': name, 'capture': None, 'routine': routine, 'ends': ends})
        for at, shot in enumerate(result['shots']):
            entry = {'name': name, 'capture': at, 'routine': routine, 'kind': shot['kind'],
                     'cursor': shot['cursor'], 'key': shot['key'], 'ticks': shot['ticks']}
            if at + 1 == len(result['shots']):
                entry['ends'] = ends
            entry.update(ORACLE.split(shot['screen'], shot['origin']))
            used.update(entry['screens'].values())
            out.append(entry)
    inputs = {n: {'world': s[0], 'words': list(s[2]), 'keys': s[3], **s[4]} for n, s in STATES.STATES.items()
              if states is None or n in states}
    return {'task': 'T645', 'edition': '96', 'inputs': inputs,
            'stored_screens': [stored_screen(at) for at in sorted(used)], 'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest_path():
    return sorted(HERE.glob('screens-r*.json'))[-1]


def latest():
    return json.loads(latest_path().read_text())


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
    for field in ('inputs', 'stored_screens'):
        if record[field] != json.loads(json.dumps(fresh[field])):
            out.append(f'the {field} differ')
    a = {(s['name'], s['capture']): s for s in record['states']}
    b = {(s['name'], s['capture']): s for s in json.loads(json.dumps(fresh['states']))}
    out += [f'{key}: only in one of the two' for key in sorted(a.keys() ^ b.keys(), key=str)]
    for key in sorted(a.keys() & b.keys(), key=str):
        out += [f'{key}: {f} differs' for f in sorted(a[key].keys() | b[key].keys()) if a[key].get(f) != b[key].get(f)]
    return out


def leak_problems(record):
    """Every character of every stored screen changed, the screens drawn again: no recorded character may change."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for stored in record['stored_screens']:
        _, places, _ = ORACLE.walk_block(ds, stored['ds'])
        patches += [(ORACLE.DS_SEG * 16 + p, bytes([ds[p] % 0xFD + 1])) for p in places]
    fresh = draw(patches=patches)
    out = []
    a = {(s['name'], s['capture']): s for s in record['states']}
    b = {(s['name'], s['capture']): s for s in fresh['states']}
    if a.keys() != b.keys():
        return ['the changed stored screens change the captures']
    for key in a:
        for field in ('mask', 'cells'):
            if a[key].get(field) != json.loads(json.dumps(b[key].get(field))):
                out.append(f'{key}: {field} follows a stored screen\'s characters')
    return out


# ---- the model against the machine code ----------------------------------------------------------------------------
def place_of(pid):
    return pid % STATES.RIVALS if pid else 0


def fit_places(world, base=0):
    """The places of the eleven that can play: fitness, and none of the status bits of `1B55:4F89`."""
    out = set(range(1, STATES.ELEVEN + 1)) - set(world.get('injured', ()))
    for table, pid, offset, value in world.get('marks', ()):
        if table == 'p15' and offset == 0x0B and value & 0xA6:
            out.discard(pid - base)
    return out


def computer_pick(world, duty, side):
    """The computer's choice for the duty, from `13B8` or `1455` run alone (F357)."""
    key = ('pick', repr(world), duty, side)
    if key not in CACHE:
        m = machine()
        if duty == STATES.CAPTAIN:
            pid = run(m, '0AB9:13B8', (side,), world, [], {})['ax']
        else:
            code = ORACLE.LISTING.data_bytes(0x9F6 + duty, 0x9F7 + duty)[0]
            result = run(m, '0AB9:1455', (side, code, duty), world, [], {})
            at = 0xCF5C + 10 * side + 2 * duty
            pid = int.from_bytes(result['ds'][at:at + 2], 'little')
        CACHE[key] = place_of(pid)
    return CACHE[key]


def observe(case):
    """What the machine code does in a case."""
    key = repr(case)
    if key not in CACHE:
        kind, world, data = case
        m = machine()
        if kind == 'pick':
            duty, events = data
            result = run(m, STATES.B6BD, (STATES.SIDE, duty), world, events, {})
            shots = [(s['kind'], s['cursor']['selection'], s['cursor']['DS:9A2A'], s['key'], s['ticks'])
                     for s in result['shots']]
            CACHE[key] = (result['returned'], shots, place_of(result['ax']))
        elif kind == 'piece':
            side, duty = data
            result = run(m, STATES.T5902, (side, duty, 9), world, [], {})
            CACHE[key] = (result['returned'], len(result['shots']))
        else:
            result = run(m, STATES.T1539, (), world, [], {})
            CACHE[key] = (result['returned'], [0 if s['cursor']['answer'] > STATES.RIVALS else 1 for s in result['shots']])
    return CACHE[key]


ALPHABET = (1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 0x20, 0xCD, ord('C'), ord('c'), ord('x'), 3, 4)


def random_events(rng, duty):
    events = []
    for _ in range(rng.randrange(0, 5)):
        key = rng.choice(ALPHABET + (5, 6, 5, 6))
        events.append((rng.choice((0, 0, 1, 7, 180, 181, 182)), key))
        if key == 0xCD:                        # the print question: keys it ignores, then an answer (never Yes)
            events += rng.choice(([], [2], [6, ord('x')])) + [rng.choice((1, ord('n'), ord('N')))]
        elif key == 0x20 and duty != STATES.CAPTAIN:
            events.append(rng.choice((1, 2, 5, 6, ord('n'), ord('x'))))
    return events


def cases():
    rng = random.Random(645)
    out = []
    # the boundaries: every key once on a cursor in the middle, at the top and at the bottom; the delay's last tick
    for duty in (STATES.CAPTAIN, STATES.PENALTY):
        for holder in (1, 6, 11):
            for key in ALPHABET:
                events = [(0, key)]
                if key == 0xCD:
                    events += [6, ord('n')]
                elif key == 0x20 and duty != STATES.CAPTAIN:
                    events.append(6)
                out.append(('pick', {'holder': holder, 'skills': [(8, 7)]}, (duty, events)))
    for ticks in (179, 180, 181, 182):
        out.append(('pick', {}, (STATES.CORNER, [(ticks, 6)])))
    for world in ({'holder': 0}, {'holder': 12}, {'holder': 11}, {'holder': 1, 'injured': [1]},
                  {'holder': 5, 'injured': [5], 'skills': [(9, 7)]}, {'holder': 3, 'injured': list(range(1, 12))}):
        for duty in STATES.DUTIES.values():
            out.append(('pick', world, (duty, [(0, 2)])))
            out.append(('pick', world, (duty, [])))
    for _ in range(60):
        duty = rng.choice(list(STATES.DUTIES.values()))
        world = {'holder': rng.randrange(17), 'injured': rng.sample(range(1, 17), rng.randrange(0, 4)),
                 'skills': [(rng.randrange(1, 12), rng.randrange(8))]}
        out.append(('pick', world, (duty, random_events(rng, duty))))
    # the check after the team screen (`1539`)
    for playing in (0, 1):
        for auto in (0, 1):
            for holder in (0, 4, 13):
                out.append(('check', {'holder': holder, 'playing': playing, 'auto': auto}, None))
                out.append(('check', {'holder': holder, 'playing': playing, 'auto': auto, 'rival_human': True}, None))
    # the taker's screen at a set piece (`5902`)
    for auto in (0, 1):
        for side in (0, 1):
            for duty in (STATES.CORNER, STATES.PENALTY, STATES.FREE_KICK, STATES.GOAL_KICK):
                out.append(('piece', {'auto': auto}, (side, duty)))
                out.append(('piece', {'auto': auto, 'rival_human': True}, (side, duty)))
    for _ in range(24):
        injured = rng.sample(range(1, 12), rng.randrange(0, 3))
        world = {'holder': rng.choice((0, 1, 4, 11, 13)), 'injured': injured, 'rival_human': rng.random() < 0.5,
                 'marks': [('p15', STATES.RIVALS + p, 0x0B, rng.choice((0x80, 0x20, 0x04, 0x02, 0x10, 0x08)))
                           for p in rng.sample(range(1, 12), rng.randrange(0, 3))]}
        out.append(('check', world, None))
    return out


def model_answer(model, case):
    """What the model says of the same case."""
    kind, world, data = case
    holder = world.get('holder', 4)
    if kind == 'piece':
        side = data[0]
        return True, int(model.set_piece(side == STATES.SIDE or world.get('rival_human'), world.get('auto', 0)))
    if kind == 'pick':
        duty, events = data
        fit = fit_places(world)
        shots, place = model.session(duty, holder, fit, computer_pick(world, duty, STATES.SIDE), events)
        return True, [tuple(s) for s in shots], place
    sides = [(bool(world.get('rival_human')), holder, fit_places(world, STATES.RIVALS)),
             (True, holder, fit_places(world))]
    # a player hurt by `injured` is one of the manager's side (`states.world`): the computer's side is hurt by `marks`
    sides[0] = (sides[0][0], holder, sides[0][2] | set(world.get('injured', ())))
    return True, model.asked(world.get('playing', 1), world.get('auto', 0), sides)


def comparison_problems(model=MODEL, only=None):
    out = []
    for case in only or cases():
        seen = observe(case)
        try:
            said = model_answer(model, case)
        except Exception as error:                          # a wrong rule may fail instead of answering
            said = repr(error)
        if said != seen:
            out.append(f'{case}: the machine {seen}, the model {said}')
    return out


PROBLEMS = {'records': lambda: pin_problems() + differences(latest(), draw()),
            'leak': lambda: leak_problems(latest()),
            'model': comparison_problems}


def part(name):
    problems = PROBLEMS[name]()
    for line in problems[:20]:
        print(line)
    if problems:
        print(f'{name}: {len(problems)} problem(s)')
        return 1
    print(f'{name}: done, no problem')
    return 0


def side_by_side():
    """Each part in a process of its own, at most four at once; a part passes only if it exits 0 and says it is done."""
    procs = {name: subprocess.Popen([sys.executable, '-B', str(Path(__file__)), '--part', name],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for name in PARTS}
    failed = []
    for name, proc in procs.items():
        output = proc.communicate()[0]
        sys.stdout.write(output)
        if proc.returncode != 0 or f'{name}: done, no problem' not in output:
            failed.append(name)
    print('failed: ' + ', '.join(failed) if failed else 'T645 check: every part done, no problem')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--part', choices=PARTS)
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        path = HERE / f'screens-r{args.record:04d}.json'
        if path.exists():
            raise SystemExit(f'{path} exists: a record is never overwritten')
        path.write_text(text(draw()))
        print(path)
        return 0
    if args.part:
        return part(args.part)
    return side_by_side()


if __name__ == '__main__':
    raise SystemExit(main())
