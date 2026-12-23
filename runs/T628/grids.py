#!/usr/bin/env python3
"""T628: the menus as the original's own code draws them over made-up records, one 25 x 80 grid for each state.

    python3 runs/T628/grids.py --record      write grids-r0001.json (append-only: refuses to overwrite)

What a record holds (rule 14: no cell of a stored screen is written out):
- `mask`: 25 strings of 80 letters. `.` nothing wrote the cell (the screen keeps what it held); `a`, `b`, ...: the cell comes from the stored screen of that letter (`screens`) and nothing printed over it;
  `P`: code and attribute were printed; `C`: the code was printed, the attribute is the stored screen's or was never written; `A`: the attribute was printed over a character of the stored screen;
- `cells`: [row, column, code, attribute] for the `P`, `C` and `A` cells only (1-based; the code is the code page 437 byte; for an `A` cell the code is null, for a `C` cell over nothing the attribute is 0);
- `screens`: the DS address of each stored screen used, with the sha256 of its bytes in the data segment (address and length) and of the cells it decodes to.
The state's inputs (`inputs`) are made up; `cursor` is the menu row `DS:00E0` (or `DS:0028` in the viewer) before the key and after it."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't628_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
STATES = _load('states')
RECORD = HERE / 'grids-r0001.json'
_MACHINE = []


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def block_end(ds, at):
    """The length in bytes of the stored screen at `at` (24BC:0000's format: the first cell, the rows, the cells of a row; 0xFF sets the attribute, 0 repeats)."""
    rows, width = ds[at + 2], ds[at + 3]
    p = at + 4
    for _ in range(rows):
        left = width
        while left > 0:
            code = ds[p]
            p += 1
            if code == 0xFF:
                code = ds[p + 1]
                p += 2
            if code == 0:
                left -= ds[p]
                p += 1
            else:
                left -= 1
    return p - at


def screen_digests(at):
    """The stored screen at DS:`at`: the digest of its bytes and of the cells `24BC:0000` writes for it."""
    ds = ORACLE.initial_data()
    n = block_end(ds, at)
    got = machine().run(STATES.DECODE_ENTRY(at), STATES.pointed(ds), STATES.blank_regions(), STATES.stack(), ())
    cells = sorted({o // 2 for o in got['written']})
    body = b''.join(c.to_bytes(2, 'little') + got['screen'][2 * c:2 * c + 2] for c in cells)
    return {'ds': at, 'length': n, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + n])).hexdigest(), 'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def grid(state):
    """The state drawn: {'mask', 'cells', 'screens' (letter: DS address)}."""
    ds, regions = STATES.build(state)
    entry = STATES.MENU_ENTRY if state['menu'] == 'main' else STATES.VIEWER_ENTRY
    got = machine().run(entry, ds, regions, STATES.stack(), ORACLE.DRAW_STUBS, draw=True)
    if 'error' in got:
        raise RuntimeError(f'{state["name"]}: {got["error"]}')
    letters, mask, cells = {}, [], []
    for row in range(25):
        line = ''
        for col in range(80):
            at = 160 * row + 2 * col
            code, attr = got['written'].get(at), got['written'].get(at + 1)
            if code is None and attr is None:
                line += '.'
            elif code == 'printed' or attr == 'printed':
                mark = ('P' if attr == 'printed' else 'C') if code == 'printed' else 'A'
                line += mark
                cells.append([row + 1, col + 1, None if mark == 'A' else got['screen'][at], got['screen'][at + 1]])
            else:
                block = code if code is not None else attr
                line += letters.setdefault(block, chr(ord('a') + len(letters)))
        mask.append(line)
    return {'mask': mask, 'cells': cells, 'screens': {letter: block for block, letter in letters.items()}, 'calls': got['calls']}


def after_key(state):
    """The pass with the key pressed, the routines it calls stubbed: (the cursor after it, the calls after the menu read the key)."""
    ds, regions = STATES.build(state)
    entry = STATES.MENU_ENTRY if state['menu'] == 'main' else STATES.VIEWER_ENTRY
    got = machine().run(entry, ds, regions, STATES.stack(), STATES.CALL_STUBS, script={'menu': [(None, state['key'])]})
    if 'error' in got:
        raise RuntimeError(f'{state["name"]}: {got["error"]}')
    names = [c[0] for c in got['calls']]
    return got['ds'][0x00E0 if state['menu'] == 'main' else 0x0028], [list(c) for c in got['calls'][names.index('0F8B') + 1:] if c[0] != '052F']


def state_record(state):
    drawn = grid(state)
    after, calls = after_key(state)
    out = {'inputs': state, 'cursor_before': state['cursor'], 'key': state['key'], 'cursor_after': after, 'calls_after_key': calls,
           'blocks_in_order': [c[1] for c in drawn['calls'] if c[0] == '052F']}
    out.update({k: drawn[k] for k in ('screens', 'mask', 'cells')})
    return out


def build_record():
    states = [state_record(s) for s in STATES.GRID_STATES]
    used = sorted({b for s in states for b in s['blocks_in_order']})
    return {'task': 'T628', 'edition': '96', 'made_up_records': STATES.made_up(), 'stored_screens': [screen_digests(a) for a in used], 'states': states}


def text(record):
    """The record as compact JSON, one state a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    return json.dumps(head)[:-1] + ', "states": [\n' + ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states']) + '\n]}\n'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--record', action='store_true')
    p.add_argument('--out', default=str(RECORD))
    a = p.parse_args()
    if a.record:
        if Path(a.out).exists():
            raise SystemExit(f'{a.out} exists: a record is never overwritten')
        Path(a.out).write_text(text(build_record()))
        print(a.out)


if __name__ == '__main__':
    main()
