#!/usr/bin/env python3
"""T620: the store of a league result `1B55:2301` run as machine code against a plain model (F615)."""
import argparse
import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't620_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS = _load('pins')
GEN = _load('gen_pins')
RECORD = HERE / 'store-r0001.json'
RUNS = 3000
SEED = 1


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

_BASE = []


def base_state():
    """one random state (data segment, stack, regions): each case patches copies of it"""
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytes(ORACLE.LISTING.data_bytes(0, 0x10000))
        _BASE.append((ds, rng.randbytes(0x10000), {name: rng.randbytes(0x10000) for name in ORACLE.REGIONS}))
    return _BASE[0]


def place_args(stack, words):
    """the words in the order pushed, from SP0 down; the new SP"""
    sp = ORACLE.SP0
    for word in words:
        sp -= 2
        stack[sp:sp + 2] = (word & 0xFFFF).to_bytes(2, 'little')
    return sp


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def case(club, week, score, opponent, ds=(), patches=()):
    """the result byte and the opponent are placed where the listing reads them, after the other patches"""
    patches = (*patches, ('results', (58 * (club - 1) + week - 1) & 0xFFFF, bytes([score])), ('schedule', (174 * (club - 1) + 3 * (week - 1) + 1) & 0xFFFF, bytes([opponent])))
    return (club, week, tuple(ds), patches)


def small(rng):
    """a counter or a byte that may wrap: mostly small, so that equal values are common"""
    return rng.choice([0, 0, 1, 1, 2, 3, 3, 4, 254, 255, rng.randrange(256)])


def side_patches(rng, club, division):
    at = 46 * (club - 1)
    patches = [('form', at + 0x0C, bytes(small(rng) for _ in range(8))),
               ('table', 12 * (club - 1), bytes(small(rng) for _ in range(8)) + w16(rng.choice([0, 7, 255, 0xFFFF, rng.randrange(65536)])) + w16(rng.choice([0, 7, 0xFFF8, 0x01FF]))),
               ('clubs', (62 * (club - 1) + 0x35) & 0xFFFF, bytes([small(rng), rng.randrange(256), division]))]
    signed = division - 256 * (division >> 7)
    patches.append(('game', (0x44 + 4 * signed) & 0xFFFF, bytes(small(rng) for _ in range(4))))
    return patches


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs):
        club = rng.randrange(1, 177)
        opponent = rng.choice([club % 176 + 1] * 3 + [rng.randrange(1, 177)] * 6 + [club, rng.randrange(256)])
        week = rng.choice([1, 58, rng.randrange(1, 59)])
        score = rng.choice([0x00, 0x11, 0x22, 0x01, 0x10, 0x32, 0x23, 0x0F, 0xF0, 0xFF, rng.randrange(256)])
        ds = [(0xDCE0, bytes([rng.choice([2, 2, 3, 255, rng.randrange(256)])]))]
        patches = []
        division = rng.choice([0, 1, 2, 3, 4, 5, 0x7F, 0x80, 0xFF])
        patches += side_patches(rng, club, division)
        patches += side_patches(rng, opponent or 1, rng.choice([division, division, rng.randrange(5)]))
        out.append(case(club, week, score, opponent, ds, patches))
    return out


def state_of(c):
    ds, stack, regions = base_state()
    ds = bytearray(ds)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for region, at, raw in c[3]:
        regions[region][at:at + len(raw)] = raw
    return bytes(ds), stack, {name: bytes(data) for name, data in regions.items()}


_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def changes(before, after):
    out = []
    if len(before) != len(after):
        out.append((-1, len(after)))
    if before != after:
        for at in range(0, len(before), 256):
            if before[at:at + 256] != after[at:at + 256]:
                out += [(i, after[i]) for i in range(at, min(at + 256, len(before))) if before[i] != after[i]]
    return out


def run_case(c):
    key = repr(c)
    if key not in _OUT:
        ds, stack, regions = state_of(c)
        stack = bytearray(stack)
        sp = place_args(stack, [c[0], c[1]])
        out = machine_of().run(ds, stack, sp, regions)
        out['ds'] = changes(out['pointers'], out['ds'])
        del out['pointers']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[key] = out
    return _OUT[key]


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, _, regions = state_of(c)
    w = model.World(ds, regions)
    try:
        model.store_2301(w, c[0], c[1])
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    pointed = bytearray(ds)
    for at, name in ORACLE.POINTERS.items():
        pointed[at:at + 4] = w16(0) + w16(ORACLE.REGIONS[name])
    if out['ds'] != changes(ds, bytes(w.ds)):
        bad.append(f"ds: machine {out['ds'][:6]}")
    for name in ORACLE.REGIONS:
        got = changes(regions[name], bytes(w.r[name]))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['popped'] != 8:                      # the far return and the two argument words
        bad.append(f"popped {out['popped']}")
    if (out['ds_reg'], out['bp']) != (ORACLE.DS_SEG, 0x1234):
        bad.append(f"DS {out['ds_reg']:04X} BP {out['bp']:04X}")
    return bad


def comparison_problems(model=MODEL, cases=None, first=True):
    bad = []
    for i, c in enumerate(cases if cases is not None else cases_of()):
        bad += [f'case {i} club {c[0]} week {c[1]}: {p}' for p in compare(c, model)]
        if bad and first:
            break
    return bad


