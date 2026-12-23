#!/usr/bin/env python3
"""T628 (F623): the main menu `0006:1B52` and the season viewer `0006:14E2` by the current manager's club `DS:DCB9[m]`, run as machine code from the committed listings and compared with `model.py`; the
rows' own tests of the club; and the menus drawn by the original's printers over made-up records (`grids.py`).

    python3 runs/T628/check.py --check       the listing (digests, the cited instructions, the returns of the stubbed routines), the model against the machine code, what the drawn grids show, and the records
    python3 runs/T628/check.py --record      write menu-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODE = ROOT / 'static/1-0-exe/code'
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't628_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
STATES = _load('states')
GRIDS = _load('grids')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
GEN = _load('gen_pins')
RECORD = HERE / 'menu-r0001.json'
GRID_RECORD = HERE / 'grids-r0001.json'
PANEL_ONLY = ('0F95', '039D', '07C9', '0283', '0BD2', '00C1', '030C', '142B')      # calls of `1197`'s values: F224's
KEYS = [0, 1, 2, 3, 5, 6, 0x0D, 0x20, 0x30, 0x53, 0x54, 0x55, 0x73, 0x74, 0x75, 0x7A, 0xCF, 0xD0, 0xD2, 0xD3]
HELPERS = []
CACHE = {}


def read_listing(name):
    return (CODE / name).read_text()


# ---------------------------------------------------------------- the listing

def listing_problems(pins=None, cited=None, read=read_listing):
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = GEN.routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    lines = {}
    for name, address, text in (CITED if cited is None else cited):
        if name not in lines:
            lines[name] = dict(i for i in (GEN.instruction(l) for l in read(name).splitlines()) if i)
        if lines[name].get(address) != text:
            problems.append(f'{name} {address}: {lines[name].get(address)!r} is not {text!r}')
    return problems


def stub_problems(stubs=None):
    """Every stubbed routine returns as its stub does: the same bytes popped, near or far."""
    problems = []
    for name, (seg, off, pops, near, _, _) in (ORACLE.STUBS if stubs is None else stubs).items():
        body = GEN.find(f'{seg:04X}', f'{off:04X}')[1]
        rets = {i[1] for i in (GEN.instruction(l) for l in body) if i and re.match(r'retf?\b', i[1])}
        want = ('ret' if near else 'retf') + (f' {pops if pops < 10 else hex(pops)}' if pops else '')
        if rets != {want}:
            problems.append(f'{name}: the routine returns {sorted(rets)}, the stub {want}')
    return problems


# ---------------------------------------------------------------- the cases

def machine_run(*args, **kwargs):
    if not HELPERS:
        HELPERS.append(ORACLE.Machine())
    got = HELPERS[0].run(*args, **kwargs)
    if 'error' in got:
        raise RuntimeError(got['error'])
    return got


def inputs(spec):
    """The state of a case, the data segment and regions, and what the model reads of them."""
    s = STATES.state('case', **{k: v for k, v in spec.items() if k not in ('no_game', 'refused')})
    ds, regions = STATES.build(s)
    seen = dict(s, no_game=spec.get('no_game', 1), refused=spec.get('refused', 0),
                manager=int.from_bytes(regions['game'][3 + 2 * s['turn']:5 + 2 * s['turn']], 'little'), viewer_row=ds[0x29 + s['cursor']])
    return s, ds, regions, seen


def normal(calls):
    """The machine's calls as the model states them: without the values `1197` prints, the arguments of the file routines and the buffer of the clear."""
    out = []
    for call in calls:
        name = call[0]
        if name in PANEL_ONLY or name == '041B' and call[1] == 5:
            continue
        if name in ('1250', '7A5D'):
            call = (name,)
        elif name == '0098' and call[2].startswith(b'Cannot'):
            call = (name, call[1])
        elif name == '0507':
            call = call[:6]
        out.append(tuple(call))
    return out


def run_pass(spec):
    s, ds, regions, seen = inputs(spec)
    viewer = s['menu'] == 'viewer'
    answers = ([1] if s['club'] else []) + [seen['no_game']]
    got = machine_run(STATES.VIEWER_ENTRY if viewer else STATES.MENU_ENTRY, ds, regions, STATES.stack(), STATES.CALL_STUBS,
                      script={'menu': [(None, s['key'])], '40DF': answers, '0098': [0 if viewer else seen['refused']]})
    if viewer:
        return normal(got['calls'])
    return {'calls': normal(got['calls']), 'cursor': got['ds'][0x00E0], 'turn': got['game'][4]}


