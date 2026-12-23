#!/usr/bin/env python3
"""T533: five routines of segment 1B55 run as machine code against plain models (F528)."""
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
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't533_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:10AF', '1B55:15CF', '1B55:185D', '1B55:421A', '1B55:7826', '1B55:4F89', '1B55:17F9', '1B55:1542', '232A:01C5', '232A:01E3', '232A:07C9',
            '24BC:0222', '24BC:0259', '26C9:0B53', '26C9:0B6D', '26C9:0BD2', '26C9:0C44', '26C9:190A']
SEED = 1
DS = ORACLE.DS_SEG


# ---- the listing -----------------------------------------------------------------------------------------------------------------------------------------------------

def routine_lines(routine):
    seg = routine.split(':')[0]
    for path in sorted(CODE.glob(f'seg_{seg}_*.asm')):
        lines = path.read_text().splitlines()
        heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
        for k, i in enumerate(heads):
            if re.match(rf'; ---- routine {routine}\b', lines[i]):
                end = heads[k + 1] if k + 1 < len(heads) else len(lines)
                body = []
                for line in lines[i + 1:end]:
                    if line.startswith('; data'):
                        break
                    if line.strip():
                        body.append(line)
                return path.name, body
    return None, None


def pins_now():
    out = {}
    for r in ROUTINES:
        name, body = routine_lines(r)
        out[r] = [len(body), hashlib.sha256('\n'.join(body).encode()).hexdigest()]
    return out


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

ENTRY = {'10AF': (0x10AF, True, 6), '15CF': (0x15CF, False, 10), '185D': (0x185D, False, 12), '421A': (0x421A, True, 6), '7826': (0x7826, False, 8)}
RUNS = {'10AF': 500, '15CF': 500, '185D': 500, '421A': 400, '7826': 400}
_BASE = []
_IMAGE = {}


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for name, (at, seg) in ORACLE.REGIONS.items():
            if at:
                ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


def cs_text(at):
    """the Pascal string of the code segment 1B55 at `at`"""
    if not _IMAGE:
        _IMAGE.update(ORACLE.image())
    base = 0x1B55 * 16 + at
    return bytes(_IMAGE[base + 1 + i] for i in range(_IMAGE[base]))


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def pascal(text):
    return bytes([len(text)]) + text


def case(routine, words, ds=(), patches=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches))


def week_patches(rng, clubs, week):
    """the clubs' week records: three bytes each, and their results byte"""
    out = []
    for club in clubs:
        opponent = rng.choice([c for c in clubs if c != club])
        third = rng.choice([0x80, 0x81, 0x00, 0x01, 0x10, 0x8F, 0x70, rng.randrange(256)])
        out.append(('schedule', 0xAE * club + 3 * week - 0xB1, bytes([rng.randrange(256), opponent, third])))
        out.append(('results', (0x3A * club + week - 0x3B) & 0xFFFF, bytes([rng.choice([0, 0x11, 0x12, 0x21, 0x20, 0x9A, 0xF1, rng.randrange(256)])])))
    return out


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('10AF', 0)):
        club = rng.randrange(1, 177)
        ids = [rng.choice([0, rng.randrange(1, 900), rng.randrange(1, 900), rng.randrange(1, 900)]) for _ in range(11)]
        patches = [('clubs', 62 * (club - 1), b''.join(w16(p) for p in ids))]
        for p in ids + [0]:
            row = bytearray(rng.randbytes(15))
            row[8] = rng.choice([0, 1, 100, 127, 128, 100, 100])
            row[0x0B] = rng.choice([0, 0, 0, 1, 2, 4, 0x20, 0x40, 0x80, rng.randrange(256)])
            patches += [('p15', 15 * p, bytes(row)), ('p8', 8 * p + 6, bytes([rng.randrange(14)]))]
        out.append(case('10AF', [ORACLE.REGIONS['out'][1], 0x40, club], [], patches))
    for routine in ('15CF', '185D'):
        for _ in range(runs.get(routine, 0)):
            clubs = rng.sample(range(1, 177), 3)
            week, other = rng.sample(range(1, 59), 2)
            patches = week_patches(rng, clubs, week) + week_patches(rng, clubs, other)
            row, column = rng.choice([5, 9, 0x102, rng.randrange(65536)]), rng.choice([2, 20, 40, rng.randrange(65536)])
            words = [clubs[0], week, row, column] if routine == '15CF' else [clubs[0], other, week, row, column]
            out.append(case(routine, words, [], patches))
    for _ in range(runs.get('421A', 0)):
        week = rng.randrange(1, 59)
        order = list(range(1, 177))
        rng.shuffle(order)
        order = order[:rng.choice([176, 176, 100])] + [rng.choice(order) for _ in range(176)]
        order = order[:176]
        patches = []
        for club in range(1, 177):
            opponent = rng.choice([0, rng.randrange(1, 177), rng.randrange(1, 177), rng.randrange(1, 177)])
            patches.append(('schedule', 0xAE * club + 3 * week - 0xB1, bytes([rng.randrange(256), opponent, rng.choice([0, 1, 0x10, 0x81, 0xF0, rng.randrange(256)])])))
        out.append(case('421A', [week], [(0xD7D6, bytes(order))], patches))
    for _ in range(runs.get('7826', 0)):
        n = rng.choice([2, 3, 5, 12, 40, 90])
        clubs = rng.sample(range(1, 177), n)
        stems = [bytes(rng.choice(b'ABC') for _ in range(rng.choice([1, 2, 3, 15]))) for _ in range(rng.choice([2, 5, n]))]
        patches = [('names', 16 * c - 0x10, pascal(rng.choice(stems))) for c in clubs]
        out.append(case('7826', [1, n, 0x1234], [(0xD4FC, bytes(clubs))], patches))
    return out


