#!/usr/bin/env python3
"""T630: the manager's leaving screen, the job offer and the screens of loading, saving and naming a game, as the original's own code draws them over made-up records, one 25 x 80 grid for each
state.

    python3 runs/T630/grids.py --record leaving|offer|files      write <part>-r0001.json (append-only: refuses to overwrite)

What a record holds (rule 14: no cell of a stored screen is written out):
- `mask`: 25 strings of 80 letters. `.` the routines run wrote nothing there (the screen keeps what it held); `a`, `b`, ...: the cell comes from the stored screen of that letter (`screens`) and nothing
  printed over it; `P`: code and attribute were printed; `C`: the code was printed, the attribute not; `A`: the attribute was printed over a character of the stored screen;
- `cells`: [row, column, code, attribute] for the `P`, `C` and `A` cells only (1-based; the code is the code page 437 byte; for an `A` cell the code is null, for a `C` cell the attribute is null);
- `screens`: the DS address of each stored screen used; `stored_screens` has, for each, the sha256 of its bytes in the data segment (address and length) and of the cells it decodes to.
Each state is what the display holds when the code waits for a key (`screen`: `display`), with the state's inputs (made up), the key then pressed, and the cursor before the key and after it (the list's
[`DS:0EA6`, `DS:0EA8`], or the name in `DS:D73E`; null where there is none). `screen`: `buffer` is the working buffer after the routine ended (not on the display)."""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't630_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


STATES = _load('states')
ORACLE = STATES.ORACLE
_MACHINE = []


