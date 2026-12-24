#!/usr/bin/env python3
"""T695 (F690): run the eleven callers of the status colour `1B55:724A` from the listings and compare them with the records and with `model.py`, with T649's record and
leak functions (`runs/T649/check.py`) on this task's machine and states.

    python3 runs/T695/check.py --check         the callers, `724A` for every byte, the places, every record drawn again, no stored screen's cell written out
    python3 runs/T695/check.py --record N      write <caller>-r000N.json and marks-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original."""
import argparse
import collections
import functools
import hashlib
import importlib.util
import json
import re
import sys
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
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


ORACLE, STATES, MODEL = _load('t695_oracle', HERE / 'oracle.py'), _load('t695_states', HERE / 'states.py'), _load('t695_model', HERE / 'model.py')
FORM = _private('t695_t649_check', HERE.parent / 'T649/check.py')          # its draw, text, latest, differences and leaks, on the objects below
FORM.ORACLE, FORM.STATES, FORM.HERE, FORM._MACHINE = ORACLE, STATES, HERE, []

LIST_RECORD = ROOT / 'runs/T629/list-r0004.json'          # F624's squad list with every status in one screen
# F624's state: place in the squad -> (fitness byte, status byte); the list is sorted, so a man is found by his name (`PLAYER B` is place 2), in columns 62 to 69
LIST_PLACES = {2: (0, 0), 3: (20, 0x80), 4: (20, 0x20), 5: (20, 0x10), 6: (20, 0x08), 7: (20, 0x04), 8: (20, 0x02)}


def draw(screen, states=None, patches=()):
    record = FORM.draw(screen, states, patches)
    record['task'] = 'T695'
    return record


# ---------------------------------------------------------------- the callers of 724A

def callers():
    """Every way into `1B55:724A` in the committed listings, code and data stretches alike: a far pointer to it anywhere (the bytes `4A 72 55 1B`), and in its own
    segment a near call or jump whose target is it. Returns the addresses of the instructions."""
    far, near = [], []
    paths = collections.defaultdict(list)
    for path in sorted(ORACLE.LISTING.CODE.glob('seg_*.asm')):
        paths[int(re.match(r'seg_([0-9A-F]{4})_', path.name).group(1), 16)].append(path.name)
    for segment, names in sorted(paths.items()):
        data = ORACLE.LISTING.listing_bytes(segment, names)
        for address in data:
            offset = address - 16 * segment
            take = lambda n: bytes(data.get(address + k, 0) for k in range(n))
            if take(4) == bytes.fromhex('4a72551b'):
                far.append(f'{segment:04X}:{offset - 1:04X}')
            if segment == 0x1B55 and data[address] in (0xE8, 0xE9) and address + 2 in data:
                if (offset + 3 + int.from_bytes(take(3)[1:], 'little')) & 0xFFFF == 0x724A:
                    near.append(f'{segment:04X}:{offset:04X}')
    ds = bytes(ORACLE.LISTING.data_bytes(0, 0x10000))
    far += [f'data:{m.start():04X}' for m in re.finditer(re.escape(bytes.fromhex('4a72551b')), ds)]
    return sorted(far + near)


# ---------------------------------------------------------------- the screens with one site's answer made visible

