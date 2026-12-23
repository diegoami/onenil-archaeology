#!/usr/bin/env python3
"""T647 (F642): make the league table again from the listings and compare it with the records and the model.

    python3 -B runs/T647/check.py --check        every part, side by side (the parts: records, leak, model)
    python3 -B runs/T647/check.py --part NAME    one part
    python3 -B runs/T647/check.py --record N     write screens-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't647_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
PARTS = ('records', 'leak', 'model')
_MACHINE, CACHE = [], {}
# routine -> its length: the listing's bytes the screens and the model rest on are pinned by digest in `pins.json`
PINS = {'01EF:44D1': 425, '01EF:467A': 201, '01EF:4743': 171, '1B55:0E7A': 40, '1B55:0EA2': 65, '1B55:0EE3': 86,
        '232A:0283': 135, '232A:039D': 126, '232A:041B': 134, '232A:0555': 392, '232A:06E5': 136, '232A:0869': 306,
        '232A:099B': 36, '232A:0E60': 100, '232A:0EC4': 82, '24BC:042B': 97, '24BC:048C': 52, '06E8:0000': 48,
        '232A:07C9': 45, '24BC:0000': 88, '24BC:0277': 29, '24BC:0294': 30, '24BC:034B': 34}
QUESTION = 0x232A * 16 + 0x0824     # the print question, a string of the code segment, and the suffix `0x06DD`
SUFFIX = 0x232A * 16 + 0x06DD


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def pstr(address):
    code = ORACLE.BASE.image()
    return bytes(code[address + 1 + k] for k in range(code[address]))


def question_text():
    if 'question' not in CACHE:                            # reading the listings takes a tenth of a second
        CACHE['question'] = pstr(QUESTION) + pstr(SUFFIX)
    return CACHE['question']


def routine_bytes(where):
    seg, off = (int(part, 16) for part in where.split(':'))
    code = ORACLE.BASE.image()
    return bytes(code.get(seg * 16 + off + k, 0x100) & 0xFF for k in range(PINS[where]))


def pin_problems():
    pins = json.loads((HERE / 'pins.json').read_text())
    return [f'the bytes of {w} differ' for w in PINS if hashlib.sha256(routine_bytes(w)).hexdigest() != pins[w]]


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def run(m, spec, browse, keys, patches=()):
    ds, regions = STATES.memory(ORACLE, STATES.league(**spec))
    return m.run(ORACLE.ROUTINE, [browse], ds, regions, list(keys), patches=patches)


def changed(before, after):
    """The cells whose character or attribute differ, as `[row, first column, last column]` runs (no character)."""
    spots = [(k // 80 + 1, k % 80 + 1) for k in range(2000) if before[2 * k:2 * k + 2] != after[2 * k:2 * k + 2]]
    out = []
    for row, column in spots:
        if out and out[-1][0] == row and out[-1][2] == column - 1:
            out[-1][2] = column
        else:
            out.append([row, column, column])
    return {'cells': len(spots), 'runs': out}


def draw(patches=(), states=None):
    """The record: the distinct screens, and for each state one entry a key read: the page, the key given, the screen
    (by its number) and what differs from the screen at the read before."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    screens, numbers, out, used = [], {}, {}, set()
    for name in states or STATES.STATES:
        spec, browse, keys = STATES.STATES[name]
        result = run(m, spec, browse, keys, patches)
        reads, before = [], None
        for shot in result['shots']:
            split = ORACLE.split(shot['screen'], shot['origin'])
            used.update(split['screens'].values())
            body = json.dumps(split, sort_keys=True)
            if body not in numbers:
                numbers[body] = len(screens)
                screens.append(split)
            entry = {'page': shot['cursor']['page'], 'key': shot['key'], 'screen': numbers[body]}
            if before is not None:
                entry['changed'] = changed(before, shot['screen'])
            before = shot['screen']
            reads.append(entry)
        out[name] = {'world': spec, 'flag': browse, 'keys': keys, 'reads': reads, 'handed': result['handed'],
                     'printed_bytes': result['printed'], 'returned': result['returned']}
    return {'task': 'T647', 'edition': '96', 'stored_screens': [stored_screen(at) for at in sorted(used)],
            'screens': screens, 'states': out}


