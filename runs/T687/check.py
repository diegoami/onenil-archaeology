#!/usr/bin/env python3
"""T687 (F682): make the staff browser, the other teams' browser with the job application, and Game configuration again from the listings and compare them with the
records, with T649's record and leak functions (`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T687/check.py --check         every key code, every record drawn again, no stored screen's cell written out
    python3 runs/T687/check.py --record N      write <screen>-r000N.json and keys-r000N.json (append-only)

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


ORACLE, STATES = _load('t687_oracle', HERE / 'oracle.py'), _load('t687_states', HERE / 'states.py')


def _private(name, path):
    """The helper executed in a module of this checker's own. `tests/conftest.py` (T559) hands every checker that loads another checker one shared module object, and
    this one sets `ORACLE`, `STATES`, `HERE` and `_MACHINE` on it: in one pytest process the last task imported would win."""
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(path.read_text(), str(path), 'exec'), module.__dict__)
    return module


FORM = _private('t687_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []
CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's
# where every key code is tried: name -> (screen, state whose world it is, the keys before)
KEYED = {
    'staff': ('staff', 'opened', []),
    'staff, the hire question': ('staff', 'opened', [STATES.DOWN] * 5 + [STATES.RETURN]),
    'staff, the sack question': ('staff', 'opened', [STATES.DOWN, STATES.RETURN]),
    'staff, a refusal': ('staff', 'opened', [STATES.RETURN]),
    'other teams': ('other-teams', 'the job offered, no', [STATES.DOWN] * 4),
    'other teams, the job question': ('other-teams', 'the job offered, no', [STATES.DOWN] * 4 + [STATES.RETURN]),
    'configuration': ('configuration', 'each row ticked and cleared', []),
}


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T687'
    return record


_KEYS = []


def _keys():
    if not _KEYS:
        _KEYS.append(ORACLE.KeyMachine())
    return _KEYS[0]


def outcomes(name):
    """The key codes grouped by what each does at this place: `ends` leaves the routine; the codes of one group give the same next grid, `same` the group that leaves the
    grid as it was."""
    screen, state, before = KEYED[name]
    routine, words, near, table = STATES.SCREENS[screen]
    machine = _keys()
    ds, regions = STATES.world(ORACLE, **table[state][0])
    ends, groups = [], {}
    for code in CODES:
        result = machine.run(routine, words, ds, regions, before + [code] + [STATES.ESC] * 3, near=near)
        shots = result['shots']
        if result['returned'] and len(shots) == len(before) + 1:
            ends.append(code)
            continue
        then, now = (hashlib.sha256(s['screen']).hexdigest() for s in shots[len(before):len(before) + 2])
        groups.setdefault('same' if then == now else now, []).append(code)
    out = {'ends': ends, 'same': groups.pop('same', [])}
    out['changes'] = sorted(groups.values())
    return out


def keys_record():
    return {'task': 'T687', 'places': {name: {'screen': s, 'state': t, 'keys_before': k} for name, (s, t, k) in KEYED.items()},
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
    print('T687 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
