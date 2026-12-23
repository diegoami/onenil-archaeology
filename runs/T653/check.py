#!/usr/bin/env python3
"""T653 (F648): draw the week's boxes again from the listings, and compare the key rule (`model.py`) with the machine code.

    python3 runs/T653/check.py --check            the three parts side by side
    python3 runs/T653/check.py --part NAME        one of records, leak, model
    python3 runs/T653/check.py --record N         write <box>-r000N.json (append-only)

The capture lock is not needed (the listing's code runs in Unicorn, no emulator of the original). `.cache` is not read.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't653_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
_MACHINES = {}


def machine_of(tracking):
    if tracking not in _MACHINES:
        _MACHINES[tracking] = ORACLE.Machine(tracking)
    return _MACHINES[tracking]


def run(box, world, keys, tracking=False, patches=()):
    """One call of the routine that shows `box` in the made-up `world`, with `keys` at its key reads."""
    routine, words, ds, regions, near, frame = STATES.build(ORACLE, BOXES[box], **world)
    m = ORACLE.Machine(tracking) if patches else machine_of(tracking)
    return m.call(routine, words, ds, regions, keys, near=near, frame=frame, patches=patches)


# the box -> the routine's kind in `states.py`
BOXES = {'offer': 'offer', 'offer, free': 'offer', 'youth': 'youth', 'keep': 'season', 'retiring': 'season', 'retired': 'season', 'debt': 'debt'}
DEBT = -50_000_000
# the box -> the world in which it is shown
WORLDS = {'offer': {}, 'offer, free': {'weeks': 0}, 'youth': {'age': 17, 'weeks': 0}, 'keep': {'age': 25, 'limit': 30, 'mark': 1},
          'retiring': {'age': 29, 'limit': 25}, 'retired': {'age': 30, 'limit': 25}, 'debt': {'funds': DEBT}}

# the recorded states: record -> [(name, box, world's changes, keys)]
K = {c: ord(c) for c in 'nNyYx '}
NAMED = {
    'offer': [
        ('contract: no', 'offer', {}, [K['n']]),
        ('contract: the other page and back, Esc', 'offer', {}, [13, 13, 1]),
        ('contract: keys it ignores', 'offer', {}, [2, K['x'], K[' '], 5, 1]),
        ('contract: yes', 'offer', {}, [K['y']]),
        ('contract: no, the manager is in debt', 'offer', {'funds': DEBT}, [K['n'], K['x']]),
        ('contract: F5, then no', 'offer', {}, [205, K['n'], 1]),
        ('contract: F5, then print', 'offer', {}, [205, K['y'], 1]),
        ('no contract: a letter', 'offer, free', {}, [K['n']]),
        ('no contract: the other page, Return', 'offer, free', {}, [13, 2]),
        ('no contract: in debt, no', 'offer, free', {'funds': DEBT}, [K['n']]),
        ('no contract: F5, then no', 'offer, free', {}, [205, K['n']]),
    ],
    'youth': [
        ('agreed at the offer shown', 'youth', {}, [2, K['x']]),
        ('under the demand', 'youth', {}, [9, 2, K['x'], 1]),
        ('the arrows and the ends', 'youth', {}, [5, 5, 6, 8, 7, 9, 6, 5, 10, 5, 6, 11, 12, K['x'], 1]),
        ('the other page', 'youth', {}, [13, 13, 1]),
        ('F5, then no', 'youth', {}, [205, K['n'], 1]),
    ],
    'season': [
        ('keep him: the question, the other page, another key, Esc', 'keep', {}, [13, K['x'], 1]),
        ('keep him: no', 'keep', {}, [K['n']]),
        ('keep him: yes, to the contract dialog', 'keep', {}, [K['y']]),
        ('keep him: F5, then no', 'keep', {}, [205, K['n'], 1]),
        ('retiring next season: a key', 'retiring', {}, [K['x']]),
        ('retiring next season: the other page, a key', 'retiring', {}, [13, 2]),
        ('retired: a key', 'retired', {}, [K['x']]),
        ('retired: the other page, a key', 'retired', {}, [13, 1]),
    ],
    'debt': [
        ('the notice: keys it ignores, Esc', 'debt', {}, [K['x'], 2, K[' '], 13, K['y'], 1]),
        ('the notice: F5, then no, Esc', 'debt', {}, [205, K['n'], 1]),
    ],
}
# what a box of another finding is known by: the contract dialog (F624) is not recorded again
CONTRACT_DIALOG = 0x14A0
MARKS = ((CONTRACT_DIALOG, 'contract'), (0x30BE, 'signed'), (0x2FA4, 'youth'), (0x211A, 'keep'), (0x4872, 'retiring'), (0x2098, 'retired'),
         (0x2E6A, 'debt'), (0x2060, 'offer, free'), (0x2828, 'offer'))
MESSAGES = (('print out', 'print?'), ('overrules', 'overrules'), ('Not enough', 'not enough'))


def row25(shot):
    row = shot['last_row'] if 'last_row' in shot else shot['screen'][24 * 160:25 * 160:2]
    return row.decode('cp437')


def phases(shots):
    """What each capture shows: the message on row 25, else the last box whose stored screen was decoded."""
    seen, out = set(), []
    for shot in shots:
        seen.update(shot['loaded'])
        message = [name for text, name in MESSAGES if text in row25(shot)]
        out.append(message[0] if message else next(name for at, name in MARKS if at in seen))
    return out


def observe(box, result):
    """(reads, outcome, keys taken) of a run, as `model.run` states them."""
    shots = result['shots']
    reads = [(p, s['cursor']['page'], s['cursor'].get('code', 0)) for p, s in zip(phases(shots), shots)]
    player = 8 * STATES.PID
    outcome = None
    if result['returned']:
        regions = result['regions']
        squad = regions['clubs'][62 * (STATES.HUMAN - 1) + 0x32]
        mark = regions['p15'][15 * STATES.PID + 0x0D]
        if BOXES[box] == 'offer':
            outcome = 'sold' if regions['p8'][player] == STATES.BUYER else 'kept'
        elif box == 'youth':
            outcome = 'signed' if result['al'] == 1 else 'refused'
        elif box == 'keep':
            outcome = 'released' if squad == 0 else 'kept'
        elif box == 'retired':                  # the record is zeroed; the club's count is left (F171 item 6)
            row = regions['p8'][player:player + 8]
            outcome = 'closed' if row == bytes(8) and squad == 1 else 'not retired'
        elif box == 'retiring':
            row = regions['p8'][player:player + 8]
            outcome = 'closed' if row != bytes(8) and squad == 1 else 'out of the squad'
        else:
            outcome = 'closed' if mark == 2 else 'not marked'
    elif reads[-1][0] == 'contract':
        outcome = 'contract'
    return reads, outcome, result['used']


def machine(box, world, keys):
    """What the machine code does with `keys`."""
    return observe(box, run(box, {**WORLDS[box], **world}, keys))


def cases_of():
    """(box, world's changes, keys): every key code at every box and at every message a key opens, and random sequences."""
    out = []
    for box in BOXES:
        debts = ({}, {'funds': DEBT}) if BOXES[box] == 'offer' else ({},)
        for world in debts:
            out += [(box, world, [k]) for k in range(256)]
    for box, world, before in (('offer', {}, [205]), ('offer, free', {}, [205]), ('youth', {}, [205]), ('keep', {}, [205]), ('retiring', {}, [205]),
                               ('debt', {}, [205]), ('offer', {'funds': DEBT}, [K['n']]), ('youth', {}, [9, 2]), ('youth', {}, [2]), ('youth', {}, [10])):
        out += [(box, world, before + [k] + [1]) for k in range(256)]
    out += [('youth', {}, [end, k]) for end in (9, 10) for k in (5, 6, 7, 8)]          # the two ends of the code's circle
    out += [('keep', {}, [13, k, 1]) for k in (ord('x'), 2, 13)]                        # the other page, then a key
    shot = run('youth', WORLDS['youth'], [])['shots'][0]['cursor']                       # the offer at, above and below the demand
    for to in (shot['demand'] - 1, shot['demand'], shot['demand'] + 1):
        key = 6 if to < shot['code'] else 5
        out.append(('youth', {}, [key] * abs(to - shot['code']) + [2, ord('x')]))
    rng = random.Random(653)
    keys = [1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 205, ord('y'), ord('Y'), ord('n'), ord('N'), ord('x'), 0]
    for box in BOXES:
        out += [(box, {}, [205, 205, k, k2, 1]) for k in (ord('y'), ord('n'), ord('x'), 205, 1) for k2 in (ord('Y'), ord('N'), ord('z'), 205, 1)]
        for _ in range(150):
            world = {'funds': DEBT} if BOXES[box] == 'offer' and rng.random() < .5 else {}
            out.append((box, world, [rng.choice(keys) for _ in range(rng.randrange(1, 9))]))
    return out


def comparison_problems(model=MODEL, cases=None):
    """Where the model and the machine code differ (the first five)."""
    out = []
    start = {}
    for box, world, keys in cases if cases is not None else cases_of():
        debt = world.get('funds') == DEBT or box == 'debt'
        if box not in start:
            shot = run(box, WORLDS[box], [])['shots'][0]
            start[box] = (shot['cursor'].get('code', 0), shot['cursor'].get('demand', 0))
        reads, outcome, used = machine(box, world, keys)
        code, demand = start[box]
        said, ends, _, nested = model.run(box, keys, page=1, debt=debt, code=code, demand=demand)
        if ends == 'contract':                  # the dialog takes the keys that are left: compare as far as it opens
            reads, outcome = reads[:len(said)], 'contract' if reads[len(said) - 1:][:1] and reads[len(said) - 1][0] == 'contract' else outcome
        if nested:                              # one saved line for row 25: the question's text stays on it (not followed here)
            reads = [('?',) + r[1:] for r in reads]
            said = [('?',) + r[1:] for r in said]
        if reads != said or outcome != ends or (ends not in (None, 'contract') and used != len(said)):
            out.append(f'{box} {world} {keys}: the code {reads} {outcome} ({used} keys), the model {said} {ends}')
            if len(out) == 5:
                break
    return out


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def draw(record, names=None, patches=()):
    """The record of one box's states: one entry for each key read. `patches` changes code or data bytes after loading."""
    out, used = [], set()
    for name, box, changes, keys in NAMED[record]:
        if names and name not in names:
            continue
        world = {**WORLDS[box], **changes}
        result = run(box, world, keys, tracking=True, patches=patches)
        shots = result['shots']
        for at, (shot, phase) in enumerate(zip(shots, phases(shots))):
            entry = {'name': name, 'capture': at, 'inputs': {'box': box, 'world': world, 'keys_before': list(keys[:at])}, 'phase': phase,
                     'cursor_before': shot['cursor'], 'key': shot['key']}
            if at + 1 == len(shots):
                entry['ends'] = {'returned': result['returned'], 'outcome': observe(box, result)[1], 'al': result['al'] if result['returned'] else None,
                                 'club': result['regions']['p8'][8 * STATES.PID], 'code': result['regions']['p15'][15 * STATES.PID + 9],
                                 'mark': result['regions']['p15'][15 * STATES.PID + 0x0D],
                                 'squad': result['regions']['clubs'][62 * (STATES.HUMAN - 1) + 0x32], 'printed': result['printed']}
            if phase == 'contract':                 # F624's screen: named, not recorded again
                entry['recorded_in'] = 'F624'
            else:
                entry.update(ORACLE.split(shot['screen'], shot['origin']))
                used.update(entry['screens'].values())
            out.append(entry)
    return {'task': 'T653', 'edition': '96', 'box': record, 'stored_screens': [stored_screen(at) for at in sorted(used)], 'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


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


def altered_stored_screens(record):
    """Patches that change every character byte of the record's stored screens (to another printable character)."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for screen in record['stored_screens']:
        for at in ORACLE.walk_block(ds, screen['ds'])[1]:
            patches.append((ORACLE.DS_SEG * 16 + at, bytes([0x7E if ds[at] != 0x7E else 0x7D])))
    return patches


def leaks(name):
    """The recorded cells that change when the stored screens' characters are changed: they came from a stored screen
    after all. None is allowed (rule 14)."""
    record = latest(name)
    fresh = json.loads(json.dumps(draw(name, patches=altered_stored_screens(record))))
    after = {(s['name'], s['capture']): {(c[0], c[1]): c[2] for c in s.get('cells', [])} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['capture'])
        for row, column, code, _ in state.get('cells', []):
            if code is not None and after.get(key, {}).get((row, column)) != code:
                out.append((key, row, column))
    return out


def records_problems():
    return [f'{name}: {x}' for name in NAMED for x in differences(latest(name), json.loads(json.dumps(draw(name))))]


def leak_problems():
    return [f'{name}: a stored screen\'s cell is written out: {x}' for name in NAMED for x in leaks(name)[:5]]


PARTS = {'records': records_problems, 'leak': leak_problems, 'model': comparison_problems}


def check():
    """The parts side by side, one process each; a part passes only if it exits 0 and printed its own done line."""
    jobs = {name: subprocess.Popen([sys.executable, '-B', str(HERE / 'check.py'), '--part', name], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True) for name in PARTS}
    failed = False
    for name, job in jobs.items():
        out = job.communicate()[0]
        print(out, end='')
        failed |= job.returncode != 0 or f'T653 part {name}: done, ok' not in out.splitlines()
    print('T653 check:', 'FAILED' if failed else 'ok')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--part', choices=sorted(PARTS))
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        for name in NAMED:
            path = HERE / f'{name}-r{args.record:04d}.json'
            with open(path, 'x') as out:
                out.write(text(draw(name)))
        return 0
    if args.part:
        found = PARTS[args.part]()
        for line in found:
            print(line)
        print(f'T653 part {args.part}: done, {"FAILED" if found else "ok"}')
        return 1 if found else 0
    return check()


if __name__ == '__main__':
    raise SystemExit(main())
