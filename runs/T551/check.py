#!/usr/bin/env python3
"""T551: `232A:0EC4`, `0283`, `030C`, `06E5`, `0795`, `0F8B`, `0507`, `0783` and `11E3` run as machine code, with what they call, against plain models (F546)."""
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
    spec = importlib.util.spec_from_file_location(f't551_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['232A:0EC4', '232A:0283', '232A:030C', '232A:06E5', '232A:0795', '232A:0F8B', '232A:0507', '232A:0783', '232A:11E3', '232A:0E60', '232A:04A1', '232A:026C',
            '232A:0555', '232A:099B', '232A:041B', '24BC:048C', '24BC:042B', '24BC:0294', '24BC:034B', '24BC:0277', '24BC:0243', '24BC:0C81', '24BC:0C17', '24BC:0568',
            '24BC:0598', '24BC:01C2', '24BC:0222', '24BC:116A', '26B8:00A7', '26B8:00B2', '26C9:0E1F', '26C9:1986', '26C9:0A12', '26C9:0BFE']
RUNS = {'0EC4': 600, '0283': 500, '030C': 400, '06E5': 250, '0795': 300, '0F8B': 250, '0507': 300, '0783': 200, '11E3': 300}
SEED = 1
DS, SCREEN, DATA = ORACLE.DS_SEG, ORACLE.SCREEN, ORACLE.DATA
STRING, VARIABLE, SET, POINTER = 0x0100, 0x0400, 0x0500, 0xC000      # a string, a byte variable and a set (in DATA); the screen's pointer variable (in DS)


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


def case(routine, words, ds=(), data=(), answer=(0, 0)):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(data), answer)


def queue(keys, rng):
    return [(0xDE8E, w16(len(keys))), (0xDE90, b''.join(w16(k) for k in keys) + rng.randbytes(20 - 2 * len(keys)))]


def string_of(rng, most=255):
    return bytes(rng.choice([rng.randrange(256), rng.choice(b' .ab?()YN/')]) for _ in range(rng.choice([0, 1, 2, rng.randrange(min(most, 40) + 1), most])))


def variable(rng):
    top = rng.choice([1, 2, 5, 0x7F, 0x80, 0xFF, rng.randrange(256), 0x101, 0x8000, 0xFFFF])
    value = rng.choice([0, 1, 2, top & 0xFF, (top - 1) & 0xFF, (top + 1) & 0xFF, rng.randrange(256)])
    return value, top


def key_of(rng):
    return rng.choice([*range(4, 14), *range(4, 14), 0, 0x105, 0x1B, rng.randrange(0x10000)])


def set_of(rng):
    members = bytearray(32)
    for _ in range(rng.choice([1, 2, 8, 40])):
        k = rng.choice([k for k in range(256) if k != 0xCD])
        members[k >> 3] |= 1 << (k & 7)
    return bytes(members)


