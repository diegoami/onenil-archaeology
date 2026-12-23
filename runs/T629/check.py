#!/usr/bin/env python3
"""T629 (F624): make the decision screens' grids again from the listings and compare them with the record.

    python3 runs/T629/check.py --check       draw every state of the newest record of each screen and compare
    python3 runs/T629/check.py --record N    write <screen>-r000N.json for every screen (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't629_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ORACLE, STATES = _load('oracle'), _load('states')
_MACHINE = []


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


def draw(screen, states=None, patches=()):
    """The record of one screen: one entry for each key taken, in T628's form. `patches` changes code or data bytes
    ((linear address, bytes)) after loading, for the tests."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    routine, words, table = STATES.SCREENS[screen]
    out, used = [], set()
    for name in states or table:
        world, keys = table[name]
        ds, regions = STATES.world(ORACLE, **world)
        result = m.run(routine, words, ds, regions, keys, patches=patches, near=routine in STATES.NEAR)
        shots = result['shots']
        for at, shot in enumerate(shots):
            entry = {'name': name, 'capture': at, 'inputs': {'world': world, 'keys_before': list(keys[:at])},
                     'caller': shot['caller'], 'cursor_before': shot['cursor'], 'key': shot['key'],
                     'cursor_after': shots[at + 1]['cursor'] if at + 1 < len(shots) else None}
            if at + 1 == len(shots):
                entry['ends'] = {'returned': result['returned'], 'al': result['al'] if result['returned'] else None}
            entry.update(ORACLE.split(shot['screen'], shot['origin']))
            used.update(entry['screens'].values())
            out.append(entry)
    return {'task': 'T629', 'edition': '96', 'screen': screen, 'routine': routine,
            'stored_screens': [stored_screen(at) for at in sorted(used)], 'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest(screen):
    return json.loads(sorted(HERE.glob(f'{screen}-r*.json'))[-1].read_text())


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


def leaks(screen):
    """The recorded cells that change when the stored screens' characters are changed: they came from a stored screen
    after all. None is allowed (rule 14)."""
    record = latest(screen)
    fresh = json.loads(json.dumps(draw(screen, patches=altered_stored_screens(record))))
    after = {(s['name'], s['capture']): {(c[0], c[1]): c[2] for c in s['cells']} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['capture'])
        for row, column, code, _ in state['cells']:
            if code is not None and after.get(key, {}).get((row, column), code) != code:
                out.append((key, row, column))
    return out


def problems():
    out = []
    for screen in STATES.SCREENS:
        out += [f'{screen}: {x}' for x in differences(latest(screen), json.loads(json.dumps(draw(screen))))]
        out += [f'{screen}: a stored screen\'s cell is written out: {x}' for x in leaks(screen)[:5]]
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        for screen in STATES.SCREENS:
            path = HERE / f'{screen}-r{args.record:04d}.json'
            if not path.exists():
                with open(path, 'x') as out:
                    out.write(text(draw(screen)))
        return 0
    found = problems()
    for line in found:
        print(line)
    print('T629 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