def text(record):
    """The record as compact JSON, one screen and one state a line."""
    lines = lambda items: ',\n'.join(items)
    head = json.dumps({k: record[k] for k in ('task', 'edition', 'stored_screens')})[:-1]
    screens = lines(json.dumps(s, separators=(',', ':')) for s in record['screens'])
    states = lines(f'{json.dumps(n)}:{json.dumps(s, separators=(",", ":"))}' for n, s in record['states'].items())
    return f'{head}, "screens": [\n{screens}\n], "states": {{\n{states}\n}}}}\n'


def latest_path():
    return sorted(HERE.glob('screens-r*.json'))[-1]


def latest():
    return json.loads(latest_path().read_text())


def reads(record, state):
    """The key reads of a state with their screens in place."""
    return [{**r, **record['screens'][r['screen']]} for r in record['states'][state]['reads']]


def printed_text(capture, row):
    """The printed characters of one row of a capture, a blank where nothing was printed."""
    line = [' '] * 80
    for r, column, code, _ in capture['cells']:
        if r == row and code is not None:
            line[column - 1] = bytes([code or 32]).decode('cp437')
    return ''.join(line)


def differences(record, fresh):
    """What in `record` the fresh drawing does not give."""
    fresh = json.loads(json.dumps(fresh))
    out = []
    if record['stored_screens'] != fresh['stored_screens']:
        out.append('the stored screens differ')
    if record['screens'] != fresh['screens']:
        out.append('the screens differ')
    a, b = record['states'], fresh['states']
    out += [f'{name}: only in one of the two' for name in sorted(a.keys() ^ b.keys())]
    for name in sorted(a.keys() & b.keys()):
        out += [f'{name}: {f} differs' for f in sorted(a[name].keys() | b[name].keys()) if a[name].get(f) != b[name].get(f)]
    return out