def run_gate(routine, club, level=1, viewer_flag=0, chosen=5):
    """A row's routine alone, with the current manager's club `club` whose record's league level is `level`."""
    s, ds, regions, _ = inputs({'club': club, 'week': 30})
    ds[0x02B5:0x02BD] = bytes(16 * k for k in range(8))          # (the word `3EE3` hands on: the division's number times 16)
    ds[0x8606] = viewer_flag
    if club:
        regions['clubs'][62 * club - 7] = level
    seg, off, far, pushed, pops = ORACLE.GATES[routine]
    stop = ORACLE.STOPS.get(routine)
    got = machine_run((seg, off, far, (chosen,) * pushed, pops), ds, regions, STATES.stack(), STATES.CALL_STUBS, stop=stop, first=stop is None,
                      script={'0098': [0]})
    last = got['calls'][-1] if got['calls'] else None
    if routine == '4743':
        return (last[1] - 1) // 16 + 1
    if routine == '3EE3':
        return last[2] // 16
    if routine == '1D7A':
        return (last[2] - 0xDCE6) // 16 + 1
    if routine == '0F98':
        return last[2] & 0xFF                  # `AD43` takes the mode as a byte
    return [c[0] for c in got['calls']][:1]          # the first thing it does


def machine(case):
    key = repr(case)
    if key not in CACHE:
        CACHE[key] = run_pass(case[1]) if case[0] in ('pass', 'viewer') else run_gate(*case[1:])
    return CACHE[key]


def rule(case, model):
    kind = case[0]
    if kind == 'pass':
        return model.one_pass(inputs(case[1])[3])
    if kind == 'viewer':
        return model.viewer(inputs(case[1])[3])
    if kind == 'first':
        return model.first_call(case[1], case[2])
    if kind == 'division':
        return model.division(case[2], case[3])
    _, _, club, _, viewer_flag, chosen = case
    return model.squad_mode(viewer_flag, club, chosen)


def random_cases(n=500):
    rng = random.Random(628)
    cases = []
    for _ in range(n):
        spec = {'club': rng.choice([0, 0, 5, 9, 12]), 'offer': rng.choice([0, 0, 9, 12]), 'turn': rng.choice([1, 2]), 'humans': rng.choice([1, 2]), 'cursor': rng.randrange(0, 20),
                'key': rng.choice(KEYS + [2] * 12), 'autosave': rng.choice([0, 1]), 'week': rng.randrange(0, 50), 'no_game': rng.choice([0, 1]), 'refused': rng.choice([0, 1, 0xFF])}
        cases.append(('pass', spec))
    for _ in range(60):
        cases.append(('viewer', {'menu': 'viewer', 'key': 1, 'club': rng.choice([0, 5, 9]), 'offer': rng.choice([0, 12]), 'turn': rng.choice([1, 2]), 'humans': rng.choice([1, 2]),
                                 'cursor': rng.randrange(1, 8), 'week': rng.randrange(0, 50)}))
    return cases


def boundary_cases():
    cases = []
    for key in range(256):                       # every key code, on the Players row, with and without a club
        for club in (0, 5):
            cases.append(('pass', {'key': key, 'club': club, 'cursor': 3}))
    for row in range(0, 20):                     # Return on every row
        for club in (0, 5):
            for turn, humans in ((1, 1), (1, 2), (2, 2)):
                cases.append(('pass', {'key': 2, 'club': club, 'cursor': row, 'turn': turn, 'humans': humans, 'week': 4}))
    for refused in (0, 1):
        for no_game in (0, 1):
            cases.append(('pass', {'key': 2, 'cursor': 4, 'no_game': no_game, 'refused': refused}))
    for autosave in (0, 1):
        cases.append(('pass', {'key': 2, 'cursor': 1, 'autosave': autosave}))
    cases += [('viewer', {'menu': 'viewer', 'key': 1, 'club': c, 'offer': o, 'cursor': 1}) for c in (0, 5) for o in (0, 12)]
    cases += [('first', r, c) for r in ('0EA4', '1569', '38EF') for c in (0, 5, 9, 12)]
    cases += [('division', r, c, level) for r in ('4743', '3EE3', '1D7A') for c in (0, 5, 12) for level in (0, 1, 2, 4)]
    cases += [('mode', '0F98', own, 1, flag, chosen) for own in (0, 5) for flag in (0, 1) for chosen in (5, 9)]
    return cases


def comparison_problems(model=MODEL, cases=None):
    """The model against the machine code."""
    cases = boundary_cases() + random_cases() if cases is None else cases
    problems = []
    for case in cases:
        want = machine(case)
        try:
            got = rule(case, model)
        except Exception as e:            # a model that fails is a problem found
            got = f'fails with {e!r}'
        if got != want:
            problems.append(f'{case}: the machine code gives {want}, the model {got}')
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- what the drawn grids show

def printed(grid, rows, cols):
    return [c for c in grid['cells'] if c[0] in rows and c[1] in cols]


def source(grid, row, col):
    """The DS address of the stored screen a cell comes from, or None."""
    return grid['screens'].get(grid['mask'][row - 1][col - 1])


