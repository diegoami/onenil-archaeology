#!/usr/bin/env python3
"""T555: `0AB9:95B3`, `966F`, `01EF:23B9`, `0D49`, `3EE3` and `4743` run as machine code against plain models (F550)."""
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
    spec = importlib.util.spec_from_file_location(f't555_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['0AB9:95B3', '0AB9:966F', '01EF:23B9', '01EF:0D49', '01EF:3EE3', '01EF:4743', '232A:052F', '232A:0203', '232A:0F8B', '232A:099B', '232A:0EC4', '232A:0E60',
            '232A:0144', '232A:0098', '1B55:0E7A', '1B55:5CFB', '1B55:5CA9', '1B55:5DC7', '1B55:5D5D', '01EF:06A2', '1B55:44DC', '06E8:0000', '24BC:0203', '24BC:01C2',
            '24BC:048C', '24BC:042B', '24BC:0000', '26C9:0A12', '26C9:0BD2', '26C9:0B6D']
RUNS = {'95B3': 100, '966F': 300, '23B9': 600, '0D49': 900, '3EE3': 400, '4743': 400}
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


def case(routine, words, ds=(), patches=()):
    """patches: (region, offset, bytes)"""
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches))


def heap(variable, offset, raw):
    region, base = ORACLE.POINTERS[variable]
    return (region, (base + offset) & 0xFFFF, raw)


def stored_screen(rng):
    """a small stored screen (F542 item 1): start cell, rows, cells a row, then characters"""
    height, width = rng.randrange(1, 4), rng.randrange(1, 9)
    return w16(rng.randrange(1, 1900)) + bytes([height, width]) + bytes(rng.randrange(1, 255) for _ in range(height * width))


def keys_for(rng, last=1):
    keys = [rng.choice([2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 0x10, 0x102, 0x205, 0x10D, rng.randrange(16, 0x10000) | 0x20]) for _ in range(rng.choice([0, 0, 1, 2, 4, 9]))]
    keys = [k for k in keys if k & 0xFF not in (1, 0xCD)]
    return keys + [last | rng.choice([0, 0x100])]


def queue(keys, rng):
    return [(0xDE8E, w16(len(keys))), (0xDE90, b''.join(w16(k) for k in keys) + rng.randbytes(20 - 2 * len(keys))), (0xF872, w16(0xC8))]


def screens(rng, offsets):
    return [(at, stored_screen(rng)) for at in offsets]


def squad(rng, pids, full):
    words = [rng.choice(pids + [256, 512] * 8) for _ in range(20)] if full else [rng.choice([0, rng.choice(pids)]) for _ in range(20)]
    if not full:
        words[rng.randrange(20)] = 0
    return b''.join(w16(w) for w in words)


