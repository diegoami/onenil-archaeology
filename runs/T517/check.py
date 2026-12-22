#!/usr/bin/env python3
"""T517: six helpers of segment 1B55 run as machine code against plain models (F512)."""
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
    spec = importlib.util.spec_from_file_location(f't517_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:4F89', '1B55:0EE3', '1B55:7777', '1B55:7541', '1B55:7688', '1B55:0E7A', '1B55:0EA2', '1B55:12B1', '1B55:11C2', '1B55:142B', '1B55:1334',
            '1B55:4EBF', '24BC:0259', '24BC:0203', '26C9:0B53', '26C9:0B6D', '26C9:0BD2']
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

ENTRY = {'4F89': (0x4F89, 6), '0EE3': (0x0EE3, 10), '7777': (0x7777, 10), '12B1': (0x12B1, 8), '142B': (0x142B, 8), '4EBF': (0x4EBF, 6)}
RUNS = {'4F89': 700, '0EE3': 400, '7777': 1500, '12B1': 700, '142B': 1200, '4EBF': 500}
_BASE = []


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for at, seg in ((0xD7BA, 0x3900), (0xD7BE, 0x3D00), (0xD7C2, 0x4100), (0xD7B2, 0x4500), (0xDD5C, 0x4900)):
            ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


_IMAGE = {}