def claim_problems(grids=None):
    """`grids` {state name: the grid of `grids.grid`}: what F623 says the drawing shows."""
    if grids is None:
        grids = {s['name']: GRIDS.grid(s) for s in STATES.GRID_STATES}
    names = [s['name'] for s in STATES.GRID_STATES]
    with_club, bare, offered = (grids[n] for n in names[:3])
    viewer_with, viewer_bare = grids[names[5]], grids[names[6]]
    problems = []

    def claim(ok, text):
        if not ok:
            problems.append(text)

    rows, left, middle, menu = range(1, 25), range(1, 20), range(20, 56), range(57, 81)
    claim({c[0] for c in printed(bare, rows, left)} == {5}, 'without a club the left panel prints more than the manager\'s name')
    claim({3, 7, 8, 9, 13, 15, 17, 18, 21, 22} <= {c[0] for c in printed(with_club, rows, left)}, 'with a club the left panel\'s values are missing')
    claim(printed(with_club, range(1, 25), menu) == printed(bare, range(1, 25), menu) and [l[56:] for l in with_club['mask']] == [l[56:] for l in bare['mask']], 'the menu column differs with the club')
    claim(all(source(with_club, 25, c) == 0x132E for c in range(1, 81)) and all(source(bare, 25, c) == 0x145E for c in range(1, 81)), 'the bottom line')
    claim(not printed(bare, rows, middle), 'without a club and without an offer the middle box prints something')
    claim({c[0] for c in printed(offered, rows, middle)} == {14} and [c[1] for c in printed(offered, rows, middle)] == list(range(29, 44)), 'the offering club is not the 15 cells at row 14, column 29')
    claim({source(bare, r, c) for r in rows for c in range(20, 56)} == {0x5066, 0x516E} and {source(offered, r, c) for r in rows for c in range(20, 56)} - {None} == {0x5066, 0x55D6},
          'the middle box without a club is not the two stored screens')
    claim({source(with_club, r, c) for r in range(1, 24) for c in (22, 55)} - {None} >= {0x23D8, 0x2522}, 'the club\'s view is not drawn over its two stored screens')
    claim(printed(viewer_with, range(1, 11), left) == printed(with_club, range(1, 11), left), 'the viewer\'s club box differs from the menu\'s')
    claim(printed(viewer_bare, range(1, 11), left) == printed(bare, range(1, 11), left), 'the viewer without a club prints another left panel than the menu')
    claim(all(source(viewer_with, 25, c) == 0x4C4A for c in range(1, 24)) and all(source(viewer_bare, 25, c) == 0x4C4A for c in range(1, 24)), 'the viewer\'s bottom line')
    claim(all(c[2] in (0, 32) for c in printed(viewer_bare, range(11, 24), left)) and len(printed(viewer_bare, range(11, 24), left)) == 13 * 19, 'the viewer does not blank the next-opponent box')
    return problems


# ---------------------------------------------------------------- the records

def key_table():
    """What each key does after the menu is drawn, with a club and without: the calls the machine code makes (the current manager of one; row 2 is the second manager's)."""
    keys = [('T', 0x54, 1), ('t', 0x74, 1), ('Space', 0x20, 1), ('Insert', 0x0D, 1), ('F7', 0xCF, 1), ('F10', 0xD2, 1), ('Escape', 1, 1)] + [(f'Return on row {r}', 2, r) for r in range(1, 19)]
    table = []
    for name, key, row in keys:
        entry = {'key': name, 'cursor_before': row}
        for label, club in (('with', 5), ('without', 0)):
            turn = 2 if (row == 2 and key == 2) else 1
            got = machine(('pass', {'key': key, 'club': club, 'cursor': row, 'turn': turn, 'humans': turn, 'week': 4}))
            names = [c[0] for c in got['calls']]
            after = got['calls'][names.index('0F8B') + 1:]
            entry[label] = {'calls': [[x.decode('cp437') if isinstance(x, bytes) else x for x in c] for c in after], 'cursor': got['cursor'], 'turn': got['turn']}
        table.append(entry)
    return table


def build_record():
    gates = {f'{r} club {c}': machine(('first', r, c)) for r in ('0EA4', '1569', '38EF') for c in (0, 5)}
    gates.update({f'{r} club {c} level 2': machine(('division', r, c, 2)) for r in ('4743', '3EE3', '1D7A') for c in (0, 5)})
    gates.update({f'0F98 club {c} chosen 9': machine(('mode', '0F98', c, 1, 0, 9)) for c in (0, 5)})
    cases = boundary_cases() + random_cases()
    digest = hashlib.sha256(repr([machine(c) for c in cases]).encode()).hexdigest()
    return {'task': 'T628', 'edition': '96', 'cases': len(cases), 'digest': digest, 'keys': key_table(), 'rows_own_test': gates}


def record_problems(record=None, grid_record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = [f'the record\'s {k} differs' for k in want if record.get(k) != want[k]]
    grid_record = json.loads(GRID_RECORD.read_text()) if grid_record is None else grid_record
    if grid_record != json.loads(GRIDS.text(GRIDS.build_record())):
        problems.append('the grid record differs from what the routines draw')
    return problems


def check():
    problems = listing_problems() + stub_problems() + comparison_problems() + claim_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:900])
    if problems:
        return 1
    print(f'T628 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(ORACLE.STUBS)} stub returns, {len(boundary_cases())} boundary and {len(random_cases())} random cases, '
          f'{len(STATES.GRID_STATES)} drawn grids')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
