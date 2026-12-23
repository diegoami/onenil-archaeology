#!/usr/bin/env python3
"""T651 (F646): make the new game's screens again from the listings and compare them with the records.

    python3 -B runs/T651/check.py --check        every part, side by side (the parts: records, leak, model)
    python3 -B runs/T651/check.py --part NAME    one part
    python3 -B runs/T651/check.py --record N     write screens-r000N.json (append-only)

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
    spec = importlib.util.spec_from_file_location(f't651_{name}', HERE / f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


ORACLE, STATES, MODEL = _load('oracle'), _load('states'), _load('model')
PARTS = ('records', 'leak', 'model')
_MACHINE, CACHE, KEPT = [], {}, {}
# routine -> (the first byte after it, in its own segment): the bytes are pinned by digest in `pins.json`
PINS = {
    '1B55:05D8': 0x0730, '1B55:0BA1': 0x0C3A, '232A:0FD7': 0x1188, '232A:0F8B': 0x0FB6, '232A:0EC4': 0x0F16,
    '0006:07A1': 0x0A9F, '0006:0645': 0x0685, '0006:0685': 0x075D, '0006:0149': 0x01A2, '01EF:49EE': 0x4A8F,
    '1B55:345A': 0x34B1, '1B55:1C99': 0x1D73, '1B55:1BB2': 0x1BFB, '1B55:1BFB': 0x1C99, '0006:0AA0': 0x0B57,
    '0006:0B57': 0x0C18,
}


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def routine_bytes(where):
    seg, off = (int(part, 16) for part in where.split(':'))
    code = ORACLE.image()
    return bytes(code.get(seg * 16 + k, 0x100) & 0xFF for k in range(off, PINS[where]))


def pins():
    return {w: hashlib.sha256(routine_bytes(w)).hexdigest() for w in PINS}


def pin_problems():
    kept = json.loads((HERE / 'pins.json').read_text())
    return [f'the bytes of {w} differ' for w, digest in pins().items() if kept.get(w) != digest]


def stored_screen(at):
    """The stored screen at DS:`at` by digests only: of its bytes in the data segment and of the cells it decodes to."""
    ds = ORACLE.data()
    length, _, cells = ORACLE.walk_block(ds, at)
    body = b''.join(c.to_bytes(2, 'little') + bytes([code, attribute]) for c, code, attribute in cells)
    return {'ds': at, 'length': length, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + length])).hexdigest(),
            'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def cursor_of(shot):
    """The cursor of the screen the machine waits on."""
    c, on = shot['cursor'], shot['on']
    if on == 'season list':
        return c['season']
    if on == 'players':
        return c['players']
    if on == 'club browser':
        return c['browser'] + [c['view'], c['win']]
    if on == 'nationality':
        return c['list']
    return None


def game_of(state):
    """What the game holds of the new game's choices."""
    return {'league': state['nation'], 'humans': state['humans'], 'clubs': state['clubs'],
            'nationalities': state['nationalities'], 'manager': state['manager'], 'win': state['win']}


def draw(patches=(), screens=None):
    """The record: every screen each named state takes from its first recorded one, and the screens drawn while the
    files are looked for. A grid that comes again is written once (`grids`)."""
    m = ORACLE.Machine() if patches else machine()     # changed bytes go in a machine of their own
    states, grids, index, used = [], [], {}, set()
    for screen, named in STATES.SCREENS.items():
        if screens and screen not in screens:
            continue
        for name, (folder, before, keys) in named.items():
            result = m.start(STATES.folder(folder), before + keys, patches)
            taken, waits = [], 0
            for shot in result['shots']:
                found = shot['kind'] == 'find'
                recorded = found if screen == 'season' and found else not found and waits >= len(before)
                waits += not found
                if not recorded:
                    continue
                grid = ORACLE.split(shot['screen'], shot['origin'])
                body = json.dumps(grid, sort_keys=True)
                if body not in index:
                    index[body] = len(grids)
                    grids.append(grid)
                    used.update(grid['screens'].values())
                taken.append({'on': shot['on'], 'kind': shot['kind'], 'cursor': cursor_of(shot), 'key': shot['key'],
                              'grid': index[body]})
            states.append({'screen': screen, 'name': name, 'folder': folder, 'before': before, 'keys': keys,
                           'captures': taken, 'ended': result['ended'], 'keys_left': result['keys_left'],
                           'opened': result['opened'], 'game': game_of(result['state'])})
    return {'task': 'T651', 'edition': '96', 'folders': {n: [list(f) for f in v] for n, v in STATES.FOLDERS.items()},
            'stored_screens': [stored_screen(at) for at in sorted(used)], 'grids': grids, 'states': states}


