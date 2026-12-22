#!/usr/bin/env python3
"""T521: the player panel's routines run as machine code against plain models (F516)."""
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
    spec = importlib.util.spec_from_file_location(f't521_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['0AB9:8973', '0AB9:8B0B', '0AB9:8A62', '0AB9:8A0F', '1998:0B9E', '1B55:5634', '1B55:4C4A', '1B55:4D0C', '1B55:4DC2', '1B55:724A', '1B55:44DC', '1B55:4B4A',
            '1B55:4F89', '1B55:4F05', '1B55:4E81', '232A:039D', '232A:041B', '232A:0283', '232A:07C9', '24BC:034B', '24BC:0259', '24BC:01C2', '24BC:04C0', '26C9:0C6F',
            '26C9:190A', '26C9:0A2A', '26C9:0A67']
RUNS = {'8973': 400, '8B0B': 700, '0B9E': 500, '4C4A': 900, '4D0C': 400, '4DC2': 200}
SEED = 1
DS = ORACLE.DS_SEG
TEXTS = [(0x0AB9, 0x8A02), (0x0AB9, 0x8A53), (0x1B55, 0x4C2D), (0x1B55, 0x4C38)]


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
    """one random state: each case patches the bytes it is about"""
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytes(ORACLE.LISTING.data_bytes(0, 0x10000))
        _BASE.append((ds, {name: rng.randbytes(0x10000) for name in ORACLE.REGIONS}))
    return _BASE[0]


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def heap(variable, offset, raw):
    region, base = ORACLE.POINTERS[variable]
    return (region, (base + offset) & 0xFFFF, raw)


def case(routine, words, ds=(), patches=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches))


def player(rng, pid):
    """the player's two records and his club: (patches, club)"""
    club = rng.randrange(1, 177)
    position = rng.choice([0, 0, 1, 2, 3, 4, 7, 8, 10, 11, rng.randrange(14)])
    first = rng.choice([0, 0, position, rng.randrange(14)])
    age = rng.choice([15, 17, 18, 25, 40])
    rating = rng.choice([0, 0x3E, 0xFF, rng.randrange(256)])
    fitness = rng.choice([0, 1, 100, 127, 128, 255, rng.randrange(256)])
    form = rng.choice([0, 1, 31, 32, 127, 128, 255, rng.randrange(256)])
    flags = rng.choice([0, 0, 0, 1, 2, 4, 8, 16, 32, 64, 128, rng.randrange(256)])
    p8 = bytes([club, age, rng.randrange(256), rng.randrange(256), rating, rng.randrange(256), position, first])
    p15 = bytearray(rng.randbytes(15))
    p15[6], p15[8], p15[0x0B] = form, fitness, flags
    return [heap(0xD7BA, 8 * pid, p8), heap(0xD7BE, 15 * pid, bytes(p15))], club


def line_up(rng, pid, club):
    """the club's first eleven words with the player at a place or not"""
    words = [rng.choice([rng.randrange(400), 0]) for _ in range(12)]
    words = [w if w != pid else 0 for w in words]
    place = rng.choice([0, 1, 11, 12, rng.randrange(1, 12)])
    if place:
        words[place - 1] = pid
    return heap(0xD7C2, 62 * (club - 1), b''.join(w16(w) for w in words))


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    pid_of = lambda: rng.randrange(1, 400)
    place = lambda: (rng.choice([1, 14, 23, rng.randrange(1, 26)]), rng.choice([10, 19, rng.randrange(1, 80)]))
    for _ in range(runs['8973']):
        pid = pid_of()
        patches, club = player(rng, pid)
        other = rng.choice([club, rng.randrange(1, 177), 0, club + 256])
        out.append(case('8973', [pid], ds=((0xD6E6, w16(other)),), patches=(*patches, line_up(rng, pid, club))))
    for _ in range(runs['8B0B']):
        pid, man = rng.sample(range(1, 400), 2)
        patches, club = player(rng, pid)
        patches += player(rng, man)[0] + [line_up(rng, pid, club), heap(0xD7C2, 62 * (club - 1) + 0x39, bytes([rng.randrange(256)]))]
        match = rng.choice([0, 1, 1, 0xFF])
        home = rng.choice([club, club + 1])
        ds = [(0x0D91, bytes([match])), (0xD6E6, w16(home)), (0xDD64, rng.randbytes(4))]
        for slot in range(0, 23):
            ds.append((25 * slot + 0xCD03, w16(rng.choice([0, 1, 1, rng.randrange(0x10000)]))))
            ds.append((25 * slot + 0xCCEF + 0x14, w16(man)))
        name = rng.randbytes(rng.randrange(0, 12))
        start = rng.randrange(0, 0x1000)
        patches += [heap(0xD7A6, 2 * man, w16(start) + w16(start + len(name))), heap(0xD7A2, start, name)]
        out.append(case('8B0B', [pid], ds, patches))
    for _ in range(runs['0B9E']):
        goals = rng.choice([0, 1, 2, 3, 99, 100, 255, rng.randrange(1000), 0xFFFF])
        games = rng.choice([0, 1, 2, 3, 7, 100, rng.randrange(1, 300), 0xFFFF])
        row, col = place()
        out.append(case('0B9E', [rng.choice([0, 1, 9, 0x100]), goals, games, row, col], ds=((0xDD64, rng.randbytes(2)),)))
    for _ in range(runs['4C4A']):
        pid = rng.choice([0, *[pid_of()] * 9])
        patches, _ = player(rng, pid)
        if pid and rng.random() < 0.5:          # an available player, so that place and form decide the word
            flags = rng.choice([0, 1, 8, 16, 64]) & ~0xA6
            patches += [heap(0xD7BA, 8 * pid + 1, bytes([rng.choice([18, 25])])), heap(0xD7BA, 8 * pid + 4, bytes([rng.randrange(80, 256)])),
                        heap(0xD7BA, 8 * pid + 6, bytes([rng.choice([0, 1, 3, 4, 7, 8, 10, 11, rng.randrange(14)])])),
                        heap(0xD7BE, 15 * pid + 8, bytes([rng.randrange(1, 128)])), heap(0xD7BE, 15 * pid + 0x0B, bytes([flags]))]
        row, col = place()
        out.append(case('4C4A', [pid, row, col], ds=((0xDD64, rng.randbytes(2)),), patches=patches))
    for _ in range(runs['4D0C']):
        value = rng.choice([-32768, -51, -50, -49, -1, 0, 19, 20, 39, 40, 79, 80, 149, 150, 299, 300, 32767, rng.randrange(-400, 400)])
        row, col = place()
        out.append(case('4D0C', [value, row, col]))
    for _ in range(runs['4DC2']):
        pid = pid_of()
        patches, _ = player(rng, pid)
        out.append(case('4DC2', [pid], patches=(*patches, heap(0xD7A2, pid, bytes([rng.choice([0, 5, 6, 127, 128, 255, rng.randrange(256)])])))))
    return out


