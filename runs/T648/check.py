#!/usr/bin/env python3
"""T648 (F643): draw the cash-flow screen again from the listings and compare it with the records and the model.

    python3 -B runs/T648/check.py --check        every part, side by side (the parts: records, leak, model, numbers)
    python3 -B runs/T648/check.py --part NAME    one part
    python3 -B runs/T648/check.py --record N     write screens-r000N.json (append-only)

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
    spec = importlib.util.spec_from_file_location(f't648_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
PARTS = ('records', 'leak', 'model', 'numbers')
_MACHINE, CACHE = [], {}
# routine -> its length: the listing's bytes the screens and the model rest on are pinned by digest in `pins.json`
PINS = {'1B55:38EF': 531, '1B55:101E': 143, '1B55:0F95': 137, '1B55:0EE3': 86, '1B55:0EA2': 65, '1B55:0E7A': 40, '1B55:2ACF': 75, '1B55:2B43': 518, '1B55:2DB9': 319,
        '1B55:1EF4': 82, '1B55:265B': 98, '1B55:35F5': 89, '1B55:364E': 37, '1B55:3673': 66, '232A:0098': 61, '232A:0795': 52, '232A:0869': 306, '232A:099B': 36,
        '232A:0E60': 100, '232A:0EC4': 82, '24BC:042B': 97, '24BC:048C': 52, '24BC:0568': 48, '24BC:0598': 48, '24BC:0637': 48, '24BC:0702': 122}
# the program's own strings, in the code segments
TEXTS = {'ready': (0x1B55, 0x2D49), 'weeks': (0x1B55, 0x2D68), 'full': (0x1B55, 0x2D6F), 'no money': (0x1B55, 0x2D9D), 'bought': (0x1B55, 0x2B1A), 'colon': (0x24BC, 0x06F2),
         'key': (0x24BC, 0x06F6), 'question': (0x232A, 0x0824), 'yes or no': (0x232A, 0x06DD)}


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def pstr(where):
    if 'code' not in CACHE:                                # reading the listings takes a tenth of a second
        CACHE['code'] = ORACLE.BASE.image()
    code, address = CACHE['code'], where[0] * 16 + where[1]
    return bytes(code[address + 1 + k] for k in range(code[address]))


def texts():
    """The program's own strings the model prints, and the made-up managers' initials and names."""
    if 'texts' not in CACHE:
        own = {name: pstr(where) for name, where in TEXTS.items()}
        CACHE['texts'] = {**own, 'any key': own['colon'] + own['key'], 'question': own['question'] + own['yes or no'],
                          'managers': {who: (initial.encode(), label.encode()) for who, (initial, label) in STATES.MANAGERS.items()}}
    return CACHE['texts']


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


def run(m, spec, keys, patches=()):
    ds, regions = STATES.memory(ORACLE, STATES.world(**spec))
    return m.run(ORACLE.ROUTINE, [], ds, regions, list(keys), patches=patches)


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


def left(spec, result):
    """What the routine leaves in the data: the fields of the manager's finance record that differ, and the club's
    capacity."""
    w = STATES.world(**spec)
    m, club = w['manager'], w['clubs_of'][w['manager']]
    at = STATES.RECORD * (m - 1)
    before, after = STATES.record_bytes(w['fields'][m]), result['finance'][at:at + STATES.RECORD]
    out = {}
    for name, (offset, size, signed) in STATES.FIELDS.items():
        one, two = (int.from_bytes(b[offset:offset + size], 'little', signed=signed) for b in (before, after))
        if one != two:
            out[name] = two
    return {'fields': out, 'capacity': result['ds'][0xD9E5 + club] if club else None}


def draw(patches=(), states=None):
    """The record: the distinct screens, and for each state one entry a key read: the key given, the screen (by its
    number), what differs from the screen at the read before, the seats offered in a purchase; then the screen and the
    data as they are left."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    screens, numbers, out, used = [], {}, {}, set()

    def keep(screen, origin):
        split = ORACLE.split(screen, origin)
        used.update(split['screens'].values())
        body = json.dumps(split, sort_keys=True)
        if body not in numbers:
            numbers[body] = len(screens)
            screens.append(split)
        return numbers[body]

    for name in states or STATES.STATES:
        spec, keys = STATES.STATES[name]
        result = run(m, spec, keys, patches)
        reads, before = [], None
        for shot in result['shots']:
            entry = {'key': shot['key'], 'screen': keep(shot['screen'], shot['origin'])}
            if 'count' in shot['cursor']:
                entry['seats_offered'] = shot['cursor']['count']
            if before is not None:
                entry['changed'] = changed(before, shot['screen'])
            before = shot['screen']
            reads.append(entry)
        final = keep(result['final']['screen'], result['final']['origin'])
        out[name] = {'world': spec, 'keys': keys, 'reads': reads, 'final': final, 'left': left(spec, result),
                     'printed_bytes': result['printed'], 'returned': result['returned']}
    return {'task': 'T648', 'edition': '96', 'stored_screens': [stored_screen(at) for at in sorted(used)],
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


def final(record, state):
    return record['screens'][record['states'][state]['final']]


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
        a, b = reads(record, name) + [final(record, name)], reads(fresh, name) + [final(fresh, name)]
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
        spec, keys = case
        result = run(machine(), spec, keys)
        w = STATES.world(**spec)
        m, club = w['manager'], w['clubs_of'][w['manager']]
        at = STATES.RECORD * (m - 1)
        CACHE[key] = ([seen_grid(s['screen'], s['origin']) for s in result['shots']],
                      seen_grid(result['final']['screen'], result['final']['origin']),
                      result['finance'][at:at + STATES.RECORD], result['ds'][0xD9E5 + club] if club else w['capacity'],
                      result['printed'], result['returned'])
    return CACHE[key]


def model_answer(model, case):
    """What the model says of the same case."""
    spec, keys = case
    shots, shown, fields, capacity, printed, returned = model.session(STATES.world(**spec), keys, texts())
    return shots, shown, STATES.record_bytes(fields), capacity, printed, returned


ALPHABET = tuple(STATES.EVERY_KEY.values()) + (STATES.PRINT,)


def random_keys(rng, inside=False):
    keys = [STATES.INSERT] if rng.random() < 0.6 else []
    for _ in range(rng.randrange(0, 9)):
        key = rng.choice(ALPHABET + (5, 6, 7, 8, 9, 10, 11, 12, 2, 13, 1, 0xCD, 0xCD))
        keys.append(key)
        if key == STATES.PRINT:
            keys += rng.choice(([], [ord('x')], [6, 13])) + [rng.choice((1, ord('n'), ord('N'), ord('y'), ord('Y')))]
    return keys


def random_value(rng):
    return rng.choice((0, 1, -1, 999, 1000, -1000, rng.randrange(-10 ** 6, 10 ** 6), rng.randrange(-2 ** 31, 2 ** 31), 2 ** 31 - 1, -2 ** 31))


def cases():
    rng = random.Random(648)
    out = [STATES.STATES[name] for name in STATES.STATES]
    # the purchase's limits: the cash that just affords one, two and all of the seats
    for units in (1, 2, 3, 110):
        for above in (-1, 0, 1):
            fields = dict(STATES.ORDINARY, funds=500000 * units - 820000 + above)
            out.append(({'fields': fields}, [STATES.INSERT, STATES.END, STATES.RETURN, 2]))
    for capacity in (148, 149, 150, 151, 255, 0):
        out.append(({'fields': dict(STATES.ORDINARY, funds=10 ** 9), 'capacity': capacity}, [13, 10, 8, 2, 2]))
    for _ in range(250):
        fields = {name: random_value(rng) for name in STATES.PRINTED_FIELDS if name != 'staff'}
        fields.update(staff=rng.randrange(65536), work=rng.choice((0, 0, 0, 1, 2, 29, 65535)), seats=rng.choice((0, 1, 20, 150, 300, 65535)))
        for name in ('sold_new', 'bought_new', 'contracts_new'):
            fields[name] = rng.choice((0, 0, 1000000, rng.randrange(-10 ** 7, 10 ** 7)))
        if rng.random() < 0.6:
            fields['funds'] = rng.randrange(-10 ** 6, 3 * 10 ** 7)
        spec = {'fields': fields, 'manager': rng.choice((1, 2)), 'club': rng.choice((0, 3, 5, 9, 80, 200, 3, 5)), 'level': rng.randrange(5),
                'capacity': rng.choice((0, 40, 149, 150, rng.randrange(256))), 'standing': rng.randrange(256), 'youth': rng.choice((0, rng.randrange(256))),
                'default_youth': rng.randrange(256), 'staff_byte': rng.randrange(256), 'staff_index': rng.randrange(1, 40)}
        spec['second'] = rng.choice((0, 11))
        out.append((spec, random_keys(rng)))
    return out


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


# ---- the number printer alone ----------------------------------------------------------------------------------------
NUMBER_ROUTINE = '1B55:101E'


def number_values():
    """Every width with both signs, the neighbours of each power of ten, the ends of 32 bits, and drawn numbers."""
    rng = random.Random(101)
    values = {0, 2 ** 31 - 1, -2 ** 31, 2 ** 31 - 2, -2 ** 31 + 1}
    for k in range(10):
        for near in (10 ** k - 1, 10 ** k, 10 ** k + 1):
            values |= {near, -near}
    values |= {rng.randrange(-10 ** rng.randrange(1, 10), 10 ** rng.randrange(1, 10)) for _ in range(200)}
    return sorted(values)


def printed_number(value, row, column, attribute):
    """The cells `1B55:101E` writes into the back buffer: it is a far routine that pops its four words."""
    if ('number', value, row, column, attribute) not in CACHE:
        ds, regions = STATES.memory(ORACLE, STATES.world())
        ds = bytearray(ds)
        ds[0xDD64:0xDD66] = attribute.to_bytes(2, 'little')
        unsigned = value % 2 ** 32
        m = machine()
        result = m.run(NUMBER_ROUTINE, [unsigned >> 16, unsigned & 0xFFFF, row, column], bytes(ds), regions, [])
        base = ORACLE.REGIONS['back'][1] * 16
        cells = {}
        for k in range(2000):
            if m.origin.get(base + 2 * k) == ORACLE.BASE.PRINTED:
                pair = bytes(m.uc.mem_read(base + 2 * k, 2))
                cells[k // 80 + 1, k % 80 + 1] = (pair[0], pair[1])
        CACHE['number', value, row, column, attribute] = (cells, result['returned'])
    return CACHE['number', value, row, column, attribute]


def number_problems(model=MODEL):
    out = []
    for value in number_values():
        for row, column, attribute in ((6, 38, 0x70), (23, 79, 0x50)):
            said = {}
            model.number(said, value, row, column, attribute)
            if (said, True) != printed_number(value, row, column, attribute):
                out.append(f'{value} at {row},{column}: the machine and the model differ')
    return out


# ---- the two ways in -------------------------------------------------------------------------------------------------
# `1B55:38EF` has two calls in the listings: the weekly finance pass `06E8:067E` (at 0891, for every human manager) and the main menu `0006:1B52` (at 1E78, row 18). Each is run whole as machine code with `38EF` real
CALLS = ('0006:1E78', '06E8:0891')
TO_ROW_18 = [STATES.DOWN] * 17 + [STATES.RETURN]            # the menu opens on row 1: seventeen times Down, then Return


def call_sites():
    """Every instruction of the listings that calls `1B55:38EF`, far or near."""
    out = []
    for path in sorted((ORACLE.LISTING.CODE).glob('seg_*.asm')):
        seg = path.name.split('_')[1]
        for line in path.read_text().splitlines():
            if 'call far 1B55:38EF' in line or (seg == '1B55' and line.rstrip().endswith('call 0x38ef')):
                out.append(f'{seg}:{line.split()[0]}')
    return sorted(out)


def _week(keys, **spec):
    return ('06E8:067E', spec, list(keys))


def _menu(after, **spec):
    return ('0006:1B52', spec, TO_ROW_18 + list(after))


W, END_, ESC_, RET, INS = STATES.WORKING, STATES.ENDING, STATES.ESC, STATES.RETURN, STATES.INSERT
CALLER_CASES = {
    **{f'week, one manager, {name}': _week(keys, fields=W) for name, keys in (('Return', [RET]), ('Esc', [ESC_]), ('a letter', [120]), ('Insert', [INS, 120]))},
    'week, two managers, both with work': _week([RET, RET], second=5, fields=W, other=W),
    'week, two managers, the second without a club': _week([RET], fields=W, other=W),
    'week, the last week of work': _week([RET, ESC_], fields=END_),
    'week, no work, Insert': _week([INS, ESC_]),
    **{f'menu row 18, {name}': _menu(keys + [ESC_], fields=W) for name, keys in (('Return', [RET]), ('Esc', [ESC_]), ('a letter', [120]), ('Insert', [INS, 120]))},
    'menu row 18, opened three times': _menu([RET, RET, RET, RET, RET, ESC_], fields=W),
    'menu row 18, the last week of work': _menu([RET, ESC_, ESC_], fields=END_),
    'menu row 18, no work, Insert': _menu([INS, ESC_, ESC_]),
    'menu row 18, without a club': _menu([RET, ESC_], club=0, fields=W),
}


def run_caller(entry, spec, keys):
    """One way in run to the last key. `statement_keys` are the keys read while the statement (`DS:7CC4`) is on the screen."""
    w = STATES.world(**spec)
    ds, regions = STATES.memory(ORACLE, w)
    game = bytearray(regions['game'])
    game[3] = 2 if w['clubs_of'][2] else 1                  # the number of human managers, which the weekly pass goes through
    result = machine().run(entry, [], ds, {**regions, 'game': bytes(game)}, list(keys), max_steps=5_000_000)
    seen = []
    for shot in result['shots']:
        used = ORACLE.split(shot['screen'], shot['origin'])['screens'].values()
        if MODEL.STATEMENT in used:
            seen.append(shot['key'])
    word = lambda m: int.from_bytes(result['finance'][STATES.RECORD * (m - 1) + 2:STATES.RECORD * (m - 1) + 4], 'little')
    club = w['clubs_of'][w['manager']]
    return {'entry': entry, 'world': spec, 'keys': list(keys), 'statement_keys': seen,
            'work_before': {str(m): w['fields'][m].get('work', 0) for m in (1, 2)}, 'work_after': {str(m): word(m) for m in (1, 2)},
            'capacity': result['ds'][0xD9E5 + club] if club else None}


def callers():
    return {'task': 'T648', 'edition': '96', 'call_sites': call_sites(), 'cases': {name: run_caller(*case) for name, case in CALLER_CASES.items()}}


def callers_path():
    return sorted(HERE.glob('callers-r*.json'))[-1]


def caller_problems():
    record, fresh = json.loads(callers_path().read_text()), json.loads(json.dumps(callers()))
    out = [] if record == fresh else ['the callers record differs']
    return out + ([] if fresh['call_sites'] == list(CALLS) else ['the call sites differ'])


PROBLEMS = {'records': lambda: pin_problems() + differences(latest(), draw()) + caller_problems(),
            'leak': lambda: leak_problems(latest()),
            'model': comparison_problems,
            'numbers': number_problems}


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
    print('failed: ' + ', '.join(failed) if failed else 'T648 check: every part done, no problem')
    return 1 if failed else 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--part', choices=PARTS)
    parser.add_argument('--record', type=int)
    parser.add_argument('--record-callers', type=int)
    args = parser.parse_args()
    if args.record:
        path = HERE / f'screens-r{args.record:04d}.json'
        if path.exists():
            raise SystemExit(f'{path} exists: a record is never overwritten')
        path.write_text(text(draw()))
        print(path)
        return 0
    if args.record_callers:
        path = HERE / f'callers-r{args.record_callers:04d}.json'
        if path.exists():
            raise SystemExit(f'{path} exists: a record is never overwritten')
        made = callers()
        cases_ = ',\n'.join(f'{json.dumps(n)}:{json.dumps(c, separators=(",", ":"))}' for n, c in made['cases'].items())
        path.write_text(json.dumps({k: made[k] for k in ('task', 'edition', 'call_sites')})[:-1] + ', "cases": {\n' + cases_ + '\n}}\n')
        print(path)
        return 0
    if args.part:
        return part(args.part)
    return side_by_side()


if __name__ == '__main__':
    raise SystemExit(main())
