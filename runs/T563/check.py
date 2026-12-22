#!/usr/bin/env python3
"""T563: eleven list, message-line, string and file-search routines run as machine code against plain models (F558)."""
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
    spec = importlib.util.spec_from_file_location(f't563_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['232A:0FD7', '232A:0FB6', '232A:0555', '232A:041B', '232A:1208', '24BC:042B', '24BC:0637', '24BC:066F', '24BC:05C8', '24BC:0098', '24BC:00E4', '24BC:0534',
            '24BC:02B2', '24BC:0568', '24BC:0598', '24BC:0C17', '24BC:01C2', '24BC:034B', '24BC:0277', '24BC:04FA', '24BC:04C0', '24BC:11E1', '26B8:0000', '26B8:003E',
            '26B8:0058', '26B8:00A7', '26B8:00B2', '26C9:0B91', '26C9:0E1F']
RUNS = {'0FD7': 900, '0555': 300, '1208': 200, '042B': 600, '0637': 400, '066F': 300, '11E1': 300, 'FIRST': 250, 'NEXT': 150, '0B91': 600, '0E1F': 600}
SEED = 1
DS, SCREEN, DATA = ORACLE.DS_SEG, ORACLE.SCREEN, ORACLE.DATA
STRING, VARIABLE, DTA, POINTER = 0x0100, 0x0400, 0x0800, 0xC000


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


def case(routine, words, ds=(), data=(), answer=(0, 0), found=None, regs=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(data), answer, found, tuple(regs))


def string_of(rng, most=200):
    return bytes(rng.choice([rng.randrange(1, 256), rng.choice(b' .ab?()YN/:')]) for _ in range(rng.choice([0, 1, 7, rng.randrange(min(most, 40) + 1), 78, 80, 81, rng.randrange(most)])))


def pstr(raw):
    return bytes([len(raw)]) + raw


