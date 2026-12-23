#!/usr/bin/env python3
"""T650 (F645): make the season-end screens again from the listings and compare them with the records, and compare the
model of the keys with the machine code.

    python3 runs/T650/check.py --check           everything
    python3 runs/T650/check.py --record N [SCREEN ...]   write <screen>-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original."""
import argparse
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't650_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
_MACHINE = []


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def run(m, screen, state, patches=()):
    routine, words, near, table = STATES.SCREENS[screen]
    args, keys = table[state]
    ds, regions = STATES.world(ORACLE, **args)
    return m.run(routine, words, ds, regions, list(keys), patches=patches, near=near)


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def draw(screen, states=None, patches=()):
    """The record of one screen: one entry for each key read and one for the screen as the routine leaves it."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    routine, _, _, table = STATES.SCREENS[screen]
    out, used = [], set()
    for name in states or table:
        args, keys = table[name]
        result = run(m, screen, name, patches)
        shots = [(s['screen'], s['origin'], s['key']) for s in result['shots']]
        if result['returned']:
            shots.append((*result['after'], None))
        for at, (cells, origin, key) in enumerate(shots):
            entry = {'name': name, 'capture': at, 'keys_before': keys[:at], 'key': key}
            if at == 0 and args:
                entry['inputs'] = args
            if at + 1 == len(shots):
                entry['ends'] = {'returned': result['returned'], 'al': result['al'], 'keys_left': len(m.keys),
                                 'viewer_called_with': [list(c) for c in m.opened]}
            entry.update(ORACLE.split(cells, origin))
            used.update(entry['screens'].values())
            out.append(entry)
    return {'task': 'T650', 'edition': '96', 'screen': screen, 'routine': routine,
            'stored_screens': [stored_screen(at) for at in sorted(used)], 'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest(screen):
    return json.loads(sorted(HERE.glob(f'{screen}-r*.json'))[-1].read_text())


def printed_lines(capture):
    """The printed characters of a capture, row by row, a blank where nothing was printed."""
    lines = [[' '] * 80 for _ in range(25)]
    for row, column, code, _ in capture['cells']:
        if code is not None:
            lines[row - 1][column - 1] = bytes([code or 32]).decode('cp437')
    return [''.join(line).rstrip() for line in lines]


def altered_stored_screens(blocks):
    """Patches that change every character byte of these stored screens (to another printable character)."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for block in sorted(blocks):
        for at in ORACLE.walk_block(ds, block)[1]:
            patches.append((ORACLE.DS_SEG * 16 + at, bytes([0x7E if ds[at] != 0x7E else 0x7D])))
    return patches


def differences(record, fresh):
    """What in `record` the fresh drawing does not give."""
    fresh = json.loads(json.dumps(fresh))
    out = []
    if record['stored_screens'] != fresh['stored_screens']:
        out.append('the stored screens differ')
    a = {(s['name'], s['capture']): s for s in record['states']}
    b = {(s['name'], s['capture']): s for s in fresh['states']}
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            out.append(f'{key}: only on one side')
            continue
        out += [f'{key}: {field} differs' for field in sorted(set(a[key]) | set(b[key]))
                if a[key].get(field) != b[key].get(field)]
    return out


def leaks(screen):
    """The recorded cells that change when the stored screens' characters are changed: they came from a stored screen
    after all. None is allowed (rule 14)."""
    record = latest(screen)
    m = machine()
    m.decoded = set()
    draw(screen)
    blocks = m.decoded | {s['ds'] for s in record['stored_screens']}
    if not blocks:
        return []
    fresh = draw(screen, patches=altered_stored_screens(blocks))
    after = {(s['name'], s['capture']): {(c[0], c[1]): c[2] for c in s['cells']} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['capture'])
        out += [(key, row, column) for row, column, code, _ in state['cells']
                if code is not None and after.get(key, {}).get((row, column), code) != code]
    return out


def record_problems(screens=None):
    return [f'{screen}: {x}' for screen in screens or STATES.SCREENS
            for x in differences(latest(screen), draw(screen))[:10]]


def leak_problems(screens=None):
    return [f"{screen}: a stored screen's cell is written out: {x}" for screen in screens or STATES.SCREENS
            for x in leaks(screen)[:5]]


# ---------------------------------------------------------------- the model of the keys against the machine code

CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's
COUNTS = (0, 1, 2, 3, 30)


def walk_cases():
    """On each number of records: every code but Escape, then runs of the cursor's keys and Return; Escape last."""
    rng = random.Random(650)
    pool = [2, 5, 6, 7, 8] * 3 + [9, 10, 11, 12, 13, 32, ord('Y'), 0]
    out = []
    for count in COUNTS:
        codes = [c for c in CODES if c != 1]
        rng.shuffle(codes)
        out.append((count, tuple(codes) + (1,)))
        out.append((count, tuple(rng.choice(pool) for _ in range(80)) + (1,)))
    return out


def answer_cases():
    return list(CODES)


_KEYS = []


def key_machine():
    if not _KEYS:
        _KEYS.append(ORACLE.KeyMachine())
    return _KEYS[0]


def observe_walk(count, keys):
    m = key_machine()
    ds, regions = STATES.world(ORACLE, seasons=count)
    result = m.run('0006:1A67', [], ds, regions, list(keys), near=True, max_steps=2_000_000_000)
    labels = []
    for shot in result['shots']:
        row = shot['screen'][0:160:2]
        labels.append(row[73:80].decode('cp437'))
    if count == 0:                               # the notice, not a page
        labels = []
    return result['returned'], len(m.keys), labels, [name for _, name in m.opened]


def observe_answer(code):
    m = key_machine()
    ds, regions = STATES.world(ORACLE)
    routine, words, near, _ = STATES.QUESTION
    result = m.run(routine, words, ds, regions, [code], near=near)
    return bool(result['al']) if result['returned'] else None


def expected_walk(model, count, keys):
    pages, opened = model.walk(count, keys)
    used = 1 if count == 0 else keys.index(1) + 1
    return True, len(keys) - used, [model.label(model.year_of(count, c)) for c in pages], opened


def comparison_problems(model=None, walks=None, answers=None):
    model = model or MODEL
    out = []
    for count, keys in walk_cases() if walks is None else walks:
        got, want = observe_walk(count, keys), expected_walk(model, count, keys)
        for what, a, b in zip(('returned', 'keys left', 'pages', 'files'), got, want):
            if a != b:
                out.append(f'{count} seasons: {what}: the machine code {str(a)[:80]}, the model {str(b)[:80]}')
        if len(out) >= 5:
            return out
    for code in answer_cases() if answers is None else answers:
        got, want = observe_answer(code), model.answer(code)
        if got != want:
            out.append(f'the question, key {code}: {got}, the model {want}')
        if len(out) >= 5:
            break
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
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
    found = comparison_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T650 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