def keys_to(members, rng):
    """some keys outside the set, then one inside"""
    inside = [k for k in range(256) if members[k >> 3] >> (k & 7) & 1]
    outside = [k for k in range(256) if k not in inside and k != 0xCD]
    keys = [rng.choice(outside) | rng.choice([0, 0x100]) for _ in range(rng.choice([0, 0, 1, 3, 9]))]
    return keys + [rng.choice(inside) | rng.choice([0, 0x100])]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    pointer = lambda: rng.choice([0, 2, 0x1000, 0xF000, rng.randrange(0x10000)])
    screen_pointer = lambda at=POINTER: (at, w16(pointer()) + w16(SCREEN))
    for _ in range(runs['0EC4']):
        value, top = variable(rng)
        out.append(case('0EC4', [DATA, VARIABLE, top], ds=((0xDE88, w16(key_of(rng))),), data=((VARIABLE, bytes([value])),)))
    for name in ('0283', '030C'):
        for _ in range(runs[name]):
            string = string_of(rng)
            col = rng.choice([1, 2, 80, rng.randrange(1, 81), rng.randrange(0x10000)])
            row = rng.choice([1, 25, rng.randrange(1, 26), rng.randrange(0x10000)])
            words = [DATA, STRING, row, col, DS, POINTER]
            if name == '030C':
                words = [rng.randrange(0x10000), *words]
            out.append(case(name, words, ds=(screen_pointer(), (0xDD64, rng.randbytes(2))), data=((STRING, bytes([len(string)]) + string),)))
    for _ in range(runs['06E5']):
        string = string_of(rng)
        members = bytes(base_state()[0][0xA2CA:0xA2EA])
        inside = [k for k in range(256) if members[k >> 3] >> (k & 7) & 1]
        keys = [rng.choice(b'abxqz012 ') for _ in range(rng.choice([0, 0, 2]))] + [rng.choice(inside) | rng.choice([0, 0x100])]
        keys = [k for k in keys[:-1] if k not in inside] + keys[-1:]
        source, saved = rng.choice([0x0800, 0xF878, 0xF900, 0xFC00, rng.randrange(0x10000)]), rng.choice([1, 1, 2, 25, rng.randrange(0x10000)])
        ds = [(0xDD58, w16(pointer()) + w16(SCREEN)), (0xA336, bytes([rng.choice([0, 1, 0xFF])])), (0xF872, w16(rng.choice([0x19, 0x19, 0x32, 0x119]))),
              (0xDE1E, w16(source) + w16(SCREEN)), (0xDE82, w16(saved)), (0xA2A6, rng.randbytes(2)), (0xDD64, rng.randbytes(2)), *queue(keys, rng)]
        out.append(case('06E5', [DATA, STRING], ds=tuple(ds), data=((STRING, bytes([len(string)]) + string),)))
    for _ in range(runs['0795']):
        members = set_of(rng)
        out.append(case('0795', [DATA, SET], ds=tuple(queue(keys_to(members, rng), rng)), data=((SET, members),)))
    for _ in range(runs['0F8B']):
        value, top = variable(rng)
        source, target = pointer(), pointer()
        ds = [(0xDD5C, w16(source) + w16(SCREEN)), (0xDD58, w16(target) + w16(SCREEN)), *queue([key_of(rng) & 0xFF00 | rng.choice([5, 6, 7, 8, 9, 10, 11, 12, 13])], rng)]
        out.append(case('0F8B', [DATA, VARIABLE, top], ds=tuple(ds), data=((VARIABLE, bytes([value])),)))
    for _ in range(runs['0507']):
        left = rng.randrange(1, 81)
        right = rng.choice([left - 1, left, rng.randrange(left - 1, 90)])
        top = rng.choice([1, rng.randrange(1, 26)])
        bottom = rng.choice([top - 1, top, rng.randrange(max(top - 1, 0), 26)])
        high = lambda v: v & 0xFF | rng.choice([0, 0x100, 0xFF00])
        words = [rng.randrange(0x10000), high(left), high(right), high(top), high(bottom), DS, POINTER]
        out.append(case('0507', words, ds=(screen_pointer(), (0xDD64, rng.randbytes(2)))))
    for _ in range(runs['0783']):
        count = rng.choice([0, 1, 9, 10, 11, 0xFFFF, rng.randrange(10)])
        out.append(case('0783', [rng.randrange(0x10000)], ds=((0xDE8E, w16(count)), (0xDE90, rng.randbytes(20)))))
    for _ in range(runs['11E3']):
        count = rng.choice([0, 1, 2, rng.randrange(0x10000)])
        handle = rng.choice([0, 4, 5, rng.randrange(1, 0x10000)])
        answer = rng.choice([(count, 0), (count, 0), ((count - 1) & 0xFFFF, 0), (rng.randrange(1, 90), 1), (0, 0)])
        out.append(case('11E3', [DATA, rng.randrange(0x10000), count], ds=((0xDF02, w16(rng.choice([0, 0, 5, 0x100]))), (0xDF04, w16(handle))), answer=answer))
    return out


def state_of(c):
    ds, screen, data = base_state()
    ds, data = bytearray(ds), bytearray(data)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for at, raw in c[3]:
        data[at:at + len(raw)] = raw
    return bytes(ds), screen, bytes(data)


