#!/usr/bin/env python3
"""T688 (F683): make the squad behind Space in the club browser again from the listings and compare it with the records, with T649's record and leak functions
(`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T688/check.py --check         every key code, every record drawn again, no stored screen's cell written out
    python3 runs/T688/check.py --record N      write <screen>-r000N.json and keys-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original."""
import argparse
import hashlib
import importlib.util
import json
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES = _load('t688_oracle', HERE / 'oracle.py'), _load('t688_states', HERE / 'states.py')


def _private(name, path):
    """The helper executed in a module of this checker's own. `tests/conftest.py` (T559) hands every checker that loads another checker one shared module object, and
    this one sets `ORACLE`, `STATES`, `HERE` and `_MACHINE` on it: in one pytest process the last task imported would win."""
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), 'exec'), module.__dict__)
    return module


FORM = _private('t688_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []
CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's
# where every key code is tried in the squad: name -> (screen, state whose world it is, the keys before)
KEYED = {
    'another club\'s squad, second row': ('other-club', 'Return on a player: the bid screen, and back', STATES.TO_OTHER + [STATES.DOWN]),
    'your own club\'s squad, second row': ('own-club', 'opened', STATES.TO_OWN + [STATES.DOWN]),
    'the new game\'s squad, second row': ('new-game', 'opened', STATES.NEW_DOWN + [STATES.DOWN]),
    'an empty row of another club': ('few-players', 'the empty rows, Return on one', STATES.TO_OTHER + [STATES.DOWN]),
}
BROWSERS_HINT = 'SPACEBAR-Squad'


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T688'
    return record


_KEYS = []


def _keys():
    if not _KEYS:
        _KEYS.append(ORACLE.KeyMachine())
    return _KEYS[0]


def outcomes(name):
    """The key codes grouped by what each does in the squad: `browser` goes back to the club browser, `same` leaves the grid as it was, `changes` the codes of each other grid."""
    screen, state, before = KEYED[name]
    routine, words, near, table = STATES.SCREENS[screen]
    machine = _keys()
    ds, regions = STATES.world(ORACLE, **table[state][0])
    back, groups = [], {}
    for code in CODES:
        shots = machine.run(routine, words, ds, regions, before + [code] + [STATES.ESC] * 4, near=near)['shots']
        then, now = shots[len(before)]['screen'], shots[len(before) + 1]['screen']
        if BROWSERS_HINT in bytes(now[24 * 160:25 * 160:2]).decode('cp437'):
            back.append(code)
        else:
            groups.setdefault('same' if then == now else hashlib.sha256(now).hexdigest(), []).append(code)
    same = groups.pop('same', [])
    return {'browser': back, 'same': same, 'changes': sorted(groups.values())}


def keys_record():
    return {'task': 'T688', 'places': {name: {'screen': s, 'state': t, 'keys_before': k} for name, (s, t, k) in KEYED.items()},
            'screens': {name: outcomes(name) for name in KEYED}}


def stored_latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


def key_problems(names=None):
    record = stored_latest('keys')['screens']
    return [f'keys, {n}: the codes do not do what the record says' for n in names or KEYED if outcomes(n) != record[n]]


def record_problems(screens=None):
    return [f'{screen}: {x}' for screen in screens or STATES.SCREENS for x in FORM.differences(FORM.latest(screen), draw(screen))[:10]]


def leak_problems(screens=None):
    return FORM.leak_problems(list(screens or STATES.SCREENS))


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
                    out.write(FORM.text(draw(screen)))
                print(path.name, path.stat().st_size)
        path = HERE / f'keys-r{args.record:04d}.json'
        if not path.exists():
            with open(path, 'x') as out:
                out.write(json.dumps(keys_record(), separators=(',', ':')) + '\n')
        return 0
    found = key_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T688 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
