#!/usr/bin/env python3
"""T575: ten runtime routines run as machine code against plain models (F570)."""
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
    spec = importlib.util.spec_from_file_location(f't575_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['24BC:0784', '24BC:0802', '24BC:0AD8', '24BC:0E82', '24BC:101C', '26C9:0C9C', '26C9:0CFB', '26C9:1827', '26C9:1843', '26C9:190A', '24BC:066F', '24BC:05C8',
            '24BC:0098', '24BC:00E4', '24BC:0534', '24BC:02B2', '24BC:0568', '24BC:0598', '24BC:0C17', '24BC:01C2', '24BC:034B', '24BC:0277', '24BC:0222', '26C9:0B91',
            '26C9:0B6D', '26C9:0B53', '26C9:0BD2', '26C9:1986']
RUNS = {'0784': 300, '0802': 300, '0AD8': 1500, '0E82': 500, '101C': 200, '0C9C': 600, '0CFB': 600, '1827': 300, '1843': 300, '190A': 600}
SEED = 1
DS, SCREEN, DATA = ORACLE.DS_SEG, ORACLE.SCREEN, ORACLE.DATA
STRING, OTHER = 0x0100, 0x0400
TEXTS = [(0x24BC, a) for a in (0x077C, 0x0D87, 0x0D92, 0x0DA1, 0x0DB4, 0x0DC6, 0x0DD2, 0x0DFC, 0x0E09, 0x0E21, 0x0E32, 0x0E42, 0x0E52, 0x0E65, 0x0E77)]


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


def pstr(raw):
    return bytes([len(raw)]) + raw


def case(routine, words, ds=(), data=(), regs=(), ports=None):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(data), tuple(regs), None if ports is None else tuple(sorted(ports.items())))


def queue(keys, rng):
    return [(0xDE8E, w16(len(keys))), (0xDE90, b''.join(w16(k) for k in keys) + rng.randbytes(20 - 2 * len(keys)))]


def line_state(rng):
    padded = rng.choice([0, 1])
    return [(0xE0DC, bytes([rng.choice([40, 80, 80]), 0])), (0xE0DE, bytes([padded])), (0xF872, w16(rng.choice([0x19, 0x19, 0x18, 0x1A]))),
            (0xDE1E, w16(rng.choice([0, 0x800, 0xF878, rng.randrange(0x10000)])) + w16(SCREEN)), (0xDE82, w16(rng.choice([1, 80 * 24 + 1]))),
            (0xA335, bytes([rng.randrange(256)])), (0xA336, bytes([rng.choice([0, 1, 1])]))]


def text(rng, most):
    return bytes(rng.choice([rng.randrange(1, 256), rng.choice(b'abc .')]) for _ in range(rng.choice([0, 1, 5, rng.randrange(most + 1), most])))