def case_0d49(rng):
    manager, club, pid = rng.choice([0, 1]), rng.randrange(1, 177), rng.randrange(1, 1000)
    pids = list(range(1, 300)) + [512]
    rec = 62 * (club - 1)
    patches = [heap(0xD7D2, 4, bytes([manager]))]
    full_squad, full_list = rng.random() < 0.3, rng.random() < 0.5
    patches.append(heap(0xD7C2, rec, squad(rng, pids, full_squad)))
    patches.append(heap(0xD7D2, 0x28 * manager + 0x30, squad(rng, pids, full_list)))
    if rng.random() < 0.5:
        patches += [heap(0xD7C2, rec + 40, b'\0\0'), heap(0xD7D2, 0x28 * manager + 0x30 + 40, b'\0\0')]
    staff = rng.randrange(1, 900)
    patches += [heap(0xD7C2, rec + 0x30, w16(staff)), heap(0xDCC8, 4 * staff + 2, bytes([rng.choice([0, 1, 16, 17, 33, 100, 255, rng.randrange(256)])]))]
    adults = rng.random()
    exact = rng.random() < 0.3
    for p in pids:
        patches.append(heap(0xD7BA, 8 * p + 1, bytes([17 if rng.random() > adults else rng.choice([18, 30, 255])])))
        patches.append(heap(0xD7BE, 15 * p + 0x0C, bytes([rng.choice([0, 1, 1, 200])])))
    if exact:                                   # exactly `limit - 1`, `limit` or `limit + 1` players under contract
        rating = rng.choice([1, 16, 17, 32, 33, 48, 49, 161, 0])
        target = (rating - 1) // 16 + 22 if rating else 22
        target += rng.choice([-1, 0, 0, 1])
        chosen = list(range(1, target + 1))
        first, second = chosen[:min(20, target)], chosen[min(20, target):]
        patches += [heap(0xD7C2, rec, b''.join(w16(first[i] if i < len(first) else 0) for i in range(20))),
                    heap(0xD7D2, 0x28 * manager + 0x30, b''.join(w16(second[i] if i < len(second) else 0) for i in range(20))),
                    heap(0xDCC8, 4 * staff + 2, bytes([rating]))]
        patches += [heap(0xD7BA, 8 * p + 1, b'\x12') for p in chosen] + [heap(0xD7BE, 15 * p + 0x0C, b'\1') for p in chosen]
    other = rng.choice([club, rng.randrange(1, 177), rng.randrange(256)])
    other_rec = (62 * (other - 1)) & 0xFFFF
    level = rng.choice([0, 1, 3, 6, rng.randrange(7), 7, 0x7F, 0x80, 0xFF])
    size = rng.choice([0, 14, 19])
    patches += [heap(0xD7BA, 8 * pid, bytes([other])), heap(0xD7C2, other_rec + 0x37, bytes([level])),
                heap(0xD7C2, other_rec + 0x32, bytes([rng.choice([(size - 1) & 0xFF, 13, 14, 18, 19, 20, 255])]))]
    name = rng.randbytes(rng.randrange(0, 12))
    start = rng.randrange(0, 0x1000)
    patches += [heap(0xD7A6, 2 * pid, w16(start) + w16(start + len(name))), heap(0xD7A2, start, name)]
    humans = [rng.choice([club, other, rng.randrange(1, 177)]), rng.choice([0, other, rng.randrange(1, 177)])]
    ds = [(0xDCB9 + manager, bytes([club])), (0xDCBA, bytes([rng.choice([humans[0], club])]))]
    if manager == 1:
        ds = [(0xDCBA, bytes([club])), (0xDCBB, bytes([humans[1]]))]
    else:
        ds = [(0xDCBA, bytes([club])), (0xDCBB, bytes([rng.choice(humans)]))]
    return case('0D49', [pid], ds, patches)


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs['95B3']):
        out.append(case('95B3', [rng.randrange(0x10000)], ds=((0x9A2A, bytes([rng.choice([0, 1, 0xFF])])),)))
    for _ in range(runs['966F']):
        club = rng.randrange(1, 177)
        ds = [*queue(keys_for(rng), rng), *screens(rng, (0x176C, 0x145E)), (0x0BEE, bytes([rng.choice([1, 2, 7, 8, rng.randrange(1, 9)])])), (0x0D91, bytes([rng.choice([0, 1])]))]
        out.append(case('966F', [club], ds, ()))
    for _ in range(runs['23B9']):
        club = rng.randrange(1, 177)
        first, second = rng.choice([0, rng.randrange(1, 900)]), rng.choice([0, rng.randrange(1, 900)])
        if rng.random() < 0.6:
            first, second = rng.randrange(1, 900), rng.randrange(1, 900)
        rating = rng.randrange(256)
        patches = [heap(0xD7C2, 62 * (club - 1) + 0x28, w16(first) + w16(second)), heap(0xDCC8, 4 * first + 2, bytes([rating])),
                   heap(0xDCC8, 4 * second + 2, bytes([rng.choice([rating, (rating + 1) & 0xFF, (rating - 1) & 0xFF, rng.randrange(256)])]))]
        ds = ((0xDCBA, bytes([rng.choice([club, 0, rng.randrange(1, 177)])])), (0xDCBB, bytes([rng.choice([0, 0, club])])))
        out.append(case('23B9', [club], ds, patches))
    for _ in range(runs['0D49']):
        out.append(case_0d49(rng))
    for name in ('3EE3', '4743'):
        for _ in range(runs[name]):
            manager, club = rng.choice([0, 1]), rng.choice([0, rng.randrange(1, 177)])
            flag = rng.choice([0, 1, 0xFF, 0x100])
            patches = [heap(0xD7D2, 4, bytes([manager])), heap(0xD7C2, (62 * (club - 1) + 0x37) & 0xFFFF, bytes([rng.choice([0, 1, 4, 5, 255, rng.randrange(8)])]))]
            ds = [(0xDCB9 + manager, bytes([club])), *queue(keys_for(rng), rng), *screens(rng, (0x4EDA, 0x6C12, 0x6C6C))]
            words = [flag]
            if name == '3EE3':
                week = rng.randrange(0, 52)
                ds.append((0xA26A + week, bytes([rng.choice([0, 0, 0, 1])])))
                words = [week, flag]
            out.append(case(name, words, ds, patches))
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


POPPED = {'95B3': 6, '966F': 6, '23B9': 4, '0D49': 4, '3EE3': 8, '4743': 6}
TEXTS = [(0x1B55, 0x5CE5), (0x01EF, 0x0D02), (0x01EF, 0x0D2F), (0x01EF, 0x3ECA)]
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