def state_of(c):
    ds, regions = base_state()
    ds = bytearray(ds)
    regions = {name: bytearray(data) for name, data in regions.items()}
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for region, at, raw in c[3]:
        regions[region][at:at + len(raw)] = raw
    return bytes(ds), {name: bytes(data) for name, data in regions.items()}


POPPED = {'8973': 4, '8B0B': 4, '0B9E': 14, '4C4A': 10, '4D0C': 10, '4DC2': 6}
_OUT = {}
_MACHINE = []
_TEXTS = {}


def texts():
    if not _TEXTS:
        image = ORACLE.image()
        for seg, off in TEXTS:
            n = image[seg * 16 + off]
            _TEXTS[(seg, off)] = bytes(image[seg * 16 + off + 1 + i] for i in range(n))
    return _TEXTS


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
    if c not in _OUT:
        ds, regions = state_of(c)
        out = machine_of().run(c[0], ds, regions, list(c[1]))
        out['ds'] = changes(out['pointers'], out['ds'])
        del out['pointers']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '8973':
        w.ax = model.side_slot_8973(w, words[0])
    elif routine == '8B0B':
        model.instructions_8b0b(w, words[0])
    elif routine == '0B9E':
        model.average_0b9e(w, *words)
    elif routine == '4C4A':
        model.rating_4c4a(w, *words)
    elif routine == '4D0C':
        model.band_4d0c(w, *words)
    else:
        model.look_4dc2(w, words[0])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, regions = state_of(c)
    pointed = bytearray(ds)
    for at, (region, offset) in ORACLE.POINTERS.items():
        pointed[at:at + 4] = w16(offset) + w16(ORACLE.REGIONS[region])
    w = model.World(bytes(pointed), regions, ORACLE.POINTERS, texts())
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', bytes(pointed), w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:4]} model {got[:4]}')
    if w.ax is not None and out['ax'] != w.ax:
        bad.append(f"AX {out['ax']} != {w.ax}")
    if out['df'] != w.df:
        bad.append(f"the direction flag is {out['df']}, not {w.df}")
    if out['popped'] != POPPED[c[0]]:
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
        out = run_case(c)
        ds, regions = state_of(c)
        screen = bytearray(regions['screen'])
        for at, value in out['screen']:
            screen[at] = value
        return screen, out

    def text(screen, row, col, n):
        at = 160 * row + 2 * col - 162
        return bytes(screen[at:at + 2 * n:2])

    for goals, games, want in ((0, 5, b'0.00'), (7, 3, b'2.33'), (1, 20, b'0.05'), (5, 0, b'5.00')):
        screen, _ = run(case('0B9E', [1, goals, games, 2, 40]))
        need(text(screen, 2, 41 - len(want), len(want)) == want, f'the average of {goals} in {games}')
    screen, _ = run(case('0B9E', [0, 1, 2, 2, 40]))
    need(text(screen, 2, 35, 6) == b'(0.50)', 'brackets for the first position 0')
    for value, band in ((-51, 1), (-50, 2), (0, 3), (20, 4), (40, 5), (80, 6), (150, 7), (300, 8)):
        screen, _ = run(case('4D0C', [value, 3, 5]))
        at = 160 * 3 + 2 * 5 - 162
        attributes = screen[at + 1:at + 19:2]
        need(attributes[:band] == b'\x70' * band and attributes[band] != 0x70, f'the band of {value} is {band}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *[out[n] for n in ORACLE.REGIONS], out['popped'], *([out['ax']] if c[0] in ('8973', '4DC2') else [])])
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