def text(record):
    """The record as compact JSON, one grid and one state a line."""
    head = {k: v for k, v in record.items() if k not in ('grids', 'states')}
    lines = lambda items: ',\n'.join(json.dumps(s, separators=(',', ':')) for s in items)
    return (json.dumps(head)[:-1] + ', "grids": [\n' + lines(record['grids']) + '\n], "states": [\n'
            + lines(record['states']) + '\n]}\n')


def latest_path():
    return sorted(HERE.glob('screens-r*.json'))[-1]


def latest():
    return json.loads(latest_path().read_text())


def state_of(record, screen, name):
    return next(s for s in record['states'] if (s['screen'], s['name']) == (screen, name))


def captures(record, screen, name):
    """The captures of a named state, each with its grid."""
    return [{**c, **record['grids'][c['grid']]} for c in state_of(record, screen, name)['captures']]


def printed_text(capture, row):
    """The printed characters of one row of a capture, a blank where nothing was printed."""
    line = [' '] * 80
    for r, column, code, _ in capture['cells']:
        if r == row and code is not None:
            line[column - 1] = bytes([code or 32]).decode('cp437')
    return ''.join(line)


def differences(record, fresh):
    """What in `record` the fresh drawing does not give."""
    out = []
    fresh = json.loads(json.dumps(fresh))
    for field in ('folders', 'stored_screens'):
        if record[field] != fresh[field]:
            out.append(f'the {field} differ')
    a = {(s['screen'], s['name']): s for s in record['states']}
    b = {(s['screen'], s['name']): s for s in fresh['states']}
    out += [f'{key}: only in one of the two' for key in sorted(a.keys() ^ b.keys())]
    for key in sorted(a.keys() & b.keys()):
        out += [f'{key}: {f} differs' for f in sorted(a[key].keys() | b[key].keys())
                if f != 'captures' and a[key].get(f) != b[key].get(f)]
        old, new = captures(record, *key), captures(fresh, *key)
        if len(old) != len(new):
            out.append(f'{key}: {len(old)} captures, not {len(new)}')
        for k, (x, y) in enumerate(zip(old, new)):
            out += [f'{key} capture {k}: {f} differs' for f in sorted(x.keys() | y.keys())
                    if f != 'grid' and x.get(f) != y.get(f)]
    return out


def leak_problems(record):
    """Every character of every stored screen changed, the screens drawn again: no recorded character may change."""
    ds = ORACLE.data()
    patches = []
    for stored in record['stored_screens']:
        _, places, _ = ORACLE.walk_block(ds, stored['ds'])
        patches += [(ORACLE.DS + p, bytes([ds[p] % 0xFD + 1])) for p in places]
    fresh = json.loads(json.dumps(draw(patches=patches)))
    out = []
    for state in record['states']:
        key = (state['screen'], state['name'])
        old, new = captures(record, *key), captures(fresh, *key)
        if len(old) != len(new):
            out.append(f'{key}: the changed stored screens change the captures')
        for k, (x, y) in enumerate(zip(old, new)):
            out += [f'{key} capture {k}: {f} follows a stored screen\'s characters' for f in ('mask', 'cells')
                    if x[f] != y[f]]
    return out


