#!/usr/bin/env python3
"""T681 (F676): make the league results and the fixture list again from the listings and compare them with the records, with T649's record and leak functions
(`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T681/check.py --check         the keys, every record drawn again, no stored screen's cell written out
    python3 runs/T681/check.py --record N      write <screen>-r000N.json and keys-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original."""
import argparse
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


def _private(name, path):
    """A copy of another checker for this one alone: `tests/conftest.py` (T559) hands every checker that loads a checker the same module object, and this one sets the
    copy's globals, so a shared copy would draw with whichever task set them last. Executing the source in a module of our own goes round that loader."""
    module = types.ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(path.read_text(), str(path), 'exec'), module.__dict__)
    return module


ORACLE, STATES = _load('t681_oracle', HERE / 'oracle.py'), _load('t681_states', HERE / 'states.py')
FORM = _private('t681_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []

# the screens whose keys are tried one by one, with the state they start from
KEYED = {'results': ([11, 0], '01EF:3EE3'), 'results-week': ([11, 1], '01EF:3EE3'), 'fixtures': ([2], '0006:07A1')}
CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T681'
    return record


def outcomes(screen):
    """What each key code does to the opened screen: 'ends' it, leaves the grid the 'same', or 'changes' it (the club bar starts on the human's club)."""
    words, routine = KEYED[screen]
    machine = FORM.machine()
    ds, regions = STATES.world(ORACLE, **STATES.SEASON)
    out = {'ends': [], 'same': [], 'changes': []}
    for code in CODES:
        shots = machine.run(routine, words, ds, regions, [code, STATES.ESC, STATES.ESC])['shots']
        seen = [ORACLE.split(s['screen'], s['origin']) for s in shots[:2]]
        if code == STATES.ESC or len(shots) < 2:
            out['ends'].append(code)
        else:
            out['same' if seen[0] == seen[1] else 'changes'].append(code)
    return out


def keys_record():
    return {'task': 'T681', 'state': 'the season of states.SEASON, week 13', 'screens': {screen: outcomes(screen) for screen in KEYED}}


def stored_latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


def key_problems(screens=None):
    record = stored_latest('keys')['screens']
    return [f'keys, {s}: {outcomes(s)} is not {record[s]}' for s in screens or KEYED if outcomes(s) != record[s]]


def viewer_problems(records=None):
    """With the viewer's flag set each grid is the running season's."""
    out = []
    for screen in ('viewer-fixtures', 'viewer-cups'):
        states = (records or {}).get(screen) or FORM.latest(screen)['states']
        grids = {name: [{k: s[k] for k in ('mask', 'cells', 'screens', 'key')} for s in states if s['name'] == name] for name in ('running', 'viewer')}
        if not grids['running'] or grids['running'] != grids['viewer']:
            out.append(f'{screen}: the viewer draws another grid')
    return out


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
    found = key_problems() + viewer_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T681 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