def decode_screen(w, at):
    """the stored screens of these cases hold characters only (F542 item 1)"""
    target, base = w.ptr(0xDD5C)
    d = w.ds
    start, height, width = d[at] | d[at + 1] << 8, d[at + 2], d[at + 3]
    for row in range(height):
        for col in range(width):
            cell = (base + 2 * (start - 1) + 160 * row + 2 * col) & 0xFFFF
            target[cell] = d[at + 4 + row * width + col]
            target[(cell + 1) & 0xFFFF] = 0


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '95B3':
        model.draw_95b3(w, words[0])
    elif routine == '966F':
        model.tactics_966f(w, words[0])
    elif routine == '23B9':
        model.better_second_23b9(w, words[0])
    elif routine == '0D49':
        model.gates_0d49(w, words[0])
    elif routine == '3EE3':
        model.results_3ee3(w, *words)
    else:
        model.tables_4743(w, words[0])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, regions = state_of(c)
    pointed = bytearray(ds)
    for at, (region, offset) in ORACLE.POINTERS.items():
        pointed[at:at + 4] = w16(offset) + w16(ORACLE.REGIONS[region])
    w = model.World(bytes(pointed), regions, ORACLE.POINTERS, decode_screen)
    w.texts = texts()
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', bytes(pointed), w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:4]} model {got[:4]}')
    if out['calls'] != w.calls:
        bad.append(f"calls {out['calls'][:4]} != {w.calls[:4]}")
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
        return run_case(c)

    def names(out):
        return [bytes.fromhex(x[1]).decode('latin-1') if x[0] == '0702' else x[0] for x in out['calls']]

    rng = random.Random(7)
    need(run(case('95B3', [5], ds=((0x9A2A, b'\0'),)))['calls'] == [['8D6F', 5]], 'with 9A2A 0 the panel is 8D6F')
    need(run(case('95B3', [5], ds=((0x9A2A, b'\1'),)))['calls'] == [['478C', 5]], 'else 478C')
    # the club 3's eight tactics: Down, Return, Escape
    out = run(case('966F', [3], ds=(*queue([6, 2, 1], rng), *screens(rng, (0x176C, 0x145E)), (0x0BEE, b'\1'), (0x0D91, b'\0'))))
    at = 62 * 2 + 0x39
    need([(i, v ^ state_of(case('966F', [3]))[1]['clubs'][i]) for i, v in out['clubs']] == [(at, 2)], 'Return flips the bit of the line, here the second')
    # the gates, one club of each kind
    def gates(full=False, players=0, rating=0, count=19, level=0, words=None, ds_more=()):
        patches = [heap(0xD7D2, 4, b'\0'), heap(0xD7C2, 0, b''.join(w16(7 if i < (20 if full else players) else 0) for i in range(20))),
                   heap(0xD7D2, 0x30, w16(7 if full else 0) * 20), heap(0xD7C2, 0x30, w16(5)), heap(0xDCC8, 22, bytes([rating])),
                   heap(0xD7BA, 57, bytes([30])), heap(0xD7BE, 15 * 7 + 0x0C, b'\5'), heap(0xD7BA, 8 * 9, b'\2'), heap(0xD7C2, 62 + 0x37, bytes([level])),
                   heap(0xD7C2, 62 + 0x32, bytes([count])), heap(0xD7A6, 18, w16(0) + w16(3)), heap(0xD7A2, 0, b'Bob')]
        if words is not None:
            patches.append(heap(0xD7C2, 0, b''.join(w16(w) for w in words)))
        return names(run(case('0D49', [9], ds=((0xDCB9, b'\1'), (0xDCBA, b'\1'), (0xDCBB, b'\0'), *ds_more), patches=patches)))
    need(gates(full=True) == ['You have a full squad'], 'both lists full')
    need(gates(players=19, rating=0) == ['0B1F'], '19 under contract is below 22')
    # a club's 20 words plus the manager's: 22 players under contract at rating 0
    need(gates(players=20) == ['0B1F'], 'twenty is below 22')
    need(gates(count=18) == ["Bob doesn't want to join you"], 'a computer club below its size refuses')
    need(gates(count=19) == ['0B1F'], 'at its size it sells')
    # twenty slots, no more: a free first slot counts, a free 21st does not; a word with a zero low byte is not free
    need(gates(full=True, words=[0] + [7] * 19) == ['Your chairman thinks you have enough players'], 'the first slot free: the next gate')
    need(gates(full=True, words=[7] * 20 + [0]) == ['You have a full squad'], 'the 21st word is not a slot')
    need(gates(full=True, words=[0x100] * 20) == ['You have a full squad'], 'a player number 256 fills a slot')
    need(gates(count=19, level=0xFF, ds_more=((0xA260, b'\x01\x14'),)) == ["Bob doesn't want to join you"], 'level FFh reads the byte before the table')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *[out[n] for n in ORACLE.REGIONS], out['calls'], out['popped']])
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
