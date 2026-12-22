#!/usr/bin/env python3
"""T513: `1B55:6284` and `56E7` run as machine code, with everything they call, against plain models (F508)."""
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
    spec = importlib.util.spec_from_file_location(f't513_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:6284', '1B55:56E7', '1B55:535B', '1B55:5284', '1B55:6557', '1B55:6507', '1B55:53FB', '1B55:4E0C', '1B55:53C6', '1B55:54A6', '1B55:5516',
            '232A:076D', '232A:00D5', '232A:00F8', '24BC:0D1C', '24BC:0D3F', '24BC:0D01', '24BC:0CDC', '24BC:04FA', '24BC:04C0']
ONE_CLUB, ALL_CLUBS, SEED = 400, 6, 1
FORMATIONS = range(1, 27)        # the rows of the table at DS:9404 (row 0 is other data: a position there may have no divisor)
IDS = 3000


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

_DATA = []


def data_segment():
    if not _DATA:
        _DATA.append(ORACLE.LISTING.data_bytes(0, 0x10000))
    return bytearray(_DATA[0])


def world_of(rng, routine, sizes=(0, 1, 2, 11, 14, 15, 18, 21)):
    """(data segment, regions, arguments) of a random state."""
    ds = data_segment()
    ds[0x0DA4] = rng.choice([0, 0, 0, 1, 0xFF])
    ds[0xD78F] = rng.randrange(256)
    for c in range(256):
        ds[0xD885 + c] = rng.choice(FORMATIONS)
    clubs = bytearray(rng.randbytes(ORACLE.SIZES['clubs']))
    p8 = bytearray(rng.randbytes(ORACLE.SIZES['p8']))
    p15 = bytearray(rng.randbytes(ORACLE.SIZES['p15']))
    for pid in range(ORACLE.SIZES['p8'] // 8):
        p = 8 * pid
        p8[p + 1] = rng.choice([0, 15, 16, 17, 18, 19, 20, 21, 22, 24, 25, rng.randrange(14, 40), rng.randrange(256) if rng.random() < 0.1 else 30])
        p8[p + 3] = rng.choice([0, rng.randrange(1, 256), 0xB4, 0xB5])
    for c in range(176):
        clubs[62 * c + 0x37] = rng.randrange(7)
    args = []
    if routine == '56E7':
        club = rng.randrange(1, 177)
        size = rng.choice([*sizes, rng.randrange(0, 22)])
        rec = 62 * (club - 1)
        clubs[rec + 0x32] = size
        for k, pid in enumerate(rng.sample(range(1, IDS), size)):
            clubs[rec + 2 * k:rec + 2 * k + 2] = pid.to_bytes(2, 'little')
        args = [club]
    return bytes(ds), {'clubs': bytes(clubs), 'p8': bytes(p8), 'p15': bytes(p15), 'seed': rng.randbytes(2)}, args


def cases_of(one=ONE_CLUB, whole=ALL_CLUBS, seed=SEED):
    """(routine, seed of the case): a case's state is made again from its seed when it runs."""
    return [('6284', seed * 100000 + i) for i in range(whole)] + [('56E7', seed * 100000 + 1000 + i) for i in range(one)]


_OUT = {}
_MACHINE = []


def machine_of():
    """one emulator for the whole process: each holds about 1 GiB of address space"""
    if not _MACHINE:
        _MACHINE.append(ORACLE.Machine())
    return _MACHINE[0]


def run_case(case):
    """the machine's answer, kept as a digest per region (a case's regions are about 170 KiB)"""
    if case not in _OUT:
        routine, seed = case
        ds, regions, args = world_of(random.Random(seed), routine)
        out = machine_of().run(routine, ds, regions, args)
        for name in ORACLE.SEGS:
            out[name] = hashlib.sha256(out[name]).hexdigest()
        _OUT[case] = out
    return _OUT[case]


def compare(case, model=MODEL):
    routine, seed = case
    out = run_case(case)
    if not out['returned']:
        return ['did not return']
    ds, regions, args = world_of(random.Random(seed), routine)
    w = model.World(ds, **regions)
    try:
        if routine == '6284':
            model.build_6284(w)
        else:
            model.squad_56e7(w, args[0])
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = [f'{name} differ' for name in ORACLE.SEGS if hashlib.sha256(getattr(w, name)).hexdigest() != out[name]]
    if out['popped'] != (4 if routine == '6284' else 6):
        bad.append(f"popped {out['popped']}")
    if (out['ds_reg'], out['bp'], out['ds_changed']) != (ORACLE.DS_SEG, 0x1234, False):
        bad.append(f"DS {out['ds_reg']:04X} BP {out['bp']:04X} data segment changed {out['ds_changed']}")
    return bad


def all_problems(model=MODEL, cases=None, first=False):
    bad = []
    for case in cases if cases is not None else cases_of():
        bad += [f'{case[0]} seed {case[1]}: {p}' for p in compare(case, model)]
        if bad and first:
            break
    return bad


def probe_problems(model=MODEL, cases=None):
    """the small cases first (a wrong rule shows in one club), then the whole builds"""
    listed = cases if cases is not None else cases_of()
    return all_problems(model, sorted(listed, key=lambda c: c[0] == '6284'), first=True)


# ---- the claims ------------------------------------------------------------------------------------------------------------------------------------------------------

def one_club(pid, club, age, peak, base, potential=8, level=0):
    """a state with one club of one player, and its run on the machine and in the model"""
    ds, regions, _ = world_of(random.Random(7), '56E7', sizes=(1,))
    clubs, p8, p15 = bytearray(regions['clubs']), bytearray(regions['p8']), bytearray(regions['p15'])
    rec = 62 * (club - 1)
    clubs[rec + 0x32] = 1
    clubs[rec:rec + 2] = pid.to_bytes(2, 'little')
    p8[8 * pid:8 * pid + 8] = bytes([0, age, peak, base, 0, 0, 0, 0])
    p15[15 * pid:15 * pid + 15] = bytes(15)
    return ds, {'clubs': bytes(clubs), 'p8': bytes(p8), 'p15': bytes(p15), 'seed': regions['seed']}, [club]


def claim_problems(model=MODEL):
    bad = []

    def need(ok, text):
        if not ok:
            bad.append(text)

    # the whole build: sizes by level, ids 20(c-1)+k, every player filed under his club
    ds, regions, _ = world_of(random.Random(11), '6284')
    out = machine_of().run('6284', ds, regions, [])
    w = model.World(ds, **regions)
    model.build_6284(w)
    need(all(getattr(w, n) == bytearray(out[n]) for n in ORACLE.SEGS), 'the model builds what the machine builds')
    sizes, ids_ok, filed = {}, True, True
    for c in range(1, 177):
        rec = 62 * (c - 1)
        size = out['clubs'][rec + 0x32]
        sizes.setdefault(out['clubs'][rec + 0x37], set()).add(size)
        for k in range(1, size + 1):
            pid = int.from_bytes(out['clubs'][rec + 2 * k - 2:rec + 2 * k], 'little')
            ids_ok &= pid == 20 * (c - 1) + k
            filed &= out['p8'][8 * pid] == c
    need(sizes == {level: {size} for level, size in enumerate([19, 18, 17, 16, 15, 14, 18])}, f'the squad sizes by level: {sizes}')
    need(ids_ok, 'the ids of a club are 20(c-1)+1 ..')
    need(filed, 'each player is filed under his club')
    # the level byte is signed: a level of 80h .. FFh reads before the table
    ds, regions, _ = world_of(random.Random(12), '6284')
    ds, clubs = bytearray(ds), bytearray(regions['clubs'])
    for c, level, size in ((1, 0xFF, 3), (2, 0x80, 4), (3, 0x7F, 5)):
        ds[0xA262 + level - (256 if level >= 0x80 else 0)] = size
        clubs[62 * (c - 1) + 0x37] = level
    regions['clubs'] = bytes(clubs)
    out = machine_of().run('6284', bytes(ds), regions, [])
    w = model.World(ds, **regions)
    model.build_6284(w)
    need([out['clubs'][62 * c + 0x32] for c in range(3)] == [3, 4, 5], 'the level byte indexes the sizes as a signed byte')
    need(all(getattr(w, n) == bytearray(out[n]) for n in ORACLE.SEGS), 'the model on signed levels')
    # the draws are a function of the id and the player's own bytes: the seed before does not matter, and nor does the club's number but for the position
    runs = []
    for seed in (b'\0\0', b'\xff\x7f'):
        ds, regions, args = one_club(77, 5, 27, 26, 100)
        regions['seed'] = seed
        out = machine_of().run('56E7', ds, regions, args)
        runs.append((out['p8'], out['p15'], out['seed']))
        w = model.World(ds, **regions)
        model.squad_56e7(w, args[0])
        need((bytes(w.p8), bytes(w.p15), bytes(w.seed)) == runs[-1], 'the model on one player')
    need(runs[0] == runs[1], 'the seed before the call changes nothing')
    # a club of size 0 draws and writes nothing
    ds, regions, args = one_club(77, 5, 27, 26, 100)
    clubs = bytearray(regions['clubs'])
    clubs[62 * 4 + 0x32] = 0
    regions['clubs'] = bytes(clubs)
    out = machine_of().run('56E7', ds, regions, args)
    w = model.World(ds, **regions)
    model.squad_56e7(w, args[0])
    need(all(out[n] == regions[n] for n in ORACLE.SEGS) and all(getattr(w, n) == bytearray(regions[n]) for n in ORACLE.SEGS), 'an empty squad is left alone')
    return bad


def record_now():
    rows = []
    for case in cases_of():
        out = run_case(case)
        rows.append([*case, *[out[name] for name in ORACLE.SEGS], out['popped']])
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(json.dumps(rows).encode()).hexdigest(), 'sample': rows[:2] + rows[-2:]}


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