# ---- the model against the machine code ----------------------------------------------------------------------------
def names_of_countries():
    ds = ORACLE.data()
    return [bytes(ds[at + 1:at + 1 + ds[at]]).decode('cp437') for at in (0x9A2C + 16 * k for k in range(129))]


NAMES = names_of_countries()
FOLDER = 'four'
# the keys before each screen's first wait, and the folder
SCREEN_PREFIX = {'players': STATES.TO_PLAYERS, 'browser': STATES.TO_BROWSER, 'second': STATES.SECOND,
                 'nation': STATES.TO_NAME}


def kept(screen, files=None):
    """The machine kept at a screen's first wait (for `nation`: at the manager's name before the list)."""
    key = (screen, repr(files))
    if key not in KEPT:
        m = machine()
        folder = files if files is not None else STATES.folder(FOLDER)
        before = SCREEN_PREFIX.get(screen, STATES.OPENING)
        result = m.start(folder, before)
        assert result['ended'] == 'waiting', (screen, result['ended'])
        KEPT[key] = m.snapshot()
    return KEPT[key]


def observe(case):
    """What the machine code does in a case: every wait (where, cursor, screen), how the run ends and what it holds."""
    key = repr(case)
    if key not in CACHE:
        screen, setup, keys = case
        m = machine()
        if screen == 'season':
            files = {f'MADE{k:02d}.DAT': STATES.league(c, y) for k, (c, y) in enumerate(setup)}
            result = m.resume(kept('season', files), keys)
        elif screen == 'nation':
            snapshot = kept('nation')
            m.uc.mem_write(0, snapshot['memory'])
            m.uc.mem_write(ORACLE.DS + 0xDCD8, bytes([setup]))
            changed = dict(snapshot, memory=bytes(m.uc.mem_read(0, 0x100000)))
            result = m.resume(changed, [STATES.RETURN] + keys)
            result['shots'] = result['shots'][1:]           # the manager's name, before the list
        else:
            result = m.resume(kept(screen), keys)
        shots = [(s['on'], cursor_of(s), s['screen']) for s in result['shots'] if s['kind'] == 'wait']
        CACHE[key] = (result['ended'], shots, game_of(result['state']))
    return CACHE[key]


# ---- the cases
CURSOR_KEYS = (5, 6, 7, 8, 9, 10, 11, 12)
ALPHABET = CURSOR_KEYS + (1, 3, 4, 13, 14, 15, 32, ord('x'), ord('s'), ord('S'), ord('M'), ord('y'), 0xD2, 0xCB, 0xCF)


def _keys(rng, alphabet, length):
    return [rng.choice(alphabet) for _ in range(length)]