def line_state(rng):
    """the variables of the status line: width, how it is fitted, the line, whether it is kept"""
    padded = rng.choice([0, 1])
    width = rng.choice([1, 2, 40, 80, 80, 81, 100, rng.randrange(1, 256 if padded else 160)])      # centred (E0DE = 0): a blank of over 81 runs past its buffer
    return [(0xE0DC, bytes([width, 0])), (0xE0DE, bytes([padded])),
            (0xF872, w16(rng.choice([0x19, 0x19, 0x18, 0x1A, 0x32]))), (0xDE1E, w16(rng.choice([0, 0x800, 0xF878, 0xFC00, rng.randrange(0x10000)])) + w16(SCREEN)),
            (0xDE82, w16(rng.choice([1, 1, 80 * 24 + 1, rng.randrange(0x10000)]))), (0xA334, bytes([rng.randrange(256)])), (0xA336, bytes([rng.choice([0, 1, 1])]))]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    small = lambda: rng.choice([0, 1, 2, 3, 5, 8, 10, 19, 20, 21, 255, 256, 1000, 0xFFFF])
    for _ in range(runs['0FD7']):
        page = rng.choice([1, 2, 5, 10, 20, rng.randrange(1, 30)])
        count = rng.choice([0, 1, page - 1, page, page + 1, 2 * page, 2 * page + 1, rng.randrange(1, 100), small()])
        cursor = rng.choice([1, 2, page, page - 1, rng.randrange(1, page + 1), rng.randrange(256)])
        top = rng.choice([1, 2, page, page + 1, page + 2, (count - page + 1) & 0xFFFF, (count - page) & 0xFFFF, rng.randrange(1, 100), small()])
        key = rng.choice([5, 6, 9, 10, 11, 12] * 4 + [1, 4, 7, 8, 13, 0x105, 0x20C])
        out.append(case('0FD7', [DATA, VARIABLE, DATA, VARIABLE + 2, page, count], ds=((0xDE88, w16(key)),), data=((VARIABLE, bytes([cursor & 0xFF])), (VARIABLE + 2, w16(top)))))
    for _ in range(runs['0555']):
        row = rng.choice([1, 25, rng.randrange(1, 26)])
        string = string_of(rng, 100)
        if rng.random() < 0.3:
            string = string[:20] + rng.choice([b'? (Y/N)', b'..', b' ? (Y/N) ..', b'...'])
        words = [rng.choice([row, row | 0x100]), DATA, STRING, DS, POINTER]
        out.append(case('0555', words, ds=((POINTER, w16(rng.choice([0, 0x1000, rng.randrange(0x10000)])) + w16(SCREEN)), (0xA2A6, rng.randbytes(2))), data=((STRING, pstr(string)),)))
    for name in ('1208', '11E1'):
        for _ in range(runs[name]):
            count = rng.choice([0, 1, 2, 100, rng.randrange(0x10000)])
            answer = rng.choice([(count, 0), (0, 0), ((count - 1) & 0xFFFF, 0), ((count + 1) & 0xFFFF, 0), (rng.randrange(1, 90), 1), (6, 1)])
            ds = ((0xDF00, w16(rng.randrange(0x10000))), (0xDF02, w16(rng.choice([0, 5]))), (0xDF04, w16(rng.choice([0, 5, 5, rng.randrange(1, 0x10000)]))))
            out.append(case(name, [DATA, rng.randrange(0x10000), count], ds=ds, answer=answer))
    for _ in range(runs['042B']):
        low = rng.choice([0, 1, -5, rng.randrange(-100, 100), 0x7FF0, -0x8000])
        high = rng.choice([low, low + 1, low + 10, low + rng.randrange(1000), 0x7FFF])
        value = rng.choice([low, high, low - 1, high + 1, rng.randrange(low, max(high, low) + 1), rng.randrange(0x10000)])
        delta = rng.choice([-1, 1, 0, -10, 10, rng.randrange(-300, 300), 0x7FFF, -0x8000])
        out.append(case('042B', [DATA, VARIABLE, low, high, delta], data=((VARIABLE, w16(value)),)))
    for name in ('0637', '066F'):
        for _ in range(runs[name]):
            string = string_of(rng)
            ds = [*line_state(rng)]
            if name == '066F':
                key = rng.randrange(1, 0x10000)
                ds += [(0xDE8E, w16(1)), (0xDE90, w16(key) + rng.randbytes(18))]
            out.append(case(name, [DATA, STRING], ds=tuple(ds), data=((STRING, pstr(string)),)))
    for name in ('FIRST', 'NEXT'):
        for _ in range(runs[name]):
            found = bytes(rng.choice(b'ABCDEFGH12.') for _ in range(rng.choice([0, 1, 3, 8, 12])))
            answer = rng.choice([(0, 0), (0, 0), (18, 1), (3, 1)])
            dta = rng.choice([DTA, rng.randrange(0x100, 0xF000)])
            before = ((0xF924, rng.randbytes(3)),)
            if name == 'FIRST':
                pattern = bytes(rng.choice(b'ABC*.?\\:') for _ in range(rng.choice([0, 1, 12, 78, 79, 80, 90, rng.randrange(30)])))
                if rng.random() < 0.1:
                    pattern = pattern[:5] + b'\0' + pattern[5:]
                attributes = rng.choice([0, 0x10, rng.randrange(0x10000)])
                out.append(case(name, [DATA, STRING, attributes, DATA, dta], ds=before, data=((STRING, pstr(pattern)),), answer=answer, found=found))
            else:
                out.append(case(name, [DATA, dta], ds=before, answer=answer, found=found))
    for _ in range(runs['0B91']):
        source = string_of(rng, 256)
        index = rng.choice([0, 1, 2, len(source), len(source) + 1, len(source) - 1, -1, -0x8000, 0x7FFF, rng.randrange(1, 100)])
        count = rng.choice([0, 1, 2, len(source), -1, -0x8000, 0x7FFF, 255, rng.randrange(100)])
        out.append(case('0B91', [DATA, 0x3000, DATA, STRING, index, count], data=((STRING, pstr(source)),)))
    for _ in range(runs['0E1F']):
        low, size = rng.choice([0, 0, 1, 2, rng.randrange(32)]), rng.choice([0, 1, 2, 32, rng.randrange(33)])
        element = rng.choice([low * 8, low * 8 - 1, (low + size) * 8 - 1, (low + size) * 8, rng.randrange(256)]) & 0xFF
        ah = rng.choice([1, 0x80, 0x7F, rng.randrange(256)])
        out.append(case('0E1F', [], regs=(('AX', ah << 8 | element), ('DX', low << 8 | size))))
    return out


def state_of(c):
    ds, screen, data = base_state()
    ds, data = bytearray(ds), bytearray(data)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for at, raw in c[3]:
        data[at:at + len(raw)] = raw
    return bytes(ds), screen, bytes(data)