def cs_text(at):
    """the Pascal string of the code segment 1B55 at `at` (none here is longer than the copy the routine makes)"""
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
    return bytes(rng.choice(b'ABCDEFGH  .') for _ in range(rng.randrange(most + 1)))


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('4F89', 0)):
        pid = rng.choice([0, 1, 2, 500, 899, rng.randrange(900)])
        row = bytearray(rng.randbytes(15))
        row[8] = rng.choice([0, 1, 2, 100, 127, 128, 200, 255])
        row[0x0B] = rng.choice([0, 0, 1 << rng.randrange(8), rng.randrange(256), 0x55, 0x5A])
        out.append(case('4F89', [pid], [], [('p15', 15 * pid, bytes(row))]))
    for _ in range(runs.get('4EBF', 0)):
        pid = rng.randrange(900)
        row = bytearray(rng.randbytes(8))
        row[1] = rng.choice([0, 20, 21, 22, 30, rng.randrange(256)])
        out.append(case('4EBF', [pid], [], [('p8', 8 * pid, bytes(row))]))
    for _ in range(runs.get('0EE3', 0)):
        club = rng.choice([0, 1, 2, 15, 16, 17, 100, 250, rng.randrange(1, 260)])
        other = rng.choice([0, 1, 200])
        ds = [(0xDCBA, bytes([rng.choice([club & 0xFF, other]), rng.choice([club & 0xFF, 0, other])])), (0xDD64, rng.randbytes(2))]
        patches = [('clubs', 62 * (max(club, 1) - 1) + 0x37, bytes([rng.choice([0, 1, 2, 3, 4, 0x7F, 0x80, 0xFF, rng.randrange(256)])]))]
        out.append(case('0EE3', [club, rng.randrange(65536), rng.randrange(65536)], ds, patches))
    for _ in range(runs.get('7777', 0)):
        club = rng.choice([1, 2, 3, 100, 176])
        ids = rng.sample(range(1, 900), 11)
        holes = rng.choice([0, 0, 1, 2, 5, 11])
        for i in rng.sample(range(11), holes):
            ids[i] = 0
        if rng.random() < 0.1:
            ids[rng.randrange(11)] = ids[rng.randrange(11)]                       # the same player twice
        spread = rng.choice([1, 2, 4, 14, 16, 255])
        patches = [('list', 2 * i, w16(pid)) for i, pid in enumerate(ids)]
        patches += [('p8', 8 * pid + 6, bytes([rng.randrange(spread + 1)])) for pid in ids + [0]]
        human = rng.random() < 0.5
        ds = [(0xDCBA, bytes([club if human and rng.random() < 0.5 else 250, club if human else 251]))]
        out.append(case('7777', [ORACLE.REGIONS['list'][1], 0, club], ds, patches))
    for routine in ('12B1', '142B'):
        for _ in range(runs.get(routine, 0)):
            kind = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0xFF, rng.randrange(256)])
            week = rng.choice([8, 10, 12, 14, 18, 20, 22, 23, 25, 27, 29, 31, 33, 35, 37, 39, 41, 43, 46, 48, 51, 53, 57, rng.randrange(61), rng.randrange(256)])
            words = [ORACLE.REGIONS['out'][1], 0x40, rng.choice([0, 0, 0x100]) | kind, rng.choice([0, 0, 0x100]) | week]
            at = (0x0F30 + 16 * MODEL.signed8(kind)) & 0xFFFF
            ds = [(at, pascal(word_text(rng, rng.choice([3, 10, 15, 25]))))]
            ds += [((0x8826 + 8 * week) & 0xFFFF, pascal(word_text(rng, 7)))]
            ds += [((0xA26A + week) & 0xFFFF, bytes([rng.choice([kind, kind, 5, 5, 6, 0, rng.randrange(256)])]))]
            if routine == '142B' and rng.random() < 0.35:                  # a European week: the leg names of `1334`
                kind, week = rng.choice([6, 7, 8]), rng.choice([0x16, 0x17, 27, 33, 39, 43, 48, 53, 57, 28])
                words = [ORACLE.REGIONS['out'][1], 0x40, kind, week]
                ds = [((0x0F30 + 16 * kind) & 0xFFFF, pascal(word_text(rng, 8))), (0x8826 + 8 * week, pascal(word_text(rng, 5))), (0xA26A + week, b'\x05')]
            out.append(case(routine, words, ds))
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
        ds, regions = state_of(c)
        out = machine_of().run(ENTRY[c[0]][0], list(c[1]), ds, regions)
        out['ds'] = changes(ds, out['ds'])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '4F89':
        return model.available_4f89(w, words[0])
    if routine == '4EBF':
        return model.value_4ebf(w, words[0])
    if routine == '0EE3':
        model.club_name_0ee3(w, words[0], words[1], words[2])
    elif routine == '7777':
        model.sort_7777(w, words[2])
    else:
        text = (model.title_12b1 if routine == '12B1' else model.label_142b)(w, cs_text, words[2], words[3])
        w.r['out'][words[1]:words[1] + 1 + len(text)] = bytes([len(text)]) + text
    return None


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, regions = state_of(c)
    w = model.World(ORACLE, ds, regions)
    try:
        value = run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if out['calls'] != w.calls:
        bad.append(f"calls {out['calls']} != {w.calls}")
    if value is not None and (out['ax'] & (0xFF if c[0] == '4F89' else 0xFFFF)) != value:
        bad.append(f"AX {out['ax']:04X} != {value}")
    if out['popped'] != ENTRY[c[0]][1]:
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

    def after(c, name):
        ds, regions = state_of(c)
        out = run(c)
        data = bytearray({'ds': ds, **regions}[name])
        for i, value in out[name]:
            data[i] = value
        return data, out

    def player(energy, status, pid=7):
        return run(case('4F89', [pid], [], [('p15', 15 * pid + 8, bytes([energy])), ('p15', 15 * pid + 0x0B, bytes([status]))]))['ax'] & 0xFF

    need(player(100, 0, 0) == 1, 'no player is not available')
    for energy, out in ((0, 1), (1, 0), (127, 0), (128, 1), (255, 1)):
        need(player(energy, 0) == out, f'energy {energy}')
    for bit in range(8):
        need(player(100, 1 << bit) == int(bit + 1 in (8, 6, 2, 3)), f'status bit {bit + 1}')

    def value(a, b, age, pid=3):
        return run(case('4EBF', [pid], [], [('p8', 8 * pid + 1, bytes([age])), ('p8', 8 * pid + 3, bytes([a])), ('p8', 8 * pid + 5, bytes([b]))]))['ax']

    for a, b, age, want in ((20, 11, 30, 1), (11, 20, 30, 0xFFFF), (10, 13, 30, 0xFFFD), (10, 13, 20, 0x7FFE), (10, 13, 21, 0xFFFD), (15, 8, 20, 3), (8, 0, 30, 0)):
        need(value(a, b, age) == want, f'the value of {a} less {b} at {age}')
    out = run(case('0EE3', [0, 2, 3], [], []))
    need(len(out['calls']) == 1, 'the club 0 only clears the cells')
    out = run(case('0EE3', [5, 2, 3], [(0xDCBA, b'\x05\x00')], [('clubs', 62 * 4 + 0x37, b'\x02')]))
    need(len(out['calls']) == 2 and after(case('0EE3', [5, 2, 3], [(0xDCBA, b'\x05\x00')], []), 'ds')[0][0xDD64] == 0x0F, 'a human club is drawn in 0Fh')

    def lineup(places, human, holes=()):
        """the list of eleven ids whose byte +6 is places[i]; returns the ids after the sort and each id's byte +6"""
        ids = [0 if i in holes else 10 + i for i in range(11)]
        patches = [('list', 2 * i, w16(pid)) for i, pid in enumerate(ids)] + [('p8', 8 * pid + 6, bytes([places[i]])) for i, pid in enumerate(ids) if pid]
        c = case('7777', [ORACLE.REGIONS['list'][1], 0, 3], [(0xDCBA, bytes([3 if human else 9, 250]))], patches + [('p8', 6, b'\x00')])
        data, _ = after(c, 'list')
        p8 = after(c, 'p8')[0]
        order = [data[2 * i] | data[2 * i + 1] << 8 for i in range(11)]
        return order, [p8[8 * pid + 6] for pid in order]

    places = [3, 1, 2, 1, 3, 2, 1, 4, 0, 2, 3]
    order, kept = lineup(places, True)
    need(order == [18, 11, 13, 16, 12, 15, 19, 10, 14, 20, 17] and kept == sorted(places), f'a human list keeps the order of equals: {order} {kept}')
    order, kept = lineup(places, False)
    need(kept == sorted(places) and sorted(order) == list(range(10, 21)), f'a computer list is sorted: {order} {kept}')
    order, _ = lineup(places, True, holes=(0, 4))
    need(order[-2:] == [0, 0], f'holes go to the end: {order}')

    def label(routine, kind, week, name, table=0, extra=()):
        at = (0x0F30 + 16 * kind) & 0xFFFF
        ds = [(at, pascal(name)), ((0x8826 + 8 * week) & 0xFFFF, pascal(b'R3')), ((0xA26A + week) & 0xFFFF, bytes([table])), *extra]
        data, _ = after(case(routine, [ORACLE.REGIONS['out'][1], 0x40, kind, week], ds), 'out')
        return bytes(data[0x41:0x41 + data[0x40]])

    need(label('12B1', 7, 48, b'CUP') == b'CUP Final', f"the cup's final: {label('12B1', 7, 48, b'CUP')}")
    need(label('12B1', 1, 48, b'CUP') == b'CUP ', 'a kind other than 7 has no final')
    need(label('12B1', 1, 8, b'A' * 30) == b'A' * 30, 'a title is cut at 30')
    need(label('142B', 2, 5, b'CUP') == b'CUP', f"no round of another kind: {label('142B', 2, 5, b'CUP')}")
    need(label('142B', 2, 5, b'CUP', table=2) == b'CUP R3', 'the round of this kind')
    need(label('142B', 7, 0x21, b'EURO', table=5) == b'EURO QF L#2', f"a European leg: {label('142B', 7, 0x21, b'EURO', table=5)}")
    need(label('142B', 6, 0x39, b'EC', table=5) == b'EC Final' and label('142B', 6, 0x30, b'EC', table=5) == b'EC Group', 'the kind 6')
    need(label('142B', 8, 0x30, b'EC', table=5) == b'EC Final L#1', 'a second-leg final')
    need(label('142B', 7, 0x16, b'EC', table=5) == b'EC R3', 'a week up to 22 takes the round table')
    need(label('142B', 1, 5, b'ABCDEFGHIJKLMNOPQRSTUVWXY') == b'ABCDEFGHIJKLMNOPQRST', 'a label is cut at 20')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['popped'], out['ax']])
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
