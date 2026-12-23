#!/usr/bin/env python3
"""T644 (F639): make the tactics screen and the screens around it again from the listings, compare them with the records,
and compare the model of the keys with the machine code.

    python3 runs/T644/check.py --check           both, the independent parts side by side (about a minute)
    python3 runs/T644/check.py --record N [SCREEN ...]   write <screen>-r000N.json (append-only)

The capture lock is not needed: the listing's code runs in Unicorn, no emulator of the original.
"""
import argparse
import hashlib
import importlib.util
import json
import random
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't644_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
_MACHINE = []
CACHE = {}


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def run(m, routine, words, near, world, keys, printer=0x90, write_fails=False, patches=()):
    ds, regions = STATES.world(ORACLE, **world)
    m.printer, m.write_fails = printer, write_fails
    return m.run(routine, words, ds, regions, list(keys), patches=patches, near=near)


# ---------------------------------------------------------------- the records

def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def draw(screen, states=None, patches=()):
    """The record of one screen: one entry for each key read."""
    # changed bytes go in a machine of their own: the emulator keeps its translation of code it has already run
    m = ORACLE.Machine() if patches else machine()
    routine, words, near, table = STATES.SCREENS[screen]
    out, used = [], set()
    for name in states or table:
        args, keys = table[name]
        world = {k: v for k, v in args.items() if k not in STATES.MACHINE_INPUTS}
        extra = {k: v for k, v in args.items() if k in STATES.MACHINE_INPUTS}
        result = run(m, routine, words, near, world, keys, patches=patches, **extra)
        shots = result['shots']
        for at, shot in enumerate(shots):
            entry = {'name': name, 'capture': at, 'inputs': {'world': world, 'keys_before': keys[:at], **extra},
                     'cursor_before': shot['cursor'], 'key': shot['key'],
                     'cursor_after': shots[at + 1]['cursor'] if at + 1 < len(shots) else None,
                     'tactics_entered': [list(e) for e in m.entries if e[0] <= at]}
            if screen == 'print':
                entry['sent_to_printer'] = shot['printed'] > 0
            if at + 1 == len(shots):
                entry['ends'] = {'returned': result['returned'], 'keys_left': len(m.keys)}
            entry.update(ORACLE.split(shot['screen'], shot['origin']))
            used.update(entry['screens'].values())
            out.append(entry)
    return {'task': 'T644', 'edition': '96', 'screen': screen, 'routine': routine,
            'stored_screens': [stored_screen(at) for at in sorted(used)], 'states': out}


