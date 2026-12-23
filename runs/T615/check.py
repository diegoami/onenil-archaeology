#!/usr/bin/env python3
"""T615: the country list and the manager of the month run as machine code against plain models (F610)."""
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
    spec = importlib.util.spec_from_file_location(f't615_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:1C99', '1B55:1BB2', '1B55:1BFB', '1B55:7164', '1B55:7090', '1B55:4A8F', '1B55:0EE3', '1B55:0EA2', '1B55:0E7A', '26C9:0A12']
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

ENTRY = {'1C99': (0x1C99, True, 6), '7164': (0x7164, True, 4)}
RUNS = {'1C99': 700, '7164': 400}
_BASE = []


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for name, (at, seg) in ORACLE.REGIONS.items():
            ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def case(routine, words, ds=(), patches=(), keys=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches), tuple(keys))


def month_patches(rng):
    """the order of the clubs, their records' staff and form bytes and the game record"""
    order = list(range(1, 177))
    rng.shuffle(order)
    order = order[:80] + [rng.choice(order) for _ in range(96)]
    patches = [('game', 0x21, bytes(rng.randrange(1, 177) for _ in range(5))), ('game', 0x26, b''.join(w16(rng.randrange(1, 900)) for _ in range(5)))]
    patches += [('clubs', 62 * (club - 1) + 0x28, w16(rng.randrange(1, 900)) + w16(rng.choice([0, rng.randrange(1, 900)]))) for club in range(1, 177)]
    zero_league = rng.choice([None, None, 0, 4])
    for i, club in enumerate(order[:80]):
        form = 0 if i // 16 == zero_league else rng.choice([0, 1, 2, 3, 3, 100, 255, rng.randrange(256)])
        patches += [('clubs', 62 * (club - 1) + 0x35, bytes([form])), ('clubs', 62 * (club - 1) + 0x37, bytes([rng.randrange(5)]))]
    for club in order[:80:8]:                                   # the ratings of some clubs' staff at the limits of 4A8F
        entries = rng.sample(range(1, 900), 2)
        patches.append(('clubs', 62 * (club - 1) + 0x28, w16(entries[0]) + w16(entries[1])))
        patches += [('staff', 4 * entry + 2, bytes([rng.choice([0, 1, 100, 172, 173, 176, 177, 255])])) for entry in entries]
    return order, patches


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('1C99', 0)):
        country = rng.choice([0, 1, 2, 16, 17, 18, 100, 112, 113, 127, 128, 0x100, 0x101, rng.randrange(1, 129)])
        keys = [rng.choice([5, 6, 7, 8, 11, 12, 9, 10, 3, 0, 0x0D]) for _ in range(rng.choice([0, 1, 3, 8, 20, 40]))]
        if rng.random() < 0.3:
            keys = [rng.choice([5, 6, 7, 8])] * rng.choice([17, 40]) + keys
        out.append(case('1C99', [country], [(0xDE88, b'\0')], [], tuple(keys)))
    for _ in range(runs.get('7164', 0)):
        order, patches = month_patches(rng)
        ds = [(0xD7D6, bytes(order)), (0xDCBA, bytes([rng.choice(order[:80]), rng.choice(order[:80])])), (0xA23C, rng.randbytes(8))]
        for k in range(6):
            name = bytes(rng.choice(b'ABCDEFGH') for _ in range(rng.randrange(1, 12)))
            ds.append((0xDCE6 + 16 * k, bytes([len(name)]) + name))
        out.append(case('7164', [], ds, patches, (rng.choice([2, 3]),)))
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
        out = machine_of().run(off, far, list(c[1]), ds, ss, regions, c[4])
        out['ds'] = changes(ds, out['ds'])
        del out['ss']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    if c[0] == '1C99':
        model.countries_1c99(w, c[1][0] & 0xFF)
    else:
        model.month_7164(w)


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, _, regions = state_of(c)
    w = model.World(ORACLE, ds, regions, c[4])
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if json.loads(json.dumps(out['calls'])) != json.loads(json.dumps(w.calls)):
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.calls)) if a != b), min(len(out['calls']), len(w.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.calls)}: {out['calls'][first:first + 2]} != {w.calls[first:first + 2]}")
    if c[0] == '1C99' and out['al'] != w.al:
        bad.append(f"AL {out['al']} != {w.al}")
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

    def chosen(country, *keys):
        return run(case('1C99', [country], [(0xDE88, b'\0')], [], keys))['al']

    need(chosen(0) == 1, 'no country opens on the first')
    for country in (1, 16, 17, 33, 128):
        need(chosen(country) == country, f'the list opens on the country {country}: {chosen(country)}')
    for keys, start, want in (((5,), 17, 16), ((7,), 18, 17), ((5,), 1, 1), ((6,), 16, 17), ((8,), 1, 2), ((6,), 128, 128), ((11,), 20, 4), ((11,), 3, 3),
                              ((12,), 20, 36), ((12,), 115, 115), ((9,), 77, 1), ((10,), 3, 128), ((5,) * 40, 20, 1), ((6,) * 140, 1, 128), ((3,), 9, 9)):
        got = chosen(start, *keys)
        need(got == want, f'the keys {keys[:3]} from {start}: {got}')
    out = run(case('1C99', [40], [(0xDE88, b'\0')], [], ()))
    names = [x for x in out['calls'] if x[0] == '232A:039D']
    need(len(names) == 16 and names[0][2] == 4 and names[15][2] == 19, f'a page of sixteen names from row 4: {len(names)}')
    need([x for x in out['calls'] if x[0] == '232A:0203'] == [['232A:0203', 11, 0x39, 0x11]], 'the bar on the line 8 of the third page')

    def month(forms, ratings=100):
        order = list(range(1, 177))
        patches = [('game', 0x21, bytes(range(101, 106))), ('game', 0x26, bytes(10)), ('clubs', 0, bytes(62 * 176))]
        for club in range(1, 81):
            patches += [('clubs', 62 * (club - 1) + 0x28, w16(club) + w16(0)), ('staff', 4 * club + 2, bytes([ratings]))]
        patches += [('clubs', 62 * (club - 1) + 0x35, bytes([v])) for club, v in forms.items()]
        return case('7164', [], [(0xD7D6, bytes(order))], patches, (2,))

    forms = {3: 7, 5: 7, 16: 6, 20: 1, 33: 2, 48: 9, 64: 1, 80: 200}
    c = month(forms)
    out = run(c)
    regions = state_of(c)[2]

    def after(name, at, n):
        data = bytearray(regions[name])
        for i, value in out[name]:
            data[i] = value
        return bytes(data[at:at + n])

    need(after('game', 0x21, 5) == bytes([3, 20, 48, 64, 80]), f'the managers of the month: {after("game", 0x21, 5).hex()}')
    need(after('game', 0x26, 10) == b''.join(w16(club) for club in (3, 20, 48, 64, 80)), 'their staff entries')
    need(after('staff', 4 * 3 + 2, 1) == bytes([104]) and after('staff', 4 * 5 + 2, 1) == bytes([100]), 'the winner gains 4, the equal later one nothing')
    need(all(after('clubs', 62 * (club - 1) + 0x35, 1) == b'\0' for club in forms), 'every form byte is cleared')
    c = month({})
    out = run(c)
    regions = state_of(c)[2]
    need(after('game', 0x21, 5) == bytes(range(101, 106)), 'no form at all keeps the old names')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped'], out['al']])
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
