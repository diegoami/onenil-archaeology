#!/usr/bin/env python3
"""T547: `232A:052F`, `099B`, `041B`, `07C9`, `039D` and `0203` run as machine code, with what they call, against plain models (F542)."""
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
    spec = importlib.util.spec_from_file_location(f't547_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['232A:052F', '232A:099B', '232A:041B', '232A:07C9', '232A:039D', '232A:0203', '232A:0869', '24BC:0000', '24BC:0277', '24BC:034B',
            '24BC:0C17', '24BC:0C58', '24BC:098F', '24BC:01C2', '26C9:0B6D', '26C9:190A', '26C9:1827']
RUNS = {'052F': 600, '099B': 400, '041B': 500, '07C9': 500, '039D': 500, '0203': 300}
SEED = 1
DS, SCREEN, DATA = ORACLE.DS_SEG, ORACLE.SCREEN, ORACLE.DATA
POINTER, STRING, PICTURE = 0xC000, 0xC100, 0x0200      # the screen's pointer variable (in DS), a string and a picture (in DATA)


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
    if not _BASE:
        rng = random.Random(SEED)
        _BASE.append((bytes(ORACLE.LISTING.data_bytes(0, 0x10000)), rng.randbytes(0x10000), rng.randbytes(0x10000)))
    return _BASE[0]


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def picture_of(rng):
    """a stored screen: start cell, height, width and rows of tokens that fill each row exactly"""
    height, width = rng.randrange(1, 6), rng.choice([0, 1, 2, rng.randrange(1, 81)])
    out = bytearray(w16(rng.choice([1, 2, 81, rng.randrange(1, 2000)])) + bytes([height, width]))
    for _ in range(height):
        left = width
        while left:
            for _ in range(rng.choice([0, 0, 0, 1, 2])):
                out += bytes([0xFF, rng.randrange(256)])
            if rng.random() < 0.25:
                n = rng.randrange(0, min(left, 255) + 1)
                if n == left or n < left:
                    out += bytes([0, n])
                    left -= n
            else:
                out.append(rng.randrange(1, 255))
                left -= 1
    return bytes(out)


def string_of(rng):
    return rng.randbytes(rng.choice([0, 1, 2, rng.randrange(40), 255]))


def case(routine, words, ds=(), data=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(data))


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    pointer = lambda: rng.choice([0, 2, 0x1000, 0xF000, rng.randrange(0x10000)])
    for _ in range(runs['052F']):
        at = pointer()
        out.append(case('052F', [DATA, PICTURE, DS, POINTER], ds=((POINTER, w16(at) + w16(SCREEN)),), data=((PICTURE, picture_of(rng)),)))
    for name in ('041B', '039D'):
        for _ in range(runs[name]):
            string = string_of(rng)
            col = rng.choice([1, 2, 80, rng.randrange(1, 81), rng.randrange(0x10000)])
            row = rng.choice([1, 24, rng.randrange(1, 26), rng.randrange(0x10000)])
            words = [DATA, STRING, row, col, DS, POINTER]
            if name == '041B':
                words = [rng.randrange(0x10000), *words]
            out.append(case(name, words, ds=((POINTER, w16(pointer()) + w16(SCREEN)), (0xDD64, rng.randbytes(2))), data=((STRING, bytes([len(string)]) + string),)))
    for _ in range(runs['0203']):
        row, col = rng.choice([1, rng.randrange(1, 26), rng.randrange(0x10000)]), rng.choice([1, rng.randrange(1, 81), rng.randrange(0x10000)])
        count = rng.choice([0, 1, 2, rng.randrange(81), rng.randrange(300)])
        out.append(case('0203', [row, col, count], ds=((0xDD5C, w16(pointer()) + w16(SCREEN)),)))
    for i in range(runs['07C9']):
        value = [0, 1, 9, 10, 99999, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x80000001, 1000000000][i] if i < 10 else rng.choice([rng.randrange(1 << 32), rng.randrange(1000), (-rng.randrange(1000)) & 0xFFFFFFFF])
        dest = rng.randrange(0x100, 0xC000)
        out.append(case('07C9', [DS, dest, value >> 16, value]))
    for _ in range(runs['099B']):
        keys = [rng.choice([0xCD, 0xCD, 0x1CD, 0xFFCD]) for _ in range(rng.choice([0, 0, 1, 2, 3, 9]))] + [rng.choice([0, 1, 0x1B, 0x0D, 0x100, 0xCC, 0xCE, 0x1CE, rng.randrange(0x10000)])]
        queued = rng.random() < 0.85
        ds = [(0xF872, w16(rng.choice([0, 0xC7, 0xC8, 0xC9, 0x1C8, rng.randrange(0x10000)]))), (0xF918 + 7, b'\0'), (0xDE88, rng.randbytes(4))]
        if queued:
            waiting = keys + [rng.randrange(0x10000) for _ in range(rng.choice([0, 0, 10 - len(keys)]))]
            ds += [(0xDE8C, w16(rng.randrange(0x10000))), (0xDE8E, w16(len(waiting))), (0xDE90, b''.join(w16(k) for k in waiting) + rng.randbytes(20 - 2 * len(waiting)))]
        else:
            key = rng.choice([1, 0x1B, 0x0D, rng.randrange(1, 0xCD)])
            ds += [(0xDE8C, w16(key)), (0xDE8E, w16(0))]
        out.append(case('099B', [], ds=tuple(ds)))
    return out