def cases():
    rng = random.Random(651)
    out = []
    moves = CURSOR_KEYS + (6, 6, 6, 5)
    # the season list: files from 2 to 30; keys weighted to the moves, then maybe Return
    countries = (9, 16, 25, 1, 128)
    for n in (2, 8, 9, 10, 11, 18, 19, 30):
        files = [(rng.choice(countries), rng.choice((1994, 1995, 2000, 2001, 2100))) for _ in range(n)]
        out.append(('season', files, [6] * (n + 1) + [5] * (n + 1) + [2]))
        out.append(('season', files, [12, 12, 12, 12, 11, 11, 11, 11, 10, 12, 11, 9, 1, 7, 8, 32, 2]))
        out.append(('season', files, _keys(rng, moves + (1, 4, 13), 14)))
    out.append(('season', [(9, 1994), (16, 1995)], [2]))
    out.append(('season', [(9, 1994)] * 40, [10, 6, 2]))
    # the number of players
    for key in ALPHABET:
        out.append(('players', None, [key, 8, key]))
    for _ in range(8):
        out.append(('players', None, _keys(rng, CURSOR_KEYS + (4, 13, 32), 8) + [rng.choice((1, 2))]))
    # the club browser: every key once from the start and after a move, the edges, random walks, the ways out
    for key in ALPHABET:
        if key not in (1, 32):
            out.append(('browser', None, [key, 6, key]))
    out.append(('browser', None, [5, 5, 6, 6, 12, 6, 11, 5]))
    out.append(('browser', None, [8] * 6 + [7] * 7 + [10, 8, 9, 7]))
    out.append(('browser', None, [4, 13, 4, 13, 13, 6, 4]))
    for _ in range(14):
        out.append(('browser', None, _keys(rng, CURSOR_KEYS + CURSOR_KEYS + (4, 13, 3, ord('x')), 10)
                    + [rng.choice((1, 2))]))
    out.append(('browser', None, [6, 32, 1, 6, 32, 2, 5]))
    out.append(('browser', None, [10, 12, 2]))
    out.append(('second', None, [2, 1, 6, 6, 5]))
    out.append(('second', None, [6, 5, 2, ord('n'), 6, 2]))
    out.append(('second', None, [8, 6, 2]))
    out.append(('second', None, [13, 4, 2, 32, 1]))
    # the nationality list: the league's country as given, then keys
    for default in (0, 1, 8, 9, 15, 16, 17, 25, 32, 33, 97, 112, 113, 114, 128):
        out.append(('nation', default, [rng.choice(CURSOR_KEYS) for _ in range(3)] + [2]))
    for default in (1, 16, 113, 128):
        out.append(('nation', default, [5, 7, 11, 9, 5, 7, 11, 6] + [2]))
        out.append(('nation', default, [6, 8, 12, 10, 6, 8, 12, 5] + [2]))
    out.append(('nation', 9, [6] * 9 + [5] * 9 + [1, 3, 4, 13, 32, ord('e'), 2]))
    out.append(('nation', 9, [12] * 8 + [6] * 17 + [11] * 9 + [2]))
    for _ in range(8):
        out.append(('nation', rng.randrange(1, 129), _keys(rng, CURSOR_KEYS + (1, 4, 13), 12) + [2]))
    return out


# ---- the comparison
AREAS = {'season': (range(15, 24), range(27, 45)), 'players': (range(21, 22), range(30, 51)),
         'browser': (range(5, 21), range(2, 19)), 'nation': (range(4, 20), range(57, 74))}


def cell_problems(screen, cells, area):
    """The predicted cells against the screen's bytes, and no bar (70h) the rule does not put."""
    out = []
    for (row, column), (code, attribute) in cells.items():
        at = 160 * (row - 1) + 2 * (column - 1)
        if code is not None and screen[at] != code:
            out.append(f'cell {row},{column} holds {screen[at]:02X}, not {code:02X}')
        if attribute is not None and screen[at + 1] != attribute:
            out.append(f'cell {row},{column} has {screen[at + 1]:02X}, not {attribute:02X}')
    rows, columns = area
    for row in rows:
        for column in columns:
            if screen[160 * (row - 1) + 2 * column - 1] == 0x70 and cells.get((row, column), (None, None))[1] != 0x70:
                out.append(f'a bar at {row},{column} the rule does not put')
    return out


def divisions_of_the_league():
    """The division of a page's first club: the game sets the clubs' byte 37h from their place (`3CDA`)."""
    m = machine()
    snapshot = kept('browser')
    base = ORACLE.SEGS[0xD7C2] * 16
    return {page: snapshot['memory'][base + 62 * (page - 1) + 0x37] for page in range(1, 81, 16)}