def state_of(c):
    ds, ss, regions = base_state()
    ds = bytearray(ds)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for region, at, raw in c[3]:
        regions[region][at:at + len(raw)] = raw
    return bytes(ds), ss, {name: bytes(data) for name, data in regions.items()}


_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def changes(before, after):
    out = []
    if before != after:
        for at in range(0, len(before), 256):
            if before[at:at + 256] != after[at:at + 256]:
                out += [(i, after[i]) for i in range(at, min(at + 256, len(before))) if before[i] != after[i]]
    return out


def run_case(c):
    if c not in _OUT:
        ds, ss, regions = state_of(c)
        off, far, _ = ENTRY[c[0]]
        out = machine_of().run(off, far, list(c[1]), ds, ss, regions)
        out['ds'] = changes(ds, out['ds'])
        del out['ss']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '10AF':
        text = model.shape_10af(w, words[2])
        w.r['out'][words[1]:words[1] + 1 + len(text)] = bytes([len(text)]) + text
    elif routine == '15CF':
        model.mark_15cf(w, words[0], words[1], words[2], words[3])
    elif routine == '185D':
        model.aggregate_185d(w, words[0], words[1], words[2], words[3], words[4])
    elif routine == '421A':
        model.clubs_421a(w, words[0])
    else:
        model.sort_7826(w, words[0], words[1])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, _, regions = state_of(c)
    w = model.World(ORACLE, ds, regions, cs_text)
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['calls'] != w.calls:
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.calls)) if a != b), min(len(out['calls']), len(w.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.calls)}: {out['calls'][first:first + 2]} != {w.calls[first:first + 2]}")
    if out['popped'] != ENTRY[c[0]][2]:
        bad.append(f"popped {out['popped']}")
    if (out['ds_reg'], out['bp']) != (ORACLE.DS_SEG, 0x1234):
        bad.append(f"DS {out['ds_reg']:04X} BP {out['bp']:04X}")
    return bad


def all_problems(model=MODEL, cases=None, first=False):
    bad = []
    for i, c in enumerate(cases if cases is not None else cases_of()):
        bad += [f'case {i} {c[0]} {c[1]}: {p}' for p in compare(c, model)]
        if bad and first:
            break
    return bad


def probe_problems(model=MODEL, cases=None):
    return all_problems(model, cases, first=True)


# ---- the claims ------------------------------------------------------------------------------------------------------------------------------------------------------

