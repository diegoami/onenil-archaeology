#!/usr/bin/env python3
"""T567: `1B55:5284`, `6557`, `6507`, `67BD` and `678A` run as machine code on their own account against plain models (F562)."""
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
    spec = importlib.util.spec_from_file_location(f't567_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:5284', '1B55:6557', '1B55:6507', '1B55:67BD', '1B55:678A', '232A:076D', '232A:00D5', '232A:00F8', '24BC:0D01', '24BC:0CDC', '24BC:04FA', '24BC:0222']
PLAYERS, SEED = 4000, 1
RUNS = {'5284': 3000, '6557': 2000, '6507': 500, '67BD': 400, '678A': 100}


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

_BASE = []


def base_state():
    """one random state for every case; a case patches the bytes it is about"""
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytes(ORACLE.LISTING.data_bytes(0, 0x10000))
        regions = {name: rng.randbytes(size) for name, size in ORACLE.SIZES.items()}
        _BASE.append((ds, regions))
    return _BASE[0]


def case_of(routine, pid, record8=None, args=None, clubs=(), seed=0):
    return (routine, pid, record8, tuple(args if args is not None else (pid,)), tuple(clubs), seed)


def player_bytes(rng):
    """age, peak, base, current rating: ages near the peak and at the two thresholds of `6557`, and any byte"""
    peak = rng.choice([24, 26, 29, rng.randrange(256)])
    age = rng.choice([21, 22, 24, 25, (peak + rng.randrange(-3, 7)) & 0xFF, (peak + rng.randrange(14, 40)) & 0xFF, (peak - rng.randrange(28, 45)) & 0xFF, rng.randrange(256)])
    rating = rng.choice([0xB4, 0xB5, rng.randrange(256)])
    return bytes([rng.randrange(256), age, peak, rng.choice([0, 0xFF, rng.randrange(256)]), rating, *rng.randbytes(3)])


def cases_of(runs=RUNS, seed=SEED):
    out = []
    rng = random.Random(seed + 1)
    for routine in ('5284', '6557', '678A'):
        for _ in range(runs[routine]):
            pid = rng.randrange(PLAYERS)
            out.append(case_of(routine, pid, player_bytes(rng), seed=rng.randrange(0x10000)))
    for _ in range(runs['6507']):
        pid = rng.randrange(PLAYERS)
        words = (pid, rng.randrange(0x10000), rng.randrange(0x10000), rng.choice([0, 1, 0x100, rng.randrange(0x10000)]))
        out.append(case_of('6507', pid, args=words))
    for _ in range(runs['67BD']):
        pid, club, slot = rng.randrange(PLAYERS), rng.randrange(176), rng.randrange(1, 21)
        at = 62 * club + 2 * slot - 2
        out.append(case_of('67BD', pid, args=(ORACLE.SEGS['clubs'], 62 * club, slot), clubs=((at, pid.to_bytes(2, 'little')),)))
    return out


def regions_of(case):
    routine, pid, record8, args, clubs, seed = case
    ds, base = base_state()
    regions = {name: bytearray(data) for name, data in base.items()}
    if record8 is not None:
        regions['p8'][8 * pid:8 * pid + 8] = record8
    for at, data in clubs:
        regions['clubs'][at:at + len(data)] = data
    regions['seed'][:] = seed.to_bytes(2, 'little')
    return ds, regions


POPPED = {'5284': 6, '6557': 6, '6507': 12, '67BD': 10, '678A': 6}
_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def changes(before, after):
    """the bytes a run changed, per region"""
    out = []
    for name in ORACLE.SEGS:
        a, b = before[name], after[name]
        if len(a) != len(b):
            out.append((name, -1, len(b)))
        if a != b:
            for at in range(0, len(a), 256):
                if a[at:at + 256] != b[at:at + 256]:
                    out += [(name, i, b[i]) for i in range(at, min(at + 256, len(a))) if a[i] != b[i]]
    return out