def leak_problems(record):
    """Every character of every stored screen changed, the screens drawn again: no recorded character may change."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for stored in record['stored_screens']:
        _, places, _ = ORACLE.walk_block(ds, stored['ds'])
        patches += [(ORACLE.DS_SEG * 16 + p, bytes([ds[p] % 0xFD + 1])) for p in places]
    fresh = json.loads(json.dumps(draw(patches=patches)))
    out = []
    for name, state in record['states'].items():
        a, b = reads(record, name), reads(fresh, name)
        if len(a) != len(b):
            out.append(f'{name}: the changed stored screens change the reads')
            continue
        out += [f'{name}: {field} follows a stored screen\'s characters' for one, two in zip(a, b)
                for field in ('mask', 'cells') if one[field] != two[field]]
    return out


# ---- the model against the machine code ----------------------------------------------------------------------------
def seen_grid(screen, origin):
    """The machine's screen in the model's form."""
    out = {}
    for k in range(2000):
        cell = (k // 80 + 1, k % 80 + 1)
        code, attribute = origin[2 * k], origin[2 * k + 1]
        if code == ORACLE.BASE.PRINTED or attribute == ORACLE.BASE.PRINTED:
            out[cell] = (screen[2 * k], screen[2 * k + 1])
        elif code is not None:
            out[cell] = ('stored', code)
    return out


def observe(case):
    """What the machine code does in a case."""
    key = repr(case)
    if key not in CACHE:
        spec, browse, keys = case
        result = run(machine(), spec, browse, keys)
        shots = [(s['cursor']['page'], seen_grid(s['screen'], s['origin'])) for s in result['shots']]
        CACHE[key] = (shots, result['handed'], result['printed'], result['returned'])
    return CACHE[key]


ALPHABET = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 0x20, ord('x'), ord('y'), ord('n'), 0xC9, 0xCD)


def random_keys(rng):
    keys = []
    for _ in range(rng.randrange(0, 6)):
        key = rng.choice(ALPHABET + (5, 6, 0xCD))
        keys.append(key)
        if key == 0xCD:
            keys += rng.choice(([], [ord('x')], [6, 13])) + [rng.choice((1, ord('n'), ord('N'), ord('y'), ord('Y')))]
    return keys


def cases():
    rng = random.Random(647)
    out = []
    # every key once from the first, a middle and the last page, browsed and looked at once
    for own, keys in ((40, ALPHABET[:-1]), (3, (1, 5, 6, 9, 10, 13)), (77, (1, 5, 6, 9, 10, 13))):
        for key in keys:
            for browse in (1, 0):
                out.append(({'own': own}, browse, [key]))
    for answer in (1, ord('n'), ord('N'), ord('y'), ord('Y')):
        for browse in (1, 0):
            out.append(({'own': 40}, browse, [0xCD, ord('x'), answer, 6]))
    for spec in ({'own': 0}, {'manager': 2, 'own': 20, 'second': 25}, {'manager': 2, 'own': 3, 'second': 70},
                 {'manager': 2, 'own': 20, 'second': 0}, {'values': 'zero', 'names': 'short'},
                 {'values': 'top', 'names': 'long'}, {'empty': (19, 32)}, {'mixed': True, 'seed': 5},
                 {'leagues': ['', 'A', 'THE LONGEST NAM', ' B', '..']}):
        out.append((spec, 1, [6, 5, 5, 9, 10]))
        out.append((spec, 0, []))
    for _ in range(60):
        spec = {'seed': rng.randrange(1000), 'manager': rng.choice((1, 2)), 'own': rng.choice((0, rng.randrange(1, 81))),
                'second': rng.choice((0, rng.randrange(1, 81))), 'mixed': rng.random() < 0.3,
                'empty': tuple(rng.sample(range(2, 81), rng.choice((0, 0, 3))))}
        spec['empty'] = tuple(p for p in spec['empty'] if (p - 1) % 16)   # the page's first place names the league
        out.append((spec, rng.choice((0, 1, 1, 1)), random_keys(rng)))
    return out


def model_answer(model, case):
    """What the model says of the same case."""
    spec, browse, keys = case
    return model.session(STATES.league(**spec), browse, keys, question_text())


def comparison_problems(model=MODEL, only=None):
    out = []
    for case in only or cases():
        seen = observe(case)
        try:
            said = model_answer(model, case)
        except Exception as error:                          # a wrong rule may fail instead of answering
            said = repr(error)
        if said != seen:
            out.append(f'{case}: the machine and the model differ')
    return out


PROBLEMS = {'records': lambda: pin_problems() + differences(latest(), draw()),
            'leak': lambda: leak_problems(latest()),
            'model': comparison_problems}


def part(name):
    problems = PROBLEMS[name]()
    for line in problems[:20]:
        print(line)
    if problems:
        print(f'{name}: {len(problems)} problem(s)')
        return 1
    print(f'{name}: done, no problem')
    return 0


def side_by_side():
    """Each part in a process of its own, at most four at once; a part passes only if it exits 0 and says it is done."""
    procs = {name: subprocess.Popen([sys.executable, '-B', str(Path(__file__)), '--part', name],
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for name in PARTS}
    failed = []
    for name, proc in procs.items():
        output = proc.communicate()[0]
        sys.stdout.write(output)
        if proc.returncode != 0 or f'{name}: done, no problem' not in output:
            failed.append(name)
    print('failed: ' + ', '.join(failed) if failed else 'T647 check: every part done, no problem')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--part', choices=PARTS)
    parser.add_argument('--record', type=int)
    args = parser.parse_args()
    if args.record:
        path = HERE / f'screens-r{args.record:04d}.json'
        if path.exists():
            raise SystemExit(f'{path} exists: a record is never overwritten')
        path.write_text(text(draw()))
        print(path)
        return 0
    if args.part:
        return part(args.part)
    return side_by_side()


if __name__ == '__main__':
    raise SystemExit(main())