def cells(shot):
    """The printed cells of a capture: (row, column) -> (code, attribute)."""
    out = {}
    for at in range(2000):
        if 'P' in (shot['origin'][2 * at], shot['origin'][2 * at + 1]):
            out[(at // 80 + 1, at % 80 + 1)] = (shot['screen'][2 * at], shot['screen'][2 * at + 1])
    return out


def screen_of(site):
    caller = ORACLE.SITES[site][0]
    return ('06E8:36EA' if caller == '06E8:35FB' else caller).replace(':', '-')


@functools.lru_cache(None)
def tint_machine(site):
    """One machine a site: the emulator keeps its translation of code it has run, so changed code never shares a machine with the listing's."""
    return ORACLE.Machine()


@functools.lru_cache(None)
def shot(screen, state, site=None):
    m = tint_machine(site) if site else FORM.machine()
    return cells(FORM.run(m, screen, state, ORACLE.tint(site) if site else ())['shots'][0])


@functools.lru_cache(None)
def tinted(site, state):
    """The cells site colours in `state`: those that take the made-up colour when the site's answer is replaced."""
    screen = screen_of(site)
    plain, patched = shot(screen, state), shot(screen, state, site)
    assert set(plain) == set(patched) and all(plain[k][0] == patched[k][0] for k in plain), (site, state)
    out = sorted(k for k in plain if plain[k] != patched[k])
    assert all(patched[k][1] == ORACLE.TINT for k in out), (site, state)
    return tuple(out)


def spans(found):
    """Cells as [row, first column, last column] runs."""
    out = []
    for row, column in found:
        if out and out[-1][0] == row and out[-1][2] == column - 1:
            out[-1][2] = column
        else:
            out.append([row, column, column])
    return out


@functools.lru_cache(None)
def answer_cases():
    """Every fitness byte with every status byte (position 6), then every position of a fit man."""
    return tuple((f, s, STATES.CURRENT) for f in range(256) for s in range(256)) + tuple((20, 0, b) for b in range(14))


@functools.lru_cache(None)
def answers():
    return tuple(ORACLE.answers(answer_cases()))


def marks_record():
    got = answers()
    return {'task': 'T695', 'edition': '96',
            'answers': {'cases': len(got), 'sha256': hashlib.sha256(bytes(got)).hexdigest(),
                        'position 6, 65536 byte pairs': {str(k): v for k, v in sorted(collections.Counter(got[:65536]).items())}},
            'sites': {site: {'caller': ORACLE.SITES[site][0], 'screen': screen_of(site), 'spans': {state: spans(tinted(site, state)) for state in STATES.MARKS},
                             'attributes': {state: sorted({shot(screen_of(site), state)[k][1] for k in tinted(site, state)}) for state in STATES.MARKS}}
                      for site in ORACLE.SITES}}


def comparison_problems(model=None, cases=None):
    """The model against the machine code: `724A`'s answer for every pair of bytes and every position, and for each call site and state the cells it colours and
    their colour."""
    model = model or MODEL
    out = []
    table = ORACLE.position_colours()
    for (fitness, status, position), got in zip(answer_cases(), answers()):
        want = model.colour(fitness, status, table[position])
        if got != want:
            out.append(f'724A({fitness}, {status:02X}h, position {position}): {got}, the model {want}')
            if len(out) >= 5:
                return out
    if set(model.SITES) != set(ORACLE.SITES):
        return ['the model names other call sites']
    for site, (byte, _, _) in model.SITES.items():
        screen = screen_of(site)
        for state, (fitness, status) in STATES.MARKS.items():
            want_places = model.places(site, 20 if fitness is None else fitness, status)
            got = spans(tinted(site, state))
            if got != sorted(want_places):
                out.append(f'{site} {state}: colours {got}, the model {sorted(want_places)}')
                continue
            position = {6: STATES.CURRENT, 7: STATES.FIRST}[byte]
            want = model.colour(20 if fitness is None else fitness, status, table[position])
            found = {shot(screen, state)[k][1] for k in tinted(site, state)}
            if found != {want}:
                out.append(f'{site} {state}: colour {sorted(found)}, the model {want}')
        if len(out) >= 5:
            break
    return out


def list_problems(record=None):
    """F624's squad list, from its committed record: the name of each marked place in the model's colour and the position letter in the position's."""
    record = record or json.loads(LIST_RECORD.read_text())
    capture = [s for s in record['states'] if s['name'] == 'the marks and the cursor'][0]
    found = {(r, c): (code, a) for r, c, code, a in capture['cells']}
    names = {row: ''.join(chr(found.get((row, column), (32, 0))[0] or 32) for column in range(62, 70)) for row in range(1, 26)}
    table, positions = ORACLE.position_colours(), STATES.T629.POSITIONS
    out = []
    for place, (fitness, status) in LIST_PLACES.items():
        name, position = f'PLAYER {chr(64 + place)}', positions[place - 1]
        rows = [row for row, text in names.items() if text == name]
        if len(rows) != 1:
            out.append(f'T629 list: {name} stands on {len(rows)} rows')
            continue
        colours = {a for (r, c), (_, a) in found.items() if r == rows[0] and 62 <= c <= 69}
        want = MODEL.colour(fitness, status, table[position])
        if colours != {want}:
            out.append(f'T629 list, {name}: name colours {sorted(colours)}, the model {want}')
        letter = found.get((rows[0], 74), (None, None))[1]
        if letter != table[position]:
            out.append(f'T629 list, {name}: letter colour {letter}, the position\'s {table[position]}')
    return out


def record_problems(screens=None):
    return [f'{screen}: {x}' for screen in screens or STATES.SCREENS for x in FORM.differences(FORM.latest(screen), draw(screen))[:10]]


def leak_problems(screens=None):
    return FORM.leak_problems(list(screens or STATES.SCREENS))


def marks_problems(record=None):
    record = record or FORM.latest('marks')
    fresh = json.loads(json.dumps(marks_record()))
    return [f'marks: {key} differs' for key in sorted(set(record) | set(fresh)) if record.get(key) != fresh.get(key)]


def caller_problems():
    want = sorted(ORACLE.SITES)
    got = callers()
    return [] if got == want else [f'the listings call 724A at {got}, not at {want}']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        for name, make in [(screen, functools.partial(draw, screen)) for screen in STATES.SCREENS] + [('marks', marks_record)]:
            path = HERE / f'{name}-r{args.record:04d}.json'
            if not path.exists():
                with open(path, 'x') as out:
                    out.write(FORM.text(make()) if name != 'marks' else json.dumps(make(), separators=(',', ':')) + '\n')
                print(path.name, path.stat().st_size)
        return 0
    found = caller_problems() + comparison_problems() + list_problems() + marks_problems() + record_problems() + leak_problems()
    for line in found[:30]:
        print(line)
    print('T695 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