def run_case(case):
    if case not in _OUT:
        ds, regions = regions_of(case)
        out = machine_of().run(case[0], ds, regions, list(case[3]))
        out['changes'] = changes(regions, out)
        for name in ORACLE.SEGS:
            del out[name]
        _OUT[case] = out
    return _OUT[case]


def run_model(model, w, case):
    routine, args = case[0], case[3]
    if routine == '5284':
        model.effective_5284(w, args[0])
    elif routine == '6557':
        model.term_6557(w, args[0])
    elif routine == '6507':
        model.store_6507(w, *args)
    elif routine == '67BD':
        model.release_67bd(w, args[1], args[2])
    else:
        model.clear_678a(w, args[0])


def compare(case, model=MODEL):
    out = run_case(case)
    if not out['returned']:
        return ['did not return']
    ds, regions = regions_of(case)
    w = model.World(ds, **regions)
    try:
        run_model(model, w, case)
    except Exception as e:
        return [f'the model fails: {e!r}']
    got = changes(regions, {name: getattr(w, name) for name in ORACLE.SEGS})
    bad = [f'changes differ: machine {out["changes"][:4]} model {got[:4]}'] if got != out['changes'] else []
    if out['popped'] != POPPED[case[0]]:
        bad.append(f"popped {out['popped']}")
    if (out['ds_reg'], out['bp'], out['ds_changed']) != (ORACLE.DS_SEG, 0x1234, False):
        bad.append(f"DS {out['ds_reg']:04X} BP {out['bp']:04X} data segment changed {out['ds_changed']}")
    return bad


def all_problems(model=MODEL, cases=None, first=False):
    bad = []
    for i, case in enumerate(cases if cases is not None else cases_of()):
        bad += [f'case {i} {case[0]} player {case[1]}: {p}' for p in compare(case, model)]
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

    def run(routine, pid, age=0, peak=0, base=0, rating=0, args=None):
        case = case_of(routine, pid, bytes([0, age, peak, base, rating, 0, 0, 0]), args=args, seed=1234)
        bad.extend(compare(case, model))
        ds, regions = regions_of(case)
        for name, at, value in run_case(case)['changes']:
            regions[name][at] = value
        return regions

    for age, want in ((0, 37), (22, 175), (23, 187), (24, 187), (26, 200), (29, 200), (30, 187), (44, 12), (60, 12), (200, 12)):
        got = run('5284', 9, age=age, peak=26, base=200)['p8'][8 * 9 + 4]
        need(got == want, f'5284 at age {age} with peak 26 and base 200: {got}, not {want}')
    ds, _ = base_state()
    table = list(ds[0x1313:0x1318])
    need(table == [24, 58, 116, 174, 232], f'the term table: {table}')
    need(run('6557', 9, age=29, peak=26, rating=10)['p15'][15 * 9 + 0x0C] == 58, 'past the peak by three years the term is the second, without a draw')
    need(run('6507', 9, args=(9, 300, 0x1FF, 0x100))['p15'][15 * 9 + 9] == 0xFF, '6507 stores the low bytes')
    case = case_of('67BD', 77, args=(ORACLE.SEGS['clubs'], 62, 3), clubs=((66, (77).to_bytes(2, 'little')),))
    bad.extend(compare(case, model))
    changed = {(name, at) for name, at, _ in run_case(case)['changes']}
    need(changed <= {('clubs', 66), ('clubs', 67)} | {('p8', 8 * 77 + i) for i in range(8)} | {('p15', 15 * 77 + i) for i in range(15)}, '67BD changes only its slot and player')
    return bad


def record_now():
    rows = [[list(case[:2]), run_case(case)['changes'], run_case(case)['popped']] for case in cases_of()]
    text = json.dumps(rows)
    rows = json.loads(text)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(), 'sample': rows[:2] + rows[-2:]}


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