def text(record):
    """The record as compact JSON, one capture a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    lines = ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states'])
    return json.dumps(head)[:-1] + ', "states": [\n' + lines + '\n]}\n'


def latest(screen):
    return json.loads(sorted(HERE.glob(f'{screen}-r*.json'))[-1].read_text())


def captures(record, state):
    return [s for s in record['states'] if s['name'] == state]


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
    a = {(s['name'], s['capture']): s for s in record['states']}
    b = {(s['name'], s['capture']): s for s in fresh['states']}
    for key in sorted(set(a) | set(b)):
        if key not in a or key not in b:
            out.append(f'{key}: only on one side')
            continue
        for field in sorted(set(a[key]) | set(b[key])):
            if a[key].get(field) != b[key].get(field):
                out.append(f'{key}: {field} differs')
    return out


def altered_stored_screens(blocks):
    """Patches that change every character byte of these stored screens (to another printable character)."""
    ds = ORACLE.LISTING.data_bytes(0, 0x10000)
    patches = []
    for block in sorted(blocks):
        for at in ORACLE.walk_block(ds, block)[1]:
            patches.append((ORACLE.DS_SEG * 16 + at, bytes([0x7E if ds[at] != 0x7E else 0x7D])))
    return patches


def leaks(screen):
    """The recorded cells that change when the stored screens' characters are changed: they came from a stored screen
    after all. None is allowed (rule 14)."""
    record = latest(screen)
    m = machine()
    m.decoded = set()
    draw(screen)                        # every stored screen the states decode, whether or not a cell of it is left
    blocks = m.decoded | {s['ds'] for s in record['stored_screens']}
    fresh = draw(screen, patches=altered_stored_screens(blocks))
    after = {(s['name'], s['capture']): {(c[0], c[1]): c[2] for c in s['cells']} for s in fresh['states']}
    out = []
    for state in record['states']:
        key = (state['name'], state['capture'])
        for row, column, code, _ in state['cells']:
            if code is not None and after.get(key, {}).get((row, column), code) != code:
                out.append((key, row, column))
    return out


def record_problems(screens=None):
    out = []
    for screen in screens or STATES.SCREENS:
        out += [f'{screen}: {x}' for x in differences(latest(screen), draw(screen))]
    return out


def leak_problems(screens=None):
    out = []
    for screen in screens or STATES.SCREENS:
        out += [f'{screen}: a stored screen\'s cell is written out: {x}' for x in leaks(screen)[:5]]
    return out


# ---------------------------------------------------------------- the model of the keys against the machine code

CODES = [c for c in range(256) if c != 0xCD]           # the screen print's key has cases of its own


def key_cases(rows=range(1, 9)):
    """Every key code but the screen print's on every row, each from a tactics byte of its own, and Return on each row
    from four more bytes."""
    out = []
    for row in rows:
        out += [('key', row, (37 * row + 11 * code) & 0xFF, code) for code in CODES]
        out += [('key', row, byte, 2) for byte in (0x00, 0xFF, 0x5A, 0xA5)]
    return out


def walk_cases():
    """Random runs of keys in one visit, ended by Esc."""
    rng = random.Random(644)
    pool = [2] * 6 + list(range(5, 13)) + [0, 13, 32, ord('T'), 0xCF, 0xD2]
    return [('walk', rng.randint(1, 8), rng.randrange(256), tuple(rng.choice(pool) for _ in range(40)) + (1,))
            for _ in range(8)]


# the team screen starts on its third item; up to the first item, down to the fourth
_UP, _DOWN, _LEFT, _RIGHT, _RET, _ESC, _T, _t = 5, 6, 7, 8, 2, 1, ord('T'), ord('t')
# codes that open nothing from the fourth item: letters, function keys, and codes that differ from `T` or `t` by a bit
QUIET = (0, 3, 4, 0x14, 0x34, 0x44, 0x50, ord('U'), ord('S'), 0x5C, ord('d'), ord('s'), ord('u'), 0x94, 0xC9, 0xCC,
         0xCE, 0xD1, 0xD4, 0xF4, 0xFF)
TEAM_KEYS = {
    'round the top': (_UP, _UP, _UP, _RET, _ESC),
    'every other key': (_DOWN, _T, 0x30, _T, _ESC, _RET, _T, _ESC) + QUIET,
    'the items': (_T, _ESC, _DOWN, _RET, _ESC, _DOWN, _RET, _T, _ESC, _DOWN, _DOWN, _DOWN, _RET, _ESC, _t, _ESC,
                  _UP, _T, _ESC),
    'the other side': (_UP, _UP, _RET, _T, _ESC, _DOWN, _DOWN, _DOWN, _RET, _ESC, _LEFT, _LEFT, _LEFT, _RET, _t, _ESC,
                       _RIGHT, _LEFT, _RET, _t, _ESC),
}
# on the main menu: `T` and `t`, the codes above (none moves its row or runs something else), `T` again
MENU_KEYS = (_T, _ESC, _t, _T, _ESC) + QUIET + (_T,)


def team_cases():
    out = [('team', 1, 0, False, 'every other key')]
    for playing, over in ((0, 0), (1, 0), (1, 1)):
        for human in (False, True):
            out += [('team', playing, over, human, name) for name in ('the items', 'the other side', 'round the top')]
    return out


def view_cases():
    """The main screen's view before the tactics screen is opened and left."""
    return [('view', view) for view in (1, 2, 3)]


def menu_cases():
    return [('menu', club) for club in (STATES.HUMAN, 0)]


ANSWERED = (ord('y'), ord('N'), ord('n'), 1, 0, 2, 13, 32, ord('M'), ord('O'), ord('X'), ord('Z'), ord('z'), 0xD9)


def print_cases():
    """The printer's status over its four tested bits, with and without the others; the answers; a failing write."""
    status = [sum(bit for i, bit in enumerate((0x80, 0x40, 0x20, 0x08)) if n >> i & 1) | rest
              for n in range(16) for rest in (0x00, 0x17)]
    out = [('print', s, ord('Y'), False) for s in status]
    # the set of keys the question takes is read whole; the answers run are its five and others beside them
    out.append(('answers',))
    out += [('print', 0x90, answer, False) for answer in ANSWERED]
    out += [('print', 0x90, ord('Y'), True), ('print', 0x90, ord('N'), True)]
    return out