POPPED = {'0FD7': 16, '0555': 14, '1208': 10, '042B': 14, '0637': 8, '066F': 8, '11E1': 10, 'FIRST': 14, 'NEXT': 8, '0B91': 12, '0E1F': 4}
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
        out = machine_of().run(c[0], ds, screen, data, list(c[1]), c[4], c[5], c[6])
        out['ds'] = changes(ds, out['ds'])
        out['screen'] = changes(screen, out['screen'])
        out['data'] = changes(data, out['data'])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '0FD7':
        model.move_list(w, words[1], words[3], words[4], words[5])
    elif routine == '0555':
        model.box_0555(w, words[0] & 0xFF, words[2], w.word(w.ds, words[4]))
    elif routine in ('1208', '11E1'):
        model.read_11e1(w, words[0], words[1], words[2])
    elif routine == '042B':
        model.step_042b(w, words[1], words[2], words[3], words[4])
    elif routine == '0637':
        model.note_0637(w, words[1])
    elif routine == '066F':
        model.error_066f(w, words[1])
    elif routine == 'FIRST':
        model.find_first(w, words[1], words[2], words[3], words[4])
    elif routine == 'NEXT':
        model.find_next(w, words[0], words[1])
    elif routine == '0B91':
        model.copy_0b91(w, words[1], words[3], words[4], words[5])
    else:
        model.set_bit_0e1f(w, dict(c[6])['AX'], dict(c[6])['DX'])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, screen, data = state_of(c)
    w = model.World(ds, screen, data, c[4], c[5])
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
    if w.ax is not None and (out['ax'], out['dx']) != (w.ax, w.dx):
        bad.append(f"AX {out['ax']:04X} DX {out['dx']:04X} != {w.ax:04X} {w.dx:04X}")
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

    # a list of 25 lines shown 10 at a time: (cursor, top) after a key
    for key, cursor, top, want in ((6, 9, 1, (10, 1)), (6, 10, 1, (10, 2)), (6, 10, 16, (10, 16)), (5, 1, 2, (1, 1)), (5, 1, 1, (1, 1)), (0x0B, 4, 16, (4, 6)),
                                   (0x0B, 4, 6, (4, 1)), (0x0B, 4, 1, (1, 1)), (0x0C, 4, 1, (4, 11)), (0x0C, 4, 11, (4, 16)), (0x0C, 4, 16, (10, 16)), (9, 4, 11, (1, 1)),
                                   (0x0A, 4, 1, (10, 16))):
        _, _, data, _ = run(case('0FD7', [DATA, VARIABLE, DATA, VARIABLE + 2, 10, 25], ds=((0xDE88, w16(key)),), data=((VARIABLE, bytes([cursor])), (VARIABLE + 2, w16(top)))))
        need((data[VARIABLE], data[VARIABLE + 2]) == want, f'key {key:X} at cursor {cursor}, top {top}: {(data[VARIABLE], data[VARIABLE + 2])}, not {want}')
    for delta, value, want in ((1, 10, 3), (-1, 3, 10), (1, 9, 10), (0, 5, 5), (10, 5, 7)):
        _, _, data, _ = run(case('042B', [DATA, VARIABLE, 3, 10, delta], data=((VARIABLE, w16(value)),)))
        need(data[VARIABLE] == want, f'042B {value} by {delta} in 3..10: {data[VARIABLE]}, not {want}')
    for index, count, want in ((1, 3, b'abc'), (0, 3, b'abc'), (5, 3, b'ef'), (7, 3, b''), (2, -1, b'')):
        _, _, data, _ = run(case('0B91', [DATA, 0x3000, DATA, STRING, index, count], data=((STRING, b'\x06abcdef'),)))
        need(bytes(data[0x3000:0x3001 + len(want)]) == pstr(want), f'Copy from {index}, {count}')
    for element, ah, want in ((10, 1, (0x0104, 1)), (300 & 0xFF, 0x80, (0xFFFF, 0))):
        _, _, _, out = run(case('0E1F', [], regs=(('AX', ah << 8 | element), ('DX', 2))))
        need((out['ax'], out['dx']) == want, f'0E1F element {element}: {(out["ax"], out["dx"])}')
    ds, _, data, out = run(case('FIRST', [DATA, STRING, 0x10, DATA, DTA], data=((STRING, b'\x05*.1-0'),), found=b'SAVE1.1-0'))
    need(bytes(data[DTA + 0x1E:DTA + 0x28]) == b'\x09SAVE1.1-0' and ds[0xF924:0xF926] == b'\0\0', 'the found name becomes a Pascal string at DTA+1Eh')
    ds, _, _, _ = run(case('NEXT', [DATA, DTA], answer=(18, 1), found=b'X'))
    need(ds[0xF924:0xF926] == w16(18), 'a failed search leaves its code')
    for answer, done in (((100, 0), 100), ((40, 0), 40), ((0, 0), 100), ((5, 1), 5)):
        ds, _, _, _ = run(case('1208', [DATA, 0, 100], ds=((0xDF00, w16(0)), (0xDF02, w16(0)), (0xDF04, w16(5))), answer=answer))
        need(ds[0xDF00:0xDF02] == w16(done), f'read: DOS answers {answer}, DF00 {ds[0xDF00]}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['screen'], out['data'], out['calls'], out['df'], out['popped'], *([out['ax'], out['dx']] if c[0] == '0E1F' else [])])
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
