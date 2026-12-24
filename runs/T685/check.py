#!/usr/bin/env python3
"""T685 (F680): make the squad list's boxes again from the listings and compare them with the records, with T649's record and leak functions
(`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T685/check.py --check         the keys, the bytes written, every record drawn again, no stored screen's cell written out
    python3 runs/T685/check.py --record N      write <screen>-r000N.json, writes-r000N.json and keys-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original."""
import argparse
import hashlib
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


ORACLE, STATES = _load('t685_oracle', HERE / 'oracle.py'), _load('t685_states', HERE / 'states.py')
FORM = _private('t685_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []

E_, R_ = STATES.ESC, STATES.RETURN
# the boxes whose keys are tried one by one: (screen, state, the keys that open the box, the keys that finish the visit)
KEYED = {'the release question': ('release', 'a contracted player, asked twice', [STATES.DOWN, STATES.F], [E_] * 3),
         'the cost question': ('release', 'a contracted player, asked twice', [STATES.DOWN, STATES.F, STATES.Y], [E_] * 3),
         'the sale question': ('sell', 'sold', [STATES.DOWN, STATES.S], [E_] * 3),
         'a message': ('sell', 'sold', [STATES.DOWN, STATES.S, STATES.Y], [E_] * 3),
         'the position, from the third': ('youth', 'a goalkeeper, the first length', [STATES.H, STATES.DOWN, STATES.DOWN], [E_] * 3),
         'the trial length, from the second': ('youth', 'a goalkeeper, the first length', [STATES.H, R_, STATES.DOWN], [R_] + [E_] * 3)}
CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key is F639's
TABLES = ('p8', 'p15', 'clubs', 'money', 'finance', 'game')


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T685'
    return record


_PLAIN, _WORLDS = [], {}


def visit(args, keys):
    """One visit to the squad list: the run, and the tables as it leaves them."""
    if not _PLAIN:
        _PLAIN.append(ORACLE.plain_machine())
    machine, made = _PLAIN[0], json.dumps(args, sort_keys=True)
    if made not in _WORLDS:
        _WORLDS[made] = STATES.world(ORACLE, **args)
    ds, regions = _WORLDS[made]
    result = machine.run(STATES.ROUTINE, STATES.WORDS, ds, regions, list(keys))
    after = {name: bytes(machine.uc.mem_read(ORACLE.REGIONS[name][1] * 16, len(regions[name]))) for name in TABLES}
    return result, regions, after


def written(args, keys):
    """[table, offset, before, after] for every byte the visit changes that a visit with only `Esc` does not change the same way."""
    _, regions, after = visit(args, keys)
    _, _, plain = visit(args, [E_])
    return [[name, at, regions[name][at], after[name][at]] for name in TABLES for at in range(len(after[name]))
            if after[name][at] != regions[name][at] and after[name][at] != plain[name][at]]


def writes_record():
    return {'task': 'T685', 'states': {f'{screen}: {state}': written(*table[state]) for screen, table in STATES.TABLES.items() for state in table}}


def groups(name):
    """The codes by what they do in the box: the screen at the next key read and the tables as the visit ends. The largest group is kept by its size only."""
    screen, state, before, finish = KEYED[name]
    args = STATES.TABLES[screen][state][0]
    found = {}
    for code in CODES:
        result, _, after = visit(args, before + [code] + finish)
        shots = result['shots']
        seen = shots[len(before) + 1]['screen'] if len(shots) > len(before) + 1 else b''
        signature = hashlib.sha256(seen + b''.join(after[t] for t in TABLES)).hexdigest()
        found.setdefault(signature, []).append(code)
    ordered = sorted(found.values(), key=lambda g: (-len(g), g))
    return {'every other code': len(ordered[0]), 'the groups apart': sorted(ordered[1:])}


def stored_latest(name):
    return json.loads(sorted(HERE.glob(f'{name}-r*.json'))[-1].read_text())


def side_by_side(names):
    if len(names) == 1:
        return [groups(names[0])]
    with multiprocessing.get_context('fork').Pool(4) as pool:
        return pool.map(groups, names, chunksize=1)


def keys_record():
    return {'task': 'T685', 'boxes': {name: {'state': KEYED[name][1], 'keys_before': KEYED[name][2], **got} for name, got in zip(KEYED, side_by_side(list(KEYED)))}}


def key_problems(boxes=None):
    record, names = stored_latest('keys')['boxes'], list(boxes or KEYED)
    return [f'keys, {n}: {got} is not the record\'s' for n, got in zip(names, side_by_side(names)) if got != {k: record[n][k] for k in got}]


def writes_problems():
    record, now = stored_latest('writes')['states'], writes_record()['states']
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
        for stem, make in [(s, lambda s=s: FORM.text(draw(s))) for s in STATES.SCREENS] + [
                ('writes', lambda: json.dumps(writes_record(), separators=(',', ':')) + '\n'), ('keys', lambda: json.dumps(keys_record(), separators=(',', ':')) + '\n')]:
            path = HERE / f'{stem}-r{args.record:04d}.json'
            if not path.exists():
                body = make()
                with open(path, 'x') as out:
                    out.write(body)
                print(path.name, path.stat().st_size)
        return 0
    found = key_problems() + writes_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T685 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