def highlighted(shot):
    """The screen rows of the tactics lines (16 to 23) whose 33 cells from column 22 were painted 70h."""
    return [row for row in range(16, 24)
            if all(shot['origin'][160 * (row - 1) + 2 * c + 1] == 'P' and shot['screen'][160 * (row - 1) + 2 * c + 1] == 0x70
                   for c in range(21, 54))]


def tactic_texts(shot):
    """The printed text of each tactics line, columns 38 to 53."""
    out = []
    for row in range(16, 24):
        at = 160 * (row - 1)
        out.append(''.join(chr(shot['screen'][at + 2 * c]) if shot['origin'][at + 2 * c] == 'P' else ' '
                           for c in range(37, 53)).strip())
    return tuple(out)


def seen(shot):
    lines = highlighted(shot)
    return (shot['cursor']['row'], shot['cursor']['tactics'][0], lines[0] if len(lines) == 1 else lines,
            tactic_texts(shot))


def messages(result):
    """What row 25 says after the screen print's key, one message for each key it takes."""
    out = []
    for shot in result['shots'][1:]:
        line = shot['screen'][24 * 160::2].decode('cp437')
        line = ''.join(c for c in line if ' ' <= c <= '~').strip()
        if not line:
            break
        out.append(line.removesuffix(' : hit any key'))
    return out


def observe_keys(cases):
    """Fill the cache for the key cases, in one visit of the screen for each group of 64 keys."""
    wanted = [c for c in cases if c[0] == 'key' and c not in CACHE]
    m = machine()
    plain = [c for c in wanted if c[3] != 1]
    for start in range(0, len(plain), 64):
        group = plain[start:start + 64]
        keys = [(row, byte, code) for _, row, byte, code in group] + [1]
        result = run(m, '0AB9:966F', [STATES.HUMAN], False, {}, keys)
        shots = result['shots']
        assert result['returned'] and len(shots) == len(keys)
        for i, case in enumerate(group):
            CACHE[case] = (False,) + seen(shots[i + 1])
    for case in wanted:
        if case[3] == 1:
            result = run(m, '0AB9:966F', [STATES.HUMAN], False, {}, [(case[1], case[2], 1)])
            after = m.cursor(m.uc)
            CACHE[case] = (result['returned'], after['row'], after['tactics'][0])