POPPED = {'0EC4': 10, '0283': 16, '030C': 18, '06E5': 8, '0795': 8, '0F8B': 10, '0507': 18, '0783': 6, '11E3': 10}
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
        out = machine_of().run(c[0], ds, screen, data, list(c[1]), c[4])
        out['ds'] = changes(ds, out['ds'])
        out['screen'] = changes(screen, out['screen'])
        out['data'] = changes(data, out['data'])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '0EC4':
        model.step_0ec4(w, words[1], words[2])
    elif routine == '0283':
        model.right_text(w, w.word(w.ds, words[5]), words[3], words[2], words[1])
    elif routine == '030C':
        model.right_text_030c(w, w.word(w.ds, words[6]), words[4], words[3], words[2], words[0])
    elif routine == '06E5':
        model.ask_06e5(w, words[1])
    elif routine == '0795':
        model.wait_0795(w, bytes(w.data[words[1]:words[1] + 32]))
    elif routine == '0F8B':
        model.show_and_step_0f8b(w, words[1], words[2])
    elif routine == '0507':
        model.fill_0507(w, w.word(w.ds, words[6]), words[0], words[1], words[2], words[3], words[4])
    elif routine == '0783':
        model.push_key_0783(w, words[0])
    else:
        model.write_11e3(w, words[0], words[1], words[2])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, screen, data = state_of(c)
    w = model.World(ds, screen, data, c[4])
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
    if w.al is not None and out['al'] != w.al:
        bad.append(f"AL {out['al']} != {w.al}")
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
        ds, screen, data = (bytearray(b) for b in state_of(c))
        for buf, name in ((ds, 'ds'), (screen, 'screen'), (data, 'data')):
            for at, value in out[name]:
                buf[at] = value
        return ds, screen, data, out

    for key, value, top, want in ((5, 1, 4, 4), (6, 4, 4, 1), (7, 3, 4, 2), (8, 2, 4, 3), (9, 3, 4, 1), (10, 3, 4, 4), (0x1B, 3, 4, 3)):
        _, _, data, _ = run(case('0EC4', [DATA, VARIABLE, top], ds=((0xDE88, w16(key)),), data=((VARIABLE, bytes([value])),)))
        need(data[VARIABLE] == want, f'0EC4 key {key} on {value} of {top}: {data[VARIABLE]}, not {want}')
    at = w16(0) + w16(SCREEN)
    _, screen, _, _ = run(case('030C', [0x1E, DATA, STRING, 1, 10, DS, POINTER], ds=((POINTER, at),), data=((STRING, b'\x03ABC'),)))
    need(bytes(screen[14:20]) == b'A\x1eB\x1eC\x1e', f'the string ends at column 10: {bytes(screen[14:20]).hex()}')
    for key, answer in ((ord('y'), 1), (ord('Y'), 1), (ord('n'), 0), (ord('N'), 0), (1, 0)):
        _, _, _, out = run(case('06E5', [DATA, STRING], ds=((0xDD58, at), (0xA336, b'\0'), *queue([ord('q'), key], random.Random(3))), data=((STRING, b'\x04Sure'),)))
        need(out['al'] == answer, f'the answer to key {key:X} is {answer}')
    for count, handle, done, error, result in ((0, 5, 0, 0, 1), (8, 0, 0, 0, 1), (8, 5, 8, 0, 1), (8, 5, 7, 0, 0), (8, 4, 7, 0, 1), (8, 5, 6, 1, 0)):
        ds, _, _, out = run(case('11E3', [DATA, 0x20, count], ds=((0xDF02, w16(0)), (0xDF04, w16(handle))), answer=(done, error)))
        need(out['al'] == result and bool(out['calls']) == bool(count and handle), f'11E3 {count} bytes to {handle}, {done} done, carry {error}: AL {out["al"]}')
    ds, _, _, _ = run(case('0783', [0x141], ds=((0xDE8E, w16(10)), (0xDE90, bytes(20)))))
    need(ds[0xDE8E] == 10 and not any(ds[0xDE90:0xDEA4]), 'a full queue takes no key')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['screen'], out['data'], out['calls'], out['al'], out['df'], out['popped']])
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
