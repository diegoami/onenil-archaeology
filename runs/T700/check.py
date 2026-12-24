#!/usr/bin/env python3
"""T700: the two places where onenil's runs contradicted a screen finding, drawn and tried again, on T687's and T681's machines and worlds.

    python3 runs/T700/check.py --check         the keys tried and the attendances drawn again, against the records
    python3 runs/T700/check.py --record N      write keys-r000N.json and attendance-r000N.json (append-only)

Each helper checker is executed in a module of this checker's own (`tests/conftest.py`, T559, would share one), so the states added here are not theirs."""
import argparse
import importlib.util
import json
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE.parent
sys.dont_write_bytecode = True


def _private(name, path):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(path.read_text(), str(path), 'exec'), module.__dict__)
    return module


STAFF = _private('t700_t687_check', RUNS / 'T687/check.py')
LISTS = _private('t700_t681_check', RUNS / 'T681/check.py')

# T687's places: name -> (screen, the state whose world it is, the keys before)
_CONFIG = STAFF.STATES.SCREENS['configuration'][3]
for row in (1, 3, 6):
    _CONFIG[f'T700 row {row}'] = ({'cursor': row}, [STAFF.STATES.ESC])
S = STAFF.STATES
PLACES = {
    'configuration, the first row': ('configuration', 'T700 row 1', []),
    'configuration, the third row': ('configuration', 'T700 row 3', []),
    'configuration, the last row (Continue)': ('configuration', 'T700 row 6', []),
    'staff, the first row': ('staff', 'opened', []),
    'staff, the sixth row': ('staff', 'opened', [S.DOWN] * 5),
    'staff, the last of the list': ('staff', 'opened', [S.END]),
    'other teams, the third division, the third row': ('other-teams', 'the job offered, no', [S.RIGHT, S.RIGHT, S.DOWN, S.DOWN]),
}
STAFF.KEYED.update(PLACES)

# T681's fixture list: two attendance records for one week, the longer number in the first or in the second
ORDERS = {'longer first': ((1, 3, 3, 118532), (2, 3, 3, 961)), 'shorter first': ((1, 3, 3, 961), (2, 3, 3, 118532))}
_FIXTURES = LISTS.STATES.SCREENS['fixtures'][3]
for name, gates in ORDERS.items():
    _FIXTURES[f'T700 {name}'] = ({**LISTS.STATES.SEASON, 'gates': gates}, [LISTS.STATES.ESC])


def keys_record():
    return {'task': 'T700', 'places': {name: {'screen': s, 'state': t, 'keys_before': k} for name, (s, t, k) in PLACES.items()},
            'screens': {name: STAFF.outcomes(name) for name in PLACES}}


def attendance_record():
    record = LISTS.draw('fixtures', [f'T700 {name}' for name in ORDERS])
    record['task'] = 'T700'
    return record


def latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


def attendance_text(record, name):
    """What stands left of column 31 on the row of week 3 (screen row 6): the tick column aside, the attendance's digits."""
    state = next(s for s in record['states'] if s['name'] == f'T700 {name}')
    cells = {col: code for row, col, code, _ in state['cells'] if row == 6 and 22 <= col <= 30}
    return ''.join(chr(cells[c]) if cells.get(c) else ' ' for c in range(22, 31)).strip()


def key_problems():
    record = latest('keys')['screens']
    return [f'keys, {n}: not the record\'s' for n in PLACES if STAFF.outcomes(n) != record[n]]


def attendance_problems():
    return [f'attendance: {x}' for x in LISTS.FORM.differences(latest('attendance'), attendance_record())[:10]]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        for stem, make in (('keys', lambda: json.dumps(keys_record(), separators=(',', ':')) + '\n'), ('attendance', lambda: LISTS.FORM.text(attendance_record()))):
            path = HERE / f'{stem}-r{args.record:04d}.json'
            if not path.exists():
                body = make()
                with open(path, 'x') as out:
                    out.write(body)
        return 0
    found = key_problems() + attendance_problems()
    for line in found[:30]:
        print(line)
    print('T700 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