def all_problems(model=MODEL):
    return comparison_problems(model, first=False)


# ---- the claims ------------------------------------------------------------------------------------------------------------------------------------------------------

def one(score, form=((0,) * 8, (0,) * 8), counts=(0, 0, 0, 0), win_points=2, division=1):
    """club 3 at home to club 9 in week 5 from empty rows"""
    patches = [('table', 0, bytes(12 * 16)), ('form', 0, bytes(46 * 16)), ('clubs', 0, bytes(62 * 16)), ('game', 0, bytes(0x80))]
    for club, values in zip((3, 9), form):
        patches.append(('form', 46 * (club - 1) + 0x0C, bytes(values)))
        patches.append(('clubs', 62 * (club - 1) + 0x37, bytes([division])))
    patches.append(('game', 0x44 + 4 * division, bytes(counts)))
    return case(3, 5, score, 9, [(0xDCE0, bytes([win_points]))], patches)


def after(c):
    """the regions after the machine's run"""
    out = run_case(c)
    regions = {name: bytearray(data) for name, data in state_of(c)[2].items()}
    for name, data in regions.items():
        for at, value in out[name]:
            data[at] = value
    return regions


def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def look(c):
        bad.extend(compare(c, model))
        r = after(c)
        rows = [list(r['table'][12 * (i - 1):12 * i]) for i in (3, 9)]
        forms = [list(r['form'][46 * (i - 1) + 0x0C:46 * (i - 1) + 0x14]) for i in (3, 9)]
        month = [r['clubs'][62 * (i - 1) + 0x35] for i in (3, 9)]
        return rows, forms, month, r['game']

    rows, forms, month, game = look(one(0x13))                  # low nibble 3: the home side's goals
    need(rows == [[1, 2, 1, 0, 0, 0, 0, 0, 3, 0, 1, 0], [1, 0, 0, 0, 0, 0, 0, 1, 1, 0, 3, 0]], f'a home win 3-1: {rows}')
    need(forms == [[1, 1, 0, 0, 0, 0, 1, 1], [0, 0, 1, 1, 1, 1, 0, 0]], f'form of a home win: {forms}')
    need(month == [2, 0], f'month points of a win: {month}')
    need(list(game[0x34:0x38]) == [3, 9, 9, 3] and list(game[0x48:0x4C]) == [1, 1, 1, 1], f'the form rows of division 1: {list(game[0x34:0x38])}')
    rows, _, month, _ = look(one(0x31, win_points=3))
    need(rows == [[1, 0, 0, 0, 0, 0, 1, 0, 1, 0, 3, 0], [1, 3, 0, 1, 0, 0, 0, 0, 3, 0, 1, 0]] and month == [0, 2], f'an away win 1-3, three points: {rows} {month}')
    rows, forms, month, _ = look(one(0x22, win_points=3, form=((4, 4, 2, 2, 1, 1, 5, 5), (0,) * 8)))
    need(rows == [[1, 1, 0, 0, 1, 0, 0, 0, 2, 0, 2, 0], [1, 1, 0, 0, 0, 1, 0, 0, 2, 0, 2, 0]] and month == [1, 1], f'a draw 2-2: {rows} {month}')
    need(forms[0] == [4, 0, 2, 0, 2, 2, 6, 6], f'a draw keeps the bests and clears the streaks: {forms[0]}')
    _, _, _, game = look(one(0x13, counts=(1, 1, 1, 1)))
    need(list(game[0x34:0x38]) == [0, 0, 0, 0], f'an equal count keeps the row: {list(game[0x34:0x38])}')
    return bad


# ---- the listing, the coverage and the record ------------------------------------------------------------------------------------------------------------------------

def pin_problems():
    bad = [] if GEN.pins() == PINS.PINS else ['the listing no longer gives the pinned digests']
    return bad + ([] if GEN.cited() == PINS.CITED else ['the listing no longer gives the cited instructions'])


def coverage():
    """(instructions run, instructions pinned) over the random cases"""
    for c in cases_of():
        run_case(c)
    pinned = {(int(seg, 16), int(offset, 16)) for seg, _, offset, _ in PINS.CITED}
    return len(pinned & machine_of().seen), len(pinned)


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], c[1], *(out[n] for n in ORACLE.REGIONS), out['ds'], out['popped']])
    text = json.dumps(rows)
    rows = json.loads(text)
    return json.loads(json.dumps({'pins': {':'.join(k): list(v) for k, v in PINS.PINS.items()}, 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(),
                                  'coverage': list(coverage()), 'sample': [rows[0], rows[-1]]}))


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    now = record_now()
    return pin_problems() + [f'{key} differs from the record' for key in now if now[key] != record.get(key)]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    if args.record:
        if RECORD.exists():
            sys.exit(f'{RECORD.name} exists: records are never overwritten')
        RECORD.write_text(json.dumps(record_now(), indent=1) + '\n')
    bad = all_problems() + claim_problems() + listing_problems()
    run, pinned = coverage()
    if run != pinned:
        bad.append(f'only {run} of {pinned} instructions run')
    for p in bad[:20]:
        print(p)
    print(f'{len(cases_of())} cases, {run} of {pinned} instructions run, {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