def walk(model, case, seen, division):
    """Follow a case by the model's rules beside what the machine did."""
    screen, setup, keys = case
    ended, shots, game = seen
    clubs = STATES.CLUBS
    out = []

    def check(k, on, cursor, cells=None, area=None):
        if k >= len(shots):
            out.append(f'wait {k}: the machine took no screen')
            return False
        got_on, got_cursor, shot = shots[k]
        if got_on != on or (cursor is not None and got_cursor != list(cursor)):
            out.append(f'wait {k}: the machine {got_on} {got_cursor}, the model {on} {cursor}')
            return False
        if cells is not None:
            out.extend(f'wait {k}: {line}' for line in cell_problems(shot, cells, area)[:3])
        return not out

    k = 0
    if screen == 'season':
        n = min(len(setup), 40)
        cursor = model.SEASON_START
        for k in range(len(keys) + 1):
            if not check(k, 'season list', cursor, model.season_cells(cursor, setup[:n], NAMES), AREAS['season']):
                return out
            if k == len(keys):
                return out
            cursor, chosen = model.season_key(cursor, keys[k], n)
            if chosen is not None:
                if game['league'] != list(setup[chosen - 1]):
                    out.append(f'the file chosen is {game["league"]}, not {setup[chosen - 1]}')
                return out
    elif screen == 'players':
        cursor = model.PLAYERS_START
        for k in range(len(keys) + 1):
            if not check(k, 'players', None, model.players_cells(cursor), AREAS['players']):
                return out
            if shots[k][1] != cursor:
                return out + [f'wait {k}: the choice is {shots[k][1]}, not {cursor}']
            if k == len(keys):
                return out
            cursor, opens = model.players_key(cursor, keys[k])
            if opens == 'exit':
                return out if ended == 'halt' else out + ['the program does not end']
            if opens is not None:
                if game['humans'] != opens:
                    out.append(f'the game holds {game["humans"]} managers, not {opens}')
                check(k + 1, 'club browser', model.browser_start())
                return out
    elif screen in ('browser', 'second'):
        manager = 1 if screen == 'browser' else 2
        other = 17 if screen == 'second' else 0
        state = model.browser_start()
        k, position = 0, 0
        while True:
            cells = model.browser_cells(state, clubs, lambda page: division[page], STATES.DIVISIONS, manager)
            if not check(k, 'club browser', state, cells, AREAS['browser']):
                return out
            if position == len(keys):
                return out
            state, opens = model.browser_key(state, keys[position], manager, other)
            position += 1
            k += 1
            if opens == 'exit':
                return out if ended == 'halt' else out + ['the program does not end']
            if opens in ('squad', 'taken'):
                if not check(k, 'squad' if opens == 'squad' else 'message', None) or position == len(keys):
                    return out
                position += 1                               # Escape or Return leaves the squad, any key the message
                k += 1
            elif opens is not None:
                if not check(k, 'manager name', None):
                    return out
                if game['clubs'][manager - 1] != opens[1]:
                    out.append(f'the club is {game["clubs"]}, not {opens[1]}')
                return out
    else:
        cursor = model.nation_start(setup)
        for k in range(len(keys) + 1):
            if not check(k, 'nationality', cursor, model.nation_cells(cursor, NAMES), AREAS['nation']):
                return out
            lit = tuple(shots[k][2][160 * 20 + 2 * column - 1] == 0x0E for column in (58, 59))
            if lit != model.nation_arrows(cursor):
                return out + [f'wait {k}: the arrows are lit {lit}']
            if k == len(keys):
                return out
            cursor, opens = model.nation_key(cursor, keys[k])
            if opens is not None:
                if game['nationalities'][0] != opens[1]:
                    out.append(f'the nationality is {game["nationalities"][0]}, not {opens[1]}')
                return out
    return out


def comparison_problems(model=MODEL, only=None):
    out = []
    division = divisions_of_the_league()
    for case in only or cases():
        seen = observe(case)
        try:
            said = walk(model, case, seen, division)
        except Exception as error:                          # a wrong rule may fail instead of answering
            said = [repr(error)]
        if said:
            out.append(f'{case}: {said[:3]}')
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
    print('failed: ' + ', '.join(failed) if failed else 'T651 check: every part done, no problem')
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
        (HERE / 'pins.json').write_text(json.dumps(pins(), indent=1) + '\n')
        path.write_text(text(draw()))
        print(path)
        return 0
    if args.part:
        return part(args.part)
    return side_by_side()


if __name__ == '__main__':
    raise SystemExit(main())