def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    def run(c):
        bad.extend(compare(c, model))
        return run_case(c)

    def shape(positions, unfit=()):
        ids = [20 + i for i in range(11)]
        patches = [('clubs', 0, b''.join(w16(p) for p in ids))]
        for i, p in enumerate(ids):
            row = bytearray(15)
            row[8] = 0 if i in unfit else 100
            patches += [('p15', 15 * p, bytes(row)), ('p8', 8 * p + 6, bytes([positions[i]]))]
        c = case('10AF', [ORACLE.REGIONS['out'][1], 0x40, 1], [], patches)
        out = run(c)
        data = bytearray(state_of(c)[2]['out'])
        for at, value in out['out']:
            data[at] = value
        return bytes(data[0x41:0x41 + data[0x40]])

    positions = [0, 1, 2, 3, 4, 5, 6, 7, 8, 12, 13]
    need(shape(positions) == b'4-4-2', f'a plain eleven: {shape(positions)}')
    need(shape(positions, unfit=(1, 9)) == b'3-4-1', f'two who cannot play are left out: {shape(positions, unfit=(1, 9))}')
    need(shape([0] * 11) == b'0-0-0', 'eleven keepers')

    week = 9
    a, b = 3, 4

    def tie(thirds, opponent=b, row=5, column=20):
        patches = [('schedule', 0xAE * a + 3 * week - 0xB1, bytes([0, opponent, thirds[0]])), ('schedule', 0xAE * b + 3 * week - 0xB1, bytes([0, a, thirds[1]]))]
        return run(case('15CF', [a, week, row, column], [], patches))

    tick = bytes([0xFB]).hex()
    need(tie((0x80, 0))['calls'] == [['232A:039D', tick, 5, 18, [ORACLE.DS_SEG, 0xDD5C]]], 'the tick before the winner')
    need(tie((0, 0x8F))['calls'] == [['232A:039D', tick, 5, 24, [ORACLE.DS_SEG, 0xDD5C]]], 'the tick after the winner')
    need(tie((0x70, 0x90))['calls'] == [], 'nobody through yet')

    def legs(first, second, thirds=(0, 0)):
        other = 8
        patches = [('schedule', 0xAE * a + 3 * week - 0xB1, bytes([0, b, thirds[0]])), ('schedule', 0xAE * b + 3 * week - 0xB1, bytes([0, a, thirds[1]])),
                   ('results', 0x3A * a + other - 0x3B, bytes([first])), ('results', 0x3A * a + week - 0x3B, bytes([second]))]
        return run(case('185D', [a, other, week, 5, 20], [], patches))

    for first, second, home, away, mark in ((0x12, 0x10, 2, 2, 6), (0x03, 0x40, 3, 4, base_state()[0][0x0FE0]), (0x21, 0x21, 2, 4, base_state()[0][0x0FE0]),
                                            (0x12, 0x12, 4, 2, base_state()[0][0x0FE1])):
        out = legs(first, second)
        need([bytes.fromhex(x[1]) for x in out['calls'][:2]] == [str(home).encode(), str(away).encode()], f'the legs {first:02X} and {second:02X}: {out["calls"]}')
        need(dict(out['ds']).get(0xDD64, base_state()[0][0xDD64]) == mark, f'the mark of {home}-{away}')
    need(len(legs(0x12, 0x12, (0x80, 0))['calls']) == 3, 'the legs and the tick')

    patches = [('schedule', 0xAE * c + 3 * week - 0xB1, bytes([0, o, f])) for c, o, f in ((1, 2, 1), (2, 1, 1), (3, 0, 1), (4, 5, 0x10), (6, 7, 0x0F), (7, 6, 1))]
    order = bytes([1, 2, 3, 4, 6, 7]) + bytes([1]) * 170
    c = case('421A', [week], [(0xD7D6, order)], patches)
    out = run(c)
    ds = bytearray(state_of(c)[0])
    for at, value in out['ds']:
        ds[at] = value
    need(ds[0xD686:0xD688] == w16(2) and ds[0xD4FC:0xD4FE] == bytes([1, 6]), f'the week lists each pair once: {ds[0xD686:0xD688].hex()} {ds[0xD4FC:0xD500].hex()}')

    names = {10: b'BB', 11: b'AA', 12: b'A', 13: b'AB'}
    c = case('7826', [1, 4, 0x1234], [(0xD4FC, bytes([10, 11, 12, 13]))], [('names', 16 * k - 0x10, pascal(v)) for k, v in names.items()])
    out = run(c)
    ds = bytearray(state_of(c)[0])
    for at, value in out['ds']:
        ds[at] = value
    need(ds[0xD4FC:0xD500] == bytes([12, 11, 13, 10]), f'by name, a prefix first: {ds[0xD4FC:0xD500].hex()}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped']])
    text = json.dumps(rows)
    rows = json.loads(text)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(), 'sample': [rows[0], rows[-1]]}


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    now = record_now()
    return [f'{key} differs from the record' for key in now if now[key] != record.get(key)]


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
    for p in bad[:20]:
        print(p)
    print(f'{len(cases_of())} cases, {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
