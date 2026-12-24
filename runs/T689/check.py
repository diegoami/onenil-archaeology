#!/usr/bin/env python3
"""T689 (F680): the manager's own list: what Return, codes 7 and 8 and the squad's keys do there, drawn and compared with the records on T685's machine.

    python3 runs/T689/check.py --check         every record drawn again, the bytes written, no stored screen's cell written out
    python3 runs/T689/check.py --record N      write <name>-r000N.json and writes-r000N.json (append-only)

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


BOXES = _private('t689_t685_check', HERE.parent / 'T685/check.py')
STATES = _load('t689_states', HERE / 'states.py')
FORM = BOXES.FORM
FORM.STATES, FORM.HERE = STATES, HERE


def draw(screen, states=None):
    record = FORM.draw(screen, states)
    record['task'] = 'T689'
    return record


def written(who, name):
    """The bytes the key changes: against the visit that brings the player under the cursor and leaves."""
    args, keys = STATES.TABLES[f'own-{who}'][name]
    _, regions, after = BOXES.visit(args, keys)
    _, _, plain = BOXES.visit(args, STATES.ON[who][1] + [STATES.ESC])
    return [[t, at, plain[t][at], after[t][at]] for t in BOXES.TABLES for at in range(len(after[t])) if after[t][at] != plain[t][at]]


def writes_record():
    return {'task': 'T689', 'states': {f'{who}: {name}': written(who, name) for who in STATES.ON for name in STATES.KEYS}}


def writes_problems():
    record = json.loads(sorted(HERE.glob('writes-r*.json'))[-1].read_text())['states']
    now = writes_record()['states']
    return [f'writes, {name}: not the record\'s' for name in sorted({*record, *now}) if record.get(name) != now.get(name)]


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
        for stem, make in [(s, lambda s=s: FORM.text(draw(s))) for s in STATES.SCREENS] + [('writes', lambda: json.dumps(writes_record(), separators=(',', ':')) + '\n')]:
            path = HERE / f'{stem}-r{args.record:04d}.json'
            if not path.exists():
                body = make()
                with open(path, 'x') as out:
                    out.write(body)
                print(path.name, path.stat().st_size)
        return 0
    found = writes_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T689 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