def state_of(c):
    ds, screen, data = base_state()
    ds, data = bytearray(ds), bytearray(data)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for at, raw in c[3]:
        data[at:at + len(raw)] = raw
    return bytes(ds), screen, bytes(data)


POPPED = {'052F': 12, '041B': 18, '039D': 16, '0203': 10, '07C9': 8, '099B': 4}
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
    if c not in _OUT:
        ds, screen, data = state_of(c)
        out = machine_of().run(c[0], ds, screen, data, list(c[1]))
        out['ds'] = changes(ds, out['ds'])
        out['screen'] = changes(screen, out['screen'])
        out['data'] = changes(data, out['data'])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '052F':
        model.decode_052f(w, w.word(w.ds, words[3]), words[1])
    elif routine == '041B':
        model.print_041b(w, w.word(w.ds, words[6]), words[4], words[3], words[2], words[0])
    elif routine == '039D':
        model.print_039d(w, w.word(w.ds, words[5]), words[3], words[2], words[1])
    elif routine == '0203':
        model.bar_0203(w, *words)
    elif routine == '07C9':
        model.number_07c9(w, words[2] << 16 | words[3], words[1])
    else:
        model.read_099b(w)


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, screen, data = state_of(c)
    w = model.World(ds, screen, data)
    try:
        run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), ('screen', screen, w.screen), ('data', data, w.data)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:4]} model {got[:4]}')
    if out['calls'] != w.calls:
        bad.append(f"calls {out['calls']} != {w.calls}")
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
        ds, screen, data = (bytearray(b) for b in state_of(c))
        for buf, name in ((ds, 'ds'), (screen, 'screen'), (data, 'data')):
            for at, value in out[name]:
                buf[at] = value
        return ds, screen, data, out

    # a run repeats the last cell and leaves its attribute current
    block = w16(1) + bytes([1, 4, 0xFF, 0x1F, 0x41, 0xFF, 0x70, 0x42, 0, 1, 0x43])
    _, screen, _, _ = run(case('052F', [DATA, PICTURE, DS, POINTER], ds=((POINTER, w16(0) + w16(SCREEN)),), data=((PICTURE, block),)))
    need(bytes(screen[:8]) == bytes([0x41, 0x1F, 0x42, 0x70, 0x42, 0x70, 0x43, 0x70]), f'the decoded cells {bytes(screen[:8]).hex()}')
    ds, screen, _, _ = run(case('041B', [0x2E, DATA, STRING, 2, 3, DS, POINTER], ds=((POINTER, w16(0) + w16(SCREEN)), (0xDD64, b'\x07\x07')), data=((STRING, b'\x02HI'),)))
    need(bytes(screen[164:168]) == b'H\x2eI\x2e' and ds[0xDD64:0xDD66] == b'\x2e\x00', '041B writes at row 2, column 3 in the colour given and keeps it')
    ds, _, _, _ = run(case('07C9', [DS, 0x4000, 0x8000, 0]))
    need(bytes(ds[0x4000:0x400C]) == b'\x0b-2147483648', 'the lowest number')
    for f872, calls in ((0xC8, []), (0, ['126D', '126D'])):
        keys = w16(0xCD) + w16(0x1CD) + w16(0x1B)
        ds, _, _, out = run(case('099B', [], ds=((0xF872, w16(f872)), (0xF918 + 7, b'\0'), (0xDE8C, w16(0)), (0xDE8E, w16(3)), (0xDE90, keys + bytes(14)))))
        need(out['calls'] == calls and ds[0xDE88:0xDE8A] == w16(0x1B) and ds[0xDE8E:0xDE90] == w16(0), f'two CDh keys are taken and passed over (F872 {f872:X}): {out["calls"]}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['screen'], out['data'], out['calls'], out['popped']])
    text = json.dumps(rows)
    rows = json.loads(text)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(text.encode()).hexdigest(), 'sample': [rows[600], rows[-1]]}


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