def machine():
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def run(entry, ds, regions, **kwargs):
    got = machine().run(entry, ds, regions, **kwargs)
    if 'error' in got:
        raise RuntimeError(got['error'])
    return got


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
    """The stored screen at DS:`at`: the digest of its bytes and of the cells the decoder writes for it."""
    ds = STATES.base_data()
    n = block_end(ds, at)
    got = run((0x232A, 0x052F, True, (ORACLE.DS_SEG, at, ORACLE.DS_SEG, 0xDD5C)), ds, {})
    data, tags = got['buffer']
    cells = sorted({o // 2 for o, t in enumerate(tags) if t})
    body = b''.join(c.to_bytes(2, 'little') + data[2 * c:2 * c + 2] for c in cells)
    return {'ds': at, 'length': n, 'bytes_sha256': hashlib.sha256(bytes(ds[at:at + n])).hexdigest(), 'cells': len(cells), 'cells_sha256': hashlib.sha256(body).hexdigest()}


def grid(screen):
    """(bytes, tags) of a screen -> {'screens', 'mask', 'cells'}; nothing of a stored cell that nothing printed over leaves this function."""
    data, tags = screen
    letters, mask, cells = {}, [], []
    for row in range(25):
        line = ''
        for col in range(80):
            at = 160 * row + 2 * col
            code, attr = tags[at], tags[at + 1]
            printed = [t == ('printed',) for t in (code, attr)]
            if code is None and attr is None:
                line += '.'
            elif any(printed):
                mark = 'P' if all(printed) else 'C' if printed[0] else 'A'
                line += mark
                cells.append([row + 1, col + 1, data[at] if printed[0] else None, data[at + 1] if printed[1] else None])
            else:
                block = (code or attr)[1]
                line += letters.setdefault(block, chr(ord('a') + len(letters)))
        mask.append(line)
    return {'screens': {letter: block for block, letter in letters.items()}, 'mask': mask, 'cells': cells}


def cursor(kind, ds):
    if kind == 'list':
        return [ds[0x0EA6], int.from_bytes(ds[0x0EA8:0x0EAA], 'little')]
    if kind == 'name':
        return ds[0xD73F:0xD73F + ds[0xD73E]].decode('cp437')
    return None


def states_of(name, got, inputs, kinds):
    """One state for each wait of a run."""
    out, waits = [], got['waits']
    for k, wait in enumerate(waits):
        after = waits[k + 1]['ds'] if k + 1 < len(waits) else got['ds']
        kind = kinds(wait)
        out.append({'name': name, 'step': k + 1, 'inputs': inputs, 'screen': 'display', 'key': wait['key'], 'cursor_before': cursor(kind, wait['ds']), 'cursor_after': cursor(kind, after),
                    **grid((wait['video'], wait['tags']))})
    return out


def leaving_states():
    out = []
    for name, humans, managers, colours, m in STATES.LEAVINGS:
        ds, r = STATES.records(humans, managers, colours)
        got = run(STATES.LEAVING(m), ds, r, keys=[1], skip=STATES.LEAVING_SKIP)
        inputs = {'manager': m, 'human_clubs': humans, 'manager_person_ids': managers, 'person_club_byte': colours}
        out += states_of(name, got, inputs, lambda w: None)
        out.append({'name': name, 'step': 2, 'inputs': inputs, 'screen': 'buffer', 'key': None, 'cursor_before': None, 'cursor_after': None, **grid(got['buffer'])})
    return out, lambda s: s


def offer_states():
    out = []
    for name, kind, m, humans, managers, offered, keys in STATES.OFFERS:
        ds, r = STATES.records(humans, managers, offer={m: offered})
        got = run((STATES.ASK if kind == 'ask' else STATES.ANNOUNCE)(m), ds, r, keys=keys)
        inputs = {'routine': '3A21' if kind == 'ask' else '39F7', 'manager': m, 'human_clubs': humans, 'manager_person_ids': managers, 'offered_club': offered, 'keys': keys}
        states = states_of(name, got, inputs, lambda w: None)
        states[-1]['outcome'] = {'ended': got['end'], 'answer': got['ax'] & 0xFF if kind == 'ask' else None}
        out += states
    return out, None


def files_states():
    out = []
    for name, kind, keys, disk in STATES.FILES:
        got = run(STATES.OPENING if kind == 'opening' else STATES.SAVE, STATES.base_data(), {}, keys=keys, skip=STATES.LOAD_SKIP, disk=ORACLE.Disk(**disk))
        inputs = {'entry': '1B55:0CF2' if kind == 'opening' else '1B55:0DE2', 'keys': keys, 'disk': disk}
        shown = [c[1] for c in got['calls'] if c[0] == '052F']
        states = states_of(name, got, inputs, lambda w: 'list' if 33336 in [c[1] for c in got['calls'][:w['at']] if c[0] == '052F'] and w['video'][160 * 13 + 2 * 25] == 0xDA
                           else 'name' if 3782 in [c[1] for c in got['calls'][:w['at']] if c[0] == '052F'] else None)
        final = {'name': name, 'step': len(states) + 1, 'inputs': inputs, 'screen': 'display', 'key': None, 'cursor_before': None, 'cursor_after': None,
                 'outcome': {'ended': got['end'], 'dos': [list(c) for c in got['calls'] if c[0] in ('find', 'open', 'create')], 'writes': sum(c[0] == 'write' for c in got['calls']),
                             'stubbed': [c[0] for c in got['calls'] if c[0] in ('0730', '0BA1')], 'stored_screens_decoded_in_order': shown}, **grid(got['video'])}
        out += states + [final]
    return out, None


PARTS = {'leaving': leaving_states, 'offer': offer_states, 'files': files_states}


def build_record(part):
    states, _ = PARTS[part]()
    used = sorted({b for s in states for b in s['screens'].values()})
    return {'task': 'T630', 'edition': '96', 'part': part, 'made_up_records': STATES.made_up(), 'stored_screens': [screen_digests(a) for a in used], 'states': states}


def text(record):
    """The record as compact JSON, one state a line."""
    head = {k: v for k, v in record.items() if k != 'states'}
    return json.dumps(head)[:-1] + ', "states": [\n' + ',\n'.join(json.dumps(s, separators=(',', ':')) for s in record['states']) + '\n]}\n'


def path(part):
    return HERE / f'{part}-r0001.json'


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--record', choices=sorted(PARTS))
    a = p.parse_args()
    if a.record:
        out = path(a.record)
        if out.exists():
            raise SystemExit(f'{out} exists: a record is never overwritten')
        out.write_text(text(build_record(a.record)))
        print(out)


if __name__ == '__main__':
    main()