def number(rng):
    return rng.choice([0, 1, 9, 10, 99, 100, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, 0x80000001, rng.randrange(1 << 32), rng.randrange(100000), (-rng.randrange(100000)) & 0xFFFFFFFF])


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs['0784']):
        keys = [rng.choice(b'abxq2 ') for _ in range(rng.choice([0, 0, 1, 3]))] + [rng.choice([ord('Y'), ord('y'), ord('N'), ord('n'), 1]) | rng.choice([0, 0x100])]
        out.append(case('0784', [DATA, STRING], ds=(*line_state(rng), *queue(keys, rng)), data=((STRING, pstr(text(rng, 100))),)))
    for _ in range(runs['0802']):
        value = number(rng)
        dest = rng.randrange(0x4000, 0x5000)
        out.append(case('0802', [DS, dest, value >> 16, value]))
    for _ in range(runs['0AD8']):
        scan = rng.choice([rng.randrange(0x57), rng.randrange(0x57), 0x3A, 0x45, 0x46, 0x52, 0x2A, 0x36, 0x1D, 0x38, 0x46, 0x47, 0x53, 0x54, 0x56, 0x57, 0x80, 0x80, 0x80 | rng.randrange(0x57),
                           rng.randrange(256)])
        ds = [(0xDEA3 + 0x2A, bytes([rng.choice([0, 0, 1])])), (0xDEA3 + 0x36, bytes([rng.choice([0, 0, 1])])), (0xDEA3 + 0x38, bytes([rng.choice([0, 0, 1])])),
              (0xDEA3 + 0x1D, bytes([rng.choice([0, 0, 1])])), (0xDEA3 + scan, bytes([rng.choice([0, 1])])), (0xA3EC, bytes([rng.choice([0, 1])])),
              (0xA3ED, bytes([rng.choice([0, 1])])), (0xA3EF, bytes([rng.choice([0, 1])])), (0xA3EE, bytes([rng.choice([0, 1])])), (0xDE8C, rng.randbytes(2))]
        if rng.random() < 0.3:                  # other tables, so that every byte of the two character tables matters
            ds.append((0xA33F, rng.randbytes(0xAC)))
        out.append(case('0AD8', [], ds=tuple(ds), ports={0x60: scan, 0x61: rng.choice([0, 0x4F, 0x80, rng.randrange(256)])}))
    codes = [0, 1, 2, 3, 4, 5, 8, 9, 0x25, 0x64, 0x65, 0x66, 0x96, 0x98, 0x99, 0x9C, 0xA0, 0xA1, 0xFF, 0x100, 0xFFFF]
    for _ in range(runs['0E82']):
        code = rng.choice(codes + [rng.randrange(0x10000)])
        ds = [*line_state(rng), (0xA3F1, bytes([rng.choice([0, 1, 1, 1])])), *queue([rng.randrange(1, 0x10000)], rng)]
        out.append(case('0E82', [DATA, STRING, code], ds=tuple(ds), data=((STRING, pstr(text(rng, 90))),)))
    for _ in range(runs['101C']):
        record = bytearray(rng.randbytes(0x14))
        record[0x12] = rng.choice([0, 1, 2, 3, 0xFE, rng.randrange(256)])
        at = rng.randrange(0x100, 0x2000)
        out.append(case('101C', [DATA, at], ds=((0xDF02, rng.randbytes(4)),), data=((at, bytes(record)),)))
    for _ in range(runs['0C9C']):
        source, dest = text(rng, 255), text(rng, 255)
        index = rng.choice([-0x8000, -1, 0, 1, 2, len(dest), len(dest) + 1, len(dest) + 5, 255, 300, rng.randrange(1, 100)])
        maxlen = rng.choice([0, 1, 5, 80, 255, 255, 0x100, 0x105, rng.randrange(256)])
        out.append(case('0C9C', [DATA, STRING, DATA, OTHER, maxlen, index], data=((STRING, pstr(source)), (OTHER, pstr(dest)))))
    for _ in range(runs['0CFB']):
        s = text(rng, 255)
        index = rng.choice([-1, 0, 1, 2, len(s), len(s) + 1, 255, 256, 0x7FFF, rng.randrange(1, 100)])
        count = rng.choice([-1, 0, 1, 2, 5, 255, 256, 0x7FFF, -0x8000, rng.randrange(100)])
        out.append(case('0CFB', [DATA, STRING, index, count], data=((STRING, pstr(s) + rng.randbytes(8)),)))
    for _ in range(runs['1827']):
        value, end = number(rng), rng.randrange(0x40, 0x2000)
        out.append(case('1827', [], regs=(('AX', value & 0xFFFF), ('DX', value >> 16), ('ES', DATA), ('DI', end))))
    for _ in range(runs['1843']):
        value, end, base = number(rng), rng.randrange(0x40, 0x2000), rng.choice([2, 8, 10, 16, 16, 36, rng.randrange(2, 37)])
        out.append(case('1843', [], regs=(('AX', value & 0xFFFF), ('BX', value >> 16), ('ES', DATA), ('DI', end), ('CX', end), ('SI', base))))
    for _ in range(runs['190A']):
        value = number(rng)
        length = len(MODEL.decimal(value))
        width = rng.choice([-1, 0, 1, 2, length - 1, length, length + 3, 20, 255, rng.randrange(40)])
        maxlen = rng.choice([0, 1, 3, length - 1, length, 15, 20, 255, rng.randrange(40)])
        out.append(case('190A', [value >> 16, value, width, DATA, STRING, maxlen]))
    return out