def observe(case):
    """What the machine code shows for one case (cached: the model is not asked)."""
    if case in CACHE:
        return CACHE[case]
    m = machine()
    kind = case[0]
    if kind == 'answers':
        ds = ORACLE.LISTING.data_bytes(0, 0x10000)
        return tuple(c for c in range(256) if ds[0xA2CA + c // 8] >> (c % 8) & 1)
    if kind == 'view':
        result = run(m, '0006:1B52', [], False, {'view': case[1]}, (_T, _ESC, _DOWN))
        out = tuple(shot['cursor']['view'] for shot in result['shots'])
        CACHE[case] = out
        return out
    if kind == 'key':
        observe_keys([case])
        return CACHE[case]
    if kind == 'walk':
        _, row, byte, keys = case
        result = run(m, '0AB9:966F', [STATES.HUMAN], False, {'row': row, 'byte': byte}, keys)
        out = (result['returned'], len(m.keys), tuple(seen(s) for s in result['shots']))
    elif kind == 'team':
        _, playing, over, human, name = case
        world = {'playing': playing, 'match': playing, 'over': over, 'rival_human': human}
        keys = TEAM_KEYS[name]
        result = run(m, '0AB9:D5D6', [playing], True, world, keys)
        out = ([tuple(e) for e in m.entries], len(m.keys))
    elif kind == 'menu':
        result = run(m, '0006:1B52', [], False, {'club': case[1]}, MENU_KEYS)
        assert len(result['shots']) == len(MENU_KEYS) + 1
        out = [tuple(e) for e in m.entries]
    else:
        _, status, answer, fails = case
        result = run(m, '0AB9:966F', [STATES.HUMAN], False, {}, [0xCD, answer, 1, 1, 1], printer=status,
                     write_fails=fails)
        said = messages(result)
        out = (said, m.printed > 0, result['returned'], len(m.keys))
    CACHE[case] = out
    return out


def rule(case, model):
    """What the model says the machine code shows for one case."""
    kind = case[0]
    if kind == 'answers':
        return tuple(sorted(model.ANSWERS))
    if kind == 'view':
        return (case[1], model.VIEW_AFTER, model.VIEW_AFTER, model.VIEW_AFTER)
    if kind == 'key':
        _, row, byte, code = case
        row, byte, done = model.key(row, byte, code)
        if code == 1:
            return (done, row, byte)
        return (done, row, byte, *model.shown(row, byte))
    if kind == 'walk':
        _, row, byte, keys = case
        out = [(row, byte, *model.shown(row, byte))]
        done, used = False, 0
        for code in keys:
            row, byte, done = model.key(row, byte, code)
            used += 1
            if done:
                break
            out.append((row, byte, *model.shown(row, byte)))
        return (done, len(keys) - used, tuple(out))
    if kind == 'team':
        _, playing, over, human, name = case
        return model.opened_by_team(TEAM_KEYS[name], playing, (True, human), (STATES.HUMAN, STATES.OTHER))
    if kind == 'menu':
        return model.opened_by_menu(MENU_KEYS, case[1])
    _, status, answer, fails = case
    said, sent = model.screen_print(status, (answer, 1, 1, 1), fails)
    # of the five keys: the print's, one for each message, and the Esc that then ends the screen
    return (said, sent, True, 5 - 1 - len(said) - 1)


def comparison_problems(model=None, cases=None):
    model = model or MODEL
    cases = key_cases() + walk_cases() + team_cases() + menu_cases() + view_cases() + print_cases() if cases is None else cases
    observe_keys(cases)
    problems = []
    for case in cases:
        want = observe(case)
        try:
            got = rule(case, model)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{case[:3]}: the model fails with {e!r}')
        else:
            if got != want:
                problems.append(f'{case[:3]}: the machine code gives {str(want)[:200]}, the model {str(got)[:200]}')
        if len(problems) >= 5:
            break
    return problems


def problems():
    return comparison_problems() + record_problems() + leak_problems()


# ---------------------------------------------------------------- the parts of `--check`, run side by side

PART_JOBS = 4
MODEL_PARTS = {'keys-low': lambda: key_cases(range(1, 5)), 'keys-high': lambda: key_cases(range(5, 9)),
               'callers': lambda: walk_cases() + team_cases() + menu_cases() + view_cases() + print_cases()}


def parts():
    return [f'model:{name}' for name in MODEL_PARTS] + ['leaks', 'records']


def part_problems(part):
    if part.startswith('model:'):
        return comparison_problems(cases=MODEL_PARTS[part[6:]]())
    return record_problems() if part == 'records' else leak_problems()


def run_part(part, script):
    """One part in a process of its own; a part that does not end with its own `done` line is a problem too."""
    got = subprocess.run([sys.executable, '-B', str(script), '--part', part], capture_output=True, text=True)
    lines = got.stdout.splitlines()
    if got.returncode == 0 and lines == [f'done {part}']:
        return []
    found = [line for line in lines if line != f'done {part}']
    return found or [f'{part}: the part did not finish (exit {got.returncode}): {got.stderr.strip()[-300:]}']


def side_by_side(script=None):
    with ThreadPoolExecutor(PART_JOBS) as pool:
        return [line for lines in pool.map(lambda part: run_part(part, script or HERE / 'check.py'), parts())
                for line in lines]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', type=int)
    parser.add_argument('--part')
    parser.add_argument('screens', nargs='*')
    args = parser.parse_args()
    if args.record:
        for screen in args.screens or STATES.SCREENS:
            path = HERE / f'{screen}-r{args.record:04d}.json'
            if not path.exists():
                with open(path, 'x') as out:
                    out.write(text(draw(screen)))
                print(path.name, path.stat().st_size)
        return 0
    if args.part:
        found = part_problems(args.part)
        for line in found:
            print(line)
        print('done', args.part)
        return 1 if found else 0
    found = side_by_side()
    for line in found[:30]:
        print(line)
    print('T644 check:', 'FAILED' if found else 'ok')
    return 1 if found else 0


if __name__ == '__main__':
    raise SystemExit(main())
