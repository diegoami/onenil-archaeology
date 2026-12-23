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


def draw(screen, states=None, patches=()):
    """The record of one screen: every state's captures, each grid stored once. `patches` changes code or data bytes
    ((linear address, bytes)) after loading, for the tests."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    routine, words, table = STATES.SCREENS[screen]
    rows, row_index, screens, index, out = [], {}, [], {}, {}
    for name in states or table:
        world, keys = table[name]
        ds, regions = STATES.world(ORACLE, **world)
        result = m.run(routine, words, ds, regions, keys, patches=patches, near=routine in STATES.NEAR)
        shots = []
        for shot in result['shots']:
            grid = ORACLE.grid(shot['screen'])
            numbers = []
            for row in zip(grid['text'], grid['colours']):
                key = json.dumps(row, ensure_ascii=False)
                if key not in row_index:
                    row_index[key] = len(rows)
                    rows.append(list(row))
                numbers.append(row_index[key])
            key = tuple(numbers)
            if key not in index:
                index[key] = len(screens)
                screens.append(numbers)
            shots.append([shot['key'], shot['caller'], index[key]])
        out[name] = {'world': world, 'keys': list(keys), 'returned': result['returned'],
                     'al': result['al'] if result['returned'] else None, 'shots': shots}
    return {'schema': 't629-screens/1', 'screen': screen, 'routine': routine, 'states': out, 'screens': screens, 'rows': rows}


def grid_of(record, number):
    """One capture's screen: 25 texts and 25 lists of colour runs."""
    rows = [record['rows'][n] for n in record['screens'][number]]
    return {'text': [r[0] for r in rows], 'colours': [r[1] for r in rows]}


def latest(screen):
    return json.loads(sorted(HERE.glob(f'{screen}-r*.json'))[-1].read_text())


def differences(record, fresh):
    """What in `record` the fresh drawing does not give: state names and the first grid line that differs."""
    out = []
    for name in sorted(set(record['states']) | set(fresh['states'])):
        a, b = record['states'].get(name), fresh['states'].get(name)
        if a is None or b is None:
            out.append(f'{name}: only on one side')
            continue
        for field in ('world', 'keys', 'returned', 'al'):
            if a[field] != b[field]:
                out.append(f'{name}: {field} differs')
        if [s[:2] for s in a['shots']] != [s[:2] for s in b['shots']]:
            out.append(f'{name}: the keys taken differ')
            continue
        for at, (x, y) in enumerate(zip(a['shots'], b['shots'])):
            one, two = grid_of(record, x[2]), grid_of(fresh, y[2])
            if one != two:
                rows = [r + 1 for r in range(25) if one['text'][r] != two['text'][r] or one['colours'][r] != two['colours'][r]]
                out.append(f'{name}: capture {at}: rows {rows} differ')
                break
    return out


def problems():
    out = []
    for screen in STATES.SCREENS:
        out += [f'{screen}: {x}' for x in differences(latest(screen), json.loads(json.dumps(draw(screen))))]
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
                    json.dump(draw(screen), out, ensure_ascii=False, separators=(',', ':'))
                    out.write('\n')
        return 0
    found = problems()
    for line in found:
        print(line)
    print('T629 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