def state_of(c):
    ds, screen, data = base_state()
    ds, data = bytearray(ds), bytearray(data)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for at, raw in c[3]:
        data[at:at + len(raw)] = raw
    return bytes(ds), screen, bytes(data)


POPPED = {'0784': 8, '0802': 8, '0AD8': 6, '0E82': 10, '101C': 6, '0C9C': 16, '0CFB': 12, '1827': 2, '1843': 2, '190A': 16}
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
        ds, screen, data = state_of(c)
        out = machine_of().run(c[0], ds, screen, data, list(c[1]), c[4], None if c[5] is None else dict(c[5]))
        out['ds'] = changes(ds, out['ds'])
        out['screen'] = changes(screen, out['screen'])
        out['data'] = changes(data, out['data'])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    """the model's run; returns (DI, CX) for the two digit routines"""
    routine, words = c[0], c[1]
    regs = dict(c[4])
    if routine == '0784':
        model.ask_0784(w, words[1])
    elif routine == '0802':
        model.number_0802(w, words[2] << 16 | words[3], words[1])
    elif routine == '0AD8':
        model.keyboard_0ad8(w)
    elif routine == '0E82':
        model.error_0e82(w, words[1], words[2])
    elif routine == '101C':
        model.record_101c(w, words[1])
    elif routine == '0C9C':
        model.insert_0c9c(w, words[1], words[3], words[4], words[5])
    elif routine == '0CFB':
        model.delete_0cfb(w, words[1], words[2], words[3])
    elif routine == '1827':
        return model.signed_1827(w, regs['DX'] << 16 | regs['AX'], regs['DI'])
    elif routine == '1843':
        return model.digits_1843(w, regs['BX'] << 16 | regs['AX'], regs['SI'], regs['DI'])
    else:
        model.str_190a(w, words[0] << 16 | words[1], words[2], words[4], words[5])
    return None


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, screen, data = state_of(c)
    w = model.World(ds, screen, data, texts(), dict(c[5] or ()))
    try:
        result = run_model(model, w, c)
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    for name, before, after in (('ds', ds, w.ds), ('screen', screen, w.screen), ('data', data, w.data)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:4]} model {got[:4]}')
    if out['io'] != w.io:
        bad.append(f"ports {out['io']} != {w.io}")
    if result is not None and (out['di'], out['cx']) != result:
        bad.append(f"DI, CX {(out['di'], out['cx'])} != {result}")
    if w.al is not None and out['ax'] & 0xFF != w.al:
        bad.append(f"AL {out['ax'] & 0xFF} != {w.al}")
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

    def need(ok, what):
        if not ok:
            bad.append(what)

    def run(c):
        bad.extend(compare(c, model))
        out = run_case(c)
        ds, screen, data = (bytearray(b) for b in state_of(c))
        for buf, name in ((ds, 'ds'), (screen, 'screen'), (data, 'data')):
            for at, value in out[name]:
                buf[at] = value
        return ds, screen, data, out

    flags = [(0xDEA3 + k, b'\0') for k in (0x2A, 0x36, 0x38, 0x1D)] + [(0xA3EC, b'\0'), (0xDE8C, b'\0\0')]

    def key(scan, more=()):
        ds, _, _, out = run(case('0AD8', [], ds=(*flags, *more), ports={0x60: scan, 0x61: 0x4C}))
        need([port for way, port, _ in out['io'] if way == 'out'] == [0x61, 0x61, 0x20], 'the keyboard is acknowledged, then the interrupt controller')
        return ds[0xDE8C] | ds[0xDE8D] << 8

    plain, shifted = key(0x1E), key(0x1E, ((0xDEA3 + 0x2A, b'\1'),))
    need((plain, shifted) == (ord('a'), ord('A')), f'the key 1Eh is a, with Shift A: {plain:X} {shifted:X}')
    need(key(0x1E, ((0xA3EC, b'\1'),)) == ord('A') and key(0x1E, ((0xA3EC, b'\1'), (0xDEA3 + 0x36, b'\1'))) == ord('a'), 'Caps Lock turns a letter, Shift turns it back')
    need(key(0x02, ((0xA3EC, b'\1'),)) == ord('1'), 'Caps Lock leaves a digit')
    need(key(0x1E, ((0xDEA3 + 0x38, b'\1'),)) == 0x261 and key(0x1E, ((0xDEA3 + 0x1D, b'\1'),)) == 0x161, 'Alt adds 200h, Ctrl 100h')
    need(key(0x9E) == 0, 'a release gives no character')
    for code, message in ((2, b'ERROR: X not found'), (0x99, None), (7, b'ERROR: Dos error 7')):
        ds, screen, _, out = run(case('0E82', [DATA, STRING, code], ds=((0xA3F1, b'\1'), (0xE0DC, b'\x50\0'), (0xE0DE, b'\1'), (0xF872, w16(0x19)), (0xDE1E, w16(0) + w16(SCREEN)),
                                                                     (0xDE82, w16(1)), (0xA336, b'\0'), *queue([1], random.Random(1))), data=((STRING, b'\1X'),)))
        if message:
            need(bytes(screen[0:2 * len(message):2]) == message, f'the message of the code {code}: {bytes(screen[0:60:2])}')
    for value, width, maxlen, want in ((5, 4, 255, b'   5'), (-12 & 0xFFFFFFFF, 0, 255, b'-12'), (12345, 0, 3, b'123'), (7, 9, 3, b'  7')):
        _, _, data, _ = run(case('190A', [value >> 16, value, width, DATA, STRING, maxlen]))
        need(bytes(data[STRING:STRING + 1 + len(want)]) == pstr(want), f'Str({value}:{width}) cut to {maxlen}: {bytes(data[STRING + 1:STRING + 1 + data[STRING]])}')
    _, _, data, _ = run(case('1843', [], regs=(('AX', 0xBEEF), ('BX', 0), ('ES', DATA), ('DI', 0x100), ('CX', 0x100), ('SI', 16))))
    need(bytes(data[0xFC:0x100]) == b'BEEF', 'base 16')
    # a centred line two or three columns short of the width gets one blank before it
    for short in (2, 3):
        _, screen, _, _ = run(case('0784', [DATA, STRING], ds=((0xE0DC, bytes([11 + short, 0])), (0xE0DE, b'\0'), (0xF872, w16(0x19)), (0xDE1E, w16(0) + w16(SCREEN)),
                                                            (0xDE82, w16(1)), (0xA336, b'\0'), *queue([ord('y')], random.Random(1))), data=((STRING, b'\4Quit'),)))
        need(bytes(screen[0:8:2]) == b' Qui', f'{short} columns short: {bytes(screen[0:30:2])}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['screen'], out['data'], out['io'], out['popped'], *([out['di'], out['cx']] if c[0] in ('1827', '1843') else []),
                     *([out['ax'] & 0xFF] if c[0] == '0784' else [])])
    packed = json.dumps(rows)
    rows = json.loads(packed)
    return {'pins': pins_now(), 'cases': len(rows), 'digest': hashlib.sha256(packed.encode()).hexdigest(), 'sample': [rows[0], rows[-1]]}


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
