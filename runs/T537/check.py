#!/usr/bin/env python3
"""T537: the staff screen and the eleven's averages run as machine code against plain models (F532)."""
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
    spec = importlib.util.spec_from_file_location(f't537_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:1D7E', '1B55:1E90', '1B55:1F46', '1B55:311E', '1B55:4E0C', '1B55:0EE3', '1B55:0EA2', '1B55:0E7A', '1B55:4F89', '24BC:0259', '24BC:04C0',
            '24BC:04FA', '26C9:0A67', '26C9:0B6D', '26C9:0C6F', '26C9:1986']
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

ENTRY = {'1D7E': (0x1D7E, True, 10), '1E90': (0x1E90, True, 10), '1F46': (0x1F46, True, 6), '311E': (0x311E, True, 6)}
RUNS = {'1D7E': 900, '1E90': 300, '1F46': 600, '311E': 600}
_BASE = []
_IMAGE = {}


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for name, (at, seg) in ORACLE.REGIONS.items():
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


def word_text(rng, most):
    return bytes(rng.choice(b'abcDEf .') for _ in range(rng.randrange(1, most + 1)))


def staff_entry(rng, entry):
    """one staff entry: rating and role, surname, initial and nationality"""
    role = rng.choice([0, 1, 1, 2, 3, 4, 5, rng.randrange(256)])
    rating = rng.choice([0, 1, 8, 9, 16, 17, 175, 176, 177, 255, rng.randrange(256)])
    return [('staff', 4 * entry + 2, bytes([rating, role])), ('people', 11 * entry, pascal(word_text(rng, 9))),
            ('initials', entry, bytes([rng.choice(b'ABCDEFG')])), ('home', entry, bytes([rng.randrange(40)]))]


def quality_tables(rng):
    """the words of quality and the table of which word each step takes"""
    patches = [(0x0FE0, rng.randbytes(1) + bytes(rng.randrange(1, 60) for _ in range(120)))]
    for i in range(60):
        patches.append((0x8A0C + 16 * i, pascal(word_text(rng, 15 if rng.random() < 0.2 else 8))))
    return patches


def squad(rng, club):
    ids = [rng.choice([0, rng.randrange(1, 900), rng.randrange(1, 900), rng.randrange(1, 900)]) for _ in range(11)]
    patches = [('clubs', 62 * (club - 1), b''.join(w16(p) for p in ids))]
    for p in ids + [0]:
        row = bytearray(rng.randbytes(15))
        row[6] = rng.choice([0, 1, 31, 32, 33, 127, 128, 200, rng.randrange(256)])
        row[7] = rng.choice([0, 1, 100, 127, 128, 255, rng.randrange(256)])
        row[8] = rng.choice([0, 1, 100, 127, 128, 100, 100, 100])
        row[0x0B] = rng.choice([0, 0, 0, 1, 2, 4, 0x20, 0x40, 0x80, rng.randrange(256)])
        eight = bytearray(rng.randbytes(8))
        eight[1] = rng.choice([14, 16, 17, 18, 19, 25, rng.randrange(256)])
        eight[5] = rng.choice([0, 1, 4, 7, 50, rng.randrange(256)])
        patches += [('p15', 15 * p, bytes(row)), ('p8', 8 * p, bytes(eight))]
    return patches


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    tables = [tuple(quality_tables(rng)) for _ in range(8)]
    for routine in ('1D7E', '1E90'):
        for _ in range(runs.get(routine, 0)):
            entry = rng.choice([1, 2, 0x3BE, 500, rng.randrange(1, 900)])
            ds = list(rng.choice(tables)) + [(0xDCD8, bytes([rng.choice([9, 9, 0, 1])]))]
            out.append(case(routine, [entry, rng.choice([3, 10, 24, 0x105]), rng.choice([2, 0x35, 0x50])], ds, staff_entry(rng, entry)))
    for _ in range(runs.get('1F46', 0)):
        club = rng.randrange(1, 177)
        entries = [rng.choice([0, rng.randrange(1, 900), rng.randrange(1, 900), 0x3BE]) for _ in range(5)]
        patches = [('clubs', 62 * (club - 1) + 0x28, b''.join(w16(e) for e in entries)), ('clubs', 62 * (club - 1) + 0x37, bytes([rng.choice([0, 1, 4, 0xFF])])),
                   ('names', 16 * club - 0x10, pascal(word_text(rng, 14)))]
        for e in entries:
            if e:
                patches += staff_entry(rng, e)
        ds = list(rng.choice(tables)) + [(0xDCD8, bytes([rng.choice([9, 0])])), (0xDCBA, bytes([rng.choice([club, 200]), rng.choice([club, 201])]))]
        out.append(case('1F46', [club], ds, patches))
    for _ in range(runs.get('311E', 0)):
        club = rng.randrange(1, 177)
        out.append(case('311E', [club], [(0xD1D4, rng.randbytes(8))], squad(rng, club)))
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
    if routine == '1D7E':
        model.quality_1d7e(w, words[0], words[1], words[2])
    elif routine == '1E90':
        model.name_1e90(w, words[0], words[1], words[2])
    elif routine == '1F46':
        model.staff_1f46(w, words[0])
    else:
        model.averages_311e(w, words[0])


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
    if json.loads(json.dumps(out['calls'])) != json.loads(json.dumps(w.calls)):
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
