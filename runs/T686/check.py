#!/usr/bin/env python3
"""T686 (F681): make the market's and the scout's screens again from the listings and compare them with the records, with T649's record and leak functions
(`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T686/check.py --check         the keys, every record drawn again, no stored screen's cell written out
    python3 runs/T686/check.py --record N      write <screen>-r000N.json and keys-r000N.json (append-only)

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


ORACLE, STATES = _load('t686_oracle', HERE / 'oracle.py'), _load('t686_states', HERE / 'states.py')
FORM = _private('t686_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []

# the screens whose keys are tried one by one: (screen, state, the keys that lead there)
KEYED = {'the market list, at its top': ('market', 'three pages: the list and its keys', []),
         'the market list, a page down': ('market', 'three pages: the list and its keys', [STATES.PGDN]),
         'the conditions, on the search cell': ('conditions', 'as it opens: the cursor and a mark', []),
         'the conditions, on the first cell': ('conditions', 'as it opens: the cursor and a mark', [STATES.KEY_HOME]),
         'the result list, a page down': ('found', 'every condition set: the list', [STATES.RETURN, STATES.PGDN]),
         'the message: nobody fits': ('found', 'nobody fits', [STATES.RETURN])}
CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T686'
    return record


_PLAIN, _WORLDS = [], {}


def visit(screen, args, keys):
    """One run of the market or the scout: the captures, and the game state as it is left."""
    if not _PLAIN:
        _PLAIN.append(ORACLE.plain_machine())
    machine, made = _PLAIN[0], json.dumps(args, sort_keys=True)
    if made not in _WORLDS:
        _WORLDS[made] = STATES.world(ORACLE, **args)
    ds, regions = _WORLDS[made]
    routine, words, near, _ = STATES.SCREENS[screen]
    result = machine.run(routine, words, ds, regions, list(keys), near=near)
    state = bytes(machine.uc.mem_read(ORACLE.REGIONS['game'][1] * 16, 0x100)) + bytes(machine.uc.mem_read(ORACLE.DS_SEG * 16 + 0x9A2A, 1))
    return result, state


def outcomes(name):
    """What each key code does there: 'ends' the screen, leaves all the 'same', or 'changes' the screen or what is stored."""
    screen, state, before = KEYED[name]
    args = STATES.TABLES[screen][1][state][0]
    out = {'ends': [], 'same': [], 'changes': []}
    for code in CODES:
        result, after = visit(screen, args, before + [code, STATES.ESC, STATES.ESC, STATES.ESC])
        shots = result['shots']
        if len(shots) <= len(before) + 1:
            out['ends'].append(code)
            continue
        _, unmoved = visit(screen, args, before + [STATES.ESC, STATES.ESC, STATES.ESC])
        same = shots[len(before) + 1]['screen'] == shots[len(before)]['screen'] and after == unmoved
        out['same' if same else 'changes'].append(code)
    return out


def stored_latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


def side_by_side(names):
    if len(names) == 1:
        return [outcomes(names[0])]
    with multiprocessing.get_context('fork').Pool(4) as pool:
        return pool.map(outcomes, names, chunksize=1)


def keys_record():
    return {'task': 'T686', 'pages': {n: {'state': KEYED[n][1], 'keys_before': KEYED[n][2], **got} for n, got in zip(KEYED, side_by_side(list(KEYED)))}}


def key_problems(pages=None):
    record, names = stored_latest('keys')['pages'], list(pages or KEYED)
    return [f'keys, {n}: not the record\'s' for n, got in zip(names, side_by_side(names)) if got != {k: record[n][k] for k in got}]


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
        for stem, make in [(s, lambda s=s: FORM.text(draw(s))) for s in STATES.SCREENS] + [('keys', lambda: json.dumps(keys_record(), separators=(',', ':')) + '\n')]:
            path = HERE / f'{stem}-r{args.record:04d}.json'
            if not path.exists():
                body = make()
                with open(path, 'x') as out:
                    out.write(body)
                print(path.name, path.stat().st_size)
        return 0
    found = key_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T686 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
