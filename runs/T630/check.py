#!/usr/bin/env python3
"""T630 (F625): the manager's leaving screen (`01EF:291E`, `28E1`), the job offer (`01EF:3A66`, `3A21`, `39F7`, `3930`) and the screens of loading, saving and naming a game (`1B55:0CF2`, `0C3A`,
`0DE2`, `232A:1194`, `24BC:10A4`), run as machine code from the committed listings and compared with `model.py`; and the grid records made again.

    python3 runs/T630/check.py --check       the listing (digests of the routines), the model against the machine code, the grid records made again, and the record
    python3 runs/T630/check.py --record      write keys-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = ROOT / 'static/1-0-exe/code'
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't630_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


GRIDS = _load('grids')
STATES = GRIDS.STATES
ORACLE = STATES.ORACLE
MODEL = _load('model')
RECORD = HERE / 'keys-r0001.json'
COUNTS = {'leaving': 80, 'announce': 100, 'ask': 120, 'pending': 100, 'flow': 500}

# the routines the finding reads; their lines' count and digest are in keys-r0001.json


def routine_lines(seg, address, read=None):
    for path in sorted(CODE.glob(f'seg_{seg}_*.asm')):
        body, on = [], False
        for line in (read or Path.read_text)(path).splitlines():
            if line.startswith('; ---- routine '):
                on = line.startswith(f'; ---- routine {seg}:{address} ')
                continue
            if line.startswith(';') and on and not line.startswith('; data'):
                break                                   # the next part's header
            if on and line.strip():
                body.append(line)
        if body:
            return body
    return None


ROUTINES = ('01EF:28E1 01EF:291E 01EF:3930 01EF:39F7 01EF:3A21 01EF:3A66 1B55:03A5 1B55:08D9 1B55:091D 1B55:0AE5 1B55:0C3A 1B55:0CF2 1B55:0DE2 1B55:0EA2 1B55:0EE3 1B55:1EF4 '
            '232A:0555 232A:06E5 232A:099B 232A:1194 232A:121C 232A:1250 24BC:00E4 24BC:02B2 24BC:05C8 24BC:0637 24BC:066F 24BC:0702 24BC:0784 24BC:0E82 24BC:10A4 24BC:12CD 24BC:1341').split()


def digest(body):
    return [len(body), hashlib.sha256('\n'.join(body).encode()).hexdigest()]


def current_pins(read=None):
    out = {}
    for name in ROUTINES:
        body = routine_lines(*name.split(':'), read=read)
        out[name] = digest(body) if body else None
    return out


def listing_problems(record, read=None):
    want, got = record['routines'], current_pins(read)
    return [f'{name}: the listing changed' for name in sorted(set(want) | set(got)) if want.get(name) != got.get(name)]


# ---------------------------------------------------------------- the cases

def word_of(rng, alphabet, low, high):
    return ''.join(rng.choice(alphabet) for _ in range(rng.randint(low, high)))


def people(rng, spec_ids):
    """made-up initials and surnames of one case"""
    return {p: (rng.choice('ABCDEFGH'), word_of(rng, 'abcdefgh', 1, 10).capitalize()) for p in spec_ids}


def screen_case(rng, kind):
    levels = {c: rng.randrange(7) for c in STATES.CLUBS}
    names = {c: word_of(rng, 'ABCDEFGH', 1, 15) for c in STATES.CLUBS}
    clubs = sorted(STATES.CLUBS)
    m = rng.randint(1, 2)
    humans = {k: rng.choice(clubs) for k in (1, 2) if rng.random() < 0.6}
    managers = {m: 7}
    spec = {'kind': kind, 'manager': m, 'levels': levels, 'clubs': names, 'people': people(rng, (7, 30, 31)), 'managers': managers, 'humans': humans}
    if kind == 'leaving':
        spec['humans'].setdefault(m, rng.choice(clubs))
        spec['record_club'] = rng.choice(clubs + [0])
        spec['key'] = rng.choice([k for k in range(1, 256) if k != 0xCD])          # 0xCD prints the screen (F542)
    else:
        spec['offered'] = rng.choice(clubs)
        spec['person'] = rng.choice((30, 31))
        pool = [1, 2, 13, 32, ord('Y'), ord('y'), ord('N'), ord('n'), ord('A'), ord('Z'), ord('z'), 0]
        spec['keys'] = [rng.choice(pool) for _ in range(rng.randint(0, 6))]
    return spec


def pending_case(rng):
    n = rng.randint(1, 2)
    offers = [(k, rng.choice(sorted(STATES.CLUBS))) for k in range(1, n + 1)]
    pool = [1, 2, 32, ord('Y'), ord('y'), ord('N'), ord('n'), ord('A')]
    return {'kind': 'pending', 'offers': offers, 'keys': [rng.choice(pool) for _ in range(rng.randint(0, 8))]}


def flow_case(rng):
    entry = rng.choice(('opening', 'opening', 'save'))
    stems = [word_of(rng, 'ABCDEFGH', 1, 8) for _ in range(rng.choice((0, 1, 2, 3, 3)))]
    files = [s + '.1-0' for s in dict.fromkeys(stems)]
    game = word_of(rng, 'ABCDEFGH', 1, 8) + '.1-0'
    if rng.random() < 0.3:              # the game's name is already a file's
        files = list(dict.fromkeys(files[:2] + [game]))
    codes = [0, 0, 2, 3, 4, 5, 6, 8, 9, 37, 38, 152, 152]
    spec = {'kind': 'flow', 'entry': entry, 'game': game, 'files': files,
            'missing': [f for f in files if rng.random() < 0.15],
            'open_errors': [rng.choice(codes) for _ in range(rng.choice((0, 0, 1, 2, 3)))],
            'create_errors': [rng.choice(codes) for _ in range(rng.choice((0, 0, 1, 2, 3)))],
            'room': rng.choice((None, None, 0, 1000, 194425, 194426, 194427))}
    pool = [1, 2, 2, 5, 6, 6, 32, 65, ord('Y'), ord('Y'), ord('y'), ord('N'), ord('n')]
    if entry == 'opening':
        junk = [rng.choice((2, 32, 65)) for _ in range(rng.choice((0, 0, 1)))]
        first = rng.choice((ord('Y'), ord('y'), ord('Y'), ord('N'), ord('n'), 1))
        rest = [rng.choice(pool) for _ in range(rng.randint(0, 14))] if first in (ord('Y'), ord('y')) else [rng.choice((1, 2)) for _ in range(rng.randint(0, 2))]
        spec['keys'] = junk + [first] + rest
    else:
        spec['keys'] = [rng.choice(pool) for _ in range(rng.randint(0, 6))]
    return spec


def cases():
    rng = random.Random(630)
    out = []
    for kind, count in COUNTS.items():
        for _ in range(count):
            out.append(flow_case(rng) if kind == 'flow' else pending_case(rng) if kind == 'pending' else screen_case(rng, kind))
    return out


# ---------------------------------------------------------------- the machine

def cells(screen):
    return {(r, c): (code, attr) for r, c, code, attr in GRIDS.grid(screen)['cells']}


def screen_data(spec):
    offer = {spec['manager']: spec['offered']} if 'offered' in spec else None
    colour = {7: spec['record_club']} if 'record_club' in spec else None
    ds, r = STATES.records(spec['humans'], spec['managers'], colour, offer)
    for club, level in spec['levels'].items():
        r['clubs'][62 * (club - 1) + 0x37] = level
        STATES.pstr(r['teams'], 16 * (club - 1), spec['clubs'][club].encode())
        if 'person' in spec:
            STATES.put(r['clubs'], 62 * (club - 1) + 0x30, spec['person'], 2)
    for p, (initial, surname) in spec['people'].items():
        STATES.put(r['initials'], p, ord(initial))
        STATES.pstr(r['names'], 11 * p, surname.encode())
    return ds, r


_SEEN = {}


def machine(spec):
    """what the machine code does in one case (kept: the record asks for every case again)"""
    key = repr(spec)
    if key not in _SEEN:
        _SEEN[key] = run_case(spec)
    return _SEEN[key]


def run_case(spec):
    kind = spec['kind']
    if kind == 'leaving':
        ds, r = screen_data(spec)
        got = GRIDS.run(STATES.LEAVING(spec['manager']), ds, r, keys=[spec['key']], skip=STATES.LEAVING_SKIP)
        return {'waits': [cells((w['video'], w['tags'])) for w in got['waits']], 'buffer': cells(got['buffer']), 'end': got['end'],
                'calls': [c[0] if c[0] != '052F' else c[1] for c in got['calls'] if c[0] != 'key']}
    if kind in ('announce', 'ask'):
        ds, r = screen_data(spec)
        got = GRIDS.run((STATES.ASK if kind == 'ask' else STATES.ANNOUNCE)(spec['manager']), ds, r, keys=spec['keys'])
        return {'waits': [cells((w['video'], w['tags'])) for w in got['waits']], 'end': got['end'], 'read': sum(c[0] == 'key' for c in got['calls']),
                'answer': got['ax'] & 0xFF if kind == 'ask' and got['end'] == 'returned' else None}
    if kind == 'pending':
        ds, r = STATES.records({}, {k: 7 for k, _ in spec['offers']}, offer=dict(spec['offers']))
        r['game'][0], r['game'][3] = 0x37, len(spec['offers'])
        got = GRIDS.run(STATES.WEEKLY, ds, r, keys=spec['keys'], skip=STATES.WEEKLY_SKIP)
        return {'moves': [(c[1], c[2]) for c in got['calls'] if c[0] == '38C0'], 'cleared': [k for k, _ in spec['offers'] if not got['regions']['game'][0x18 + k]],
                'read': sum(c[0] == 'key' for c in got['calls'])}
    ds = STATES.base_data()
    for at in (0xD731, 0xD73E):
        STATES.pstr(ds, at, spec['game'].encode())
    disk = ORACLE.Disk(**{k: spec[k] for k in ('files', 'missing', 'open_errors', 'create_errors', 'room')})
    got = GRIDS.run(STATES.OPENING if spec['entry'] == 'opening' else STATES.SAVE, ds, {}, keys=spec['keys'], disk=disk, skip=STATES.LOAD_SKIP)
    return {'waits': [cells((w['video'], w['tags'])) for w in got['waits']], 'dos': [c[:3] for c in got['calls'] if c[0] in ('find', 'open', 'create')], 'end': got['end'],
            'screen': cells(got['video'])}


def colour_table():
    return list(STATES.base_data()[0xA23C:0xA244])


def expected(model, spec):
    kind, table = spec['kind'], colour_table()
    if kind == 'pending':
        moves, cleared, read = model.pending(spec['offers'], spec['keys'])
        return {'moves': moves, 'cleared': cleared, 'read': read}
    if kind == 'flow':
        waits, dos, end, screen = model.flow(spec['entry'], spec['game'], spec['keys'], **{k: spec[k] for k in ('files', 'missing', 'open_errors', 'create_errors', 'room')})
        return {'waits': waits, 'dos': dos, 'end': end, 'screen': screen}
    humans = set(spec['humans'].values())
    initial, surname = spec['people'][7]
    if kind == 'leaving':
        colour = model.record_colour(spec['record_club'], humans, spec['levels'], table)
        return {'waits': [{}], 'buffer': model.leaving(surname.encode(), colour), 'end': 'returned', 'calls': [0x5212, 0x4EDA, '368A', '23B9']}
    club = spec['offered']
    colour = model.club_colour(club, humans, spec['levels'][club], table)
    sender = spec['people'][spec['person']]
    row = model.offer(kind == 'announce', (ord(initial), surname.encode()), spec['clubs'][club].encode(), colour, (ord(sender[0]), sender[1].encode()))
    read, said = (model.closes if kind == 'announce' else model.answer)(spec['keys'])
    done = bool(said) if kind == 'announce' else said is not None
    return {'waits': [row] * (read + (not done)), 'end': 'returned' if done else 'waiting', 'read': read, 'answer': said if kind == 'ask' and done else None}


def comparison_problems(model=MODEL, cases_=None):
    problems = []
    for k, spec in enumerate(cases() if cases_ is None else cases_):
        got, want = machine(spec), expected(model, spec)
        if got != want:
            wrong = sorted(key for key in want if got.get(key) != want[key])
            problems.append(f'case {k} ({spec["kind"]}): {", ".join(wrong)} differ')
            if len(problems) > 4:
                break
    return problems


# ---------------------------------------------------------------- the grids and the record

def grid_problems(parts=None, read=None):
    """the three grid records, made again, and rule 14: a cell is written out only where the mask says a printer wrote it, a value only for what it wrote"""
    problems = []
    for part in parts or sorted(GRIDS.PARTS):
        stored = (read or Path.read_text)(GRIDS.path(part))
        record = json.loads(stored)
        for state in record['states']:
            written = {(r, c): (code, attr) for r, c, code, attr in state['cells']}
            marked = {(r + 1, c + 1): m for r, line in enumerate(state['mask']) for c, m in enumerate(line) if m in 'PCA'}
            if set(written) != set(marked) or any((m == 'A' and written[at][0] is not None) or (m == 'C' and written[at][1] is not None) for at, m in marked.items()):
                problems.append(f'{part}: {state["name"]} step {state["step"]}: a cell of a stored screen is written out')
        if stored != GRIDS.text(GRIDS.build_record(part)):
            problems.append(f'{part}: the record is not what the machine code draws')
    return problems


def build_record():
    all_cases = cases()
    observed = hashlib.sha256(repr([sorted(machine(s).items()) for s in all_cases]).encode()).hexdigest()
    return {'task': 'T630', 'edition': '96', 'cases': COUNTS, 'machine_sha256': observed, 'routines': current_pins()}


def record_problems(record=None):
    record = record or json.loads(RECORD.read_text())
    return [] if record == build_record() else ['keys-r0001.json: not what the listing and the machine code give']


def check():
    record = json.loads(RECORD.read_text())
    return listing_problems(record) + comparison_problems() + grid_problems() + record_problems(record)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: a record is never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        problems = check()
        print('\n'.join(problems) if problems else f'T630: ok ({sum(COUNTS.values())} cases, {len(ROUTINES)} routines, 3 grid records)')
        sys.exit(bool(problems))


if __name__ == '__main__':
    main()
