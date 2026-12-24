#!/usr/bin/env python3
"""T684 (F679): make the statistics, the transfer history and the team histories again from the listings and compare them with the records, with T649's record and
leak functions (`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T684/check.py --check         the keys, every record drawn again, no stored screen's cell written out
    python3 runs/T684/check.py --record N      write <screen>-r000N.json and keys-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original."""
import argparse
import importlib.util
import json
import multiprocessing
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


ORACLE, STATES = _load('t684_oracle', HERE / 'oracle.py'), _load('t684_states', HERE / 'states.py')
FORM = _private('t684_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []

# the pages whose keys are tried one by one: (screen, state, the keys that open the page)
KEYED = {'statistics': ('statistics', 'late in a season, every division', []),
         'history, top': ('history', 'forty entries: the keys', []),
         'history, a page down': ('history', 'forty entries: the keys', [STATES.PGDN]),
         'team histories': ('team-histories', 'the list, then the page: its keys', [STATES.RETURN])}
CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T684'
    return record


def outcomes(name):
    """What each key code does on the page: 'ends' the screen, leaves the grid the 'same', or 'changes' it."""
    screen, state, before = KEYED[name]
    routine, words, near, table = STATES.SCREENS[screen]
    machine = FORM.machine()
    ds, regions = STATES.world(ORACLE, **table[state][0])
    out = {'ends': [], 'same': [], 'changes': []}
    for code in CODES:
        shots = machine.run(routine, words, ds, regions, before + [code, STATES.ESC, STATES.ESC], near=near)['shots']
        seen = [ORACLE.split(s['screen'], s['origin']) for s in shots[len(before):len(before) + 2]]
        if code == STATES.ESC or len(seen) < 2:
            out['ends'].append(code)
        else:
            out['same' if seen[0] == seen[1] else 'changes'].append(code)
    return out


def keys_record():
    return {'task': 'T684', 'pages': {name: {'state': KEYED[name][1], 'keys_before': KEYED[name][2], **outcomes(name)} for name in KEYED}}


def stored_latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


def key_problems(pages=None):
    """The pages side by side: trying every code is most of the check's time."""
    record = stored_latest('keys')['pages']
    pages = list(pages or KEYED)
    if len(pages) > 1:
        with multiprocessing.get_context('fork').Pool(len(pages)) as pool:
            tried = pool.map(outcomes, pages)
    else:
        tried = [outcomes(p) for p in pages]
    return [f'keys, {p}: {got} is not the record\'s' for p, got in zip(pages, tried) if got != {k: record[p][k] for k in ('ends', 'same', 'changes')}]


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
    print('T684 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
