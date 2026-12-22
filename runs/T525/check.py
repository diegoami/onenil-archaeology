#!/usr/bin/env python3
"""T525: nine club, text and quit routines run as machine code against plain models (F520)."""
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
    spec = importlib.util.spec_from_file_location(f't525_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:013C', '1B55:0DE2', '1B55:0E40', '1B55:0F3B', '1B55:1542', '1B55:357B', '1B55:364E', '1B55:3B02', '1B55:795A', '1B55:00C1', '1B55:0EA2', '1B55:0E7A',
            '1B55:265B', '1B55:35F5', '232A:01E3', '232A:0283', '232A:030C', '232A:039D', '232A:041B', '232A:06E5', '232A:07C9', '232A:1194', '24BC:005A', '26C9:0CFB',
            '26C9:0B91', '26C9:0BFE', '26C9:0A2A']
RUNS = {'013C': 700, '0F3B': 500, '1542': 500, '357B': 300, '364E': 300, '3B02': 500, '795A': 300, '0DE2': 200, '0E40': 200}
SEED = 1
DS = ORACLE.DS_SEG
TEXTS = [(0x1B55, 0x012C), (0x1B55, 0x0E04), (0x1B55, 0x0E22), (0x232A, 0x118A)]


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


def pstr(raw):
    return bytes([len(raw)]) + raw


def heap(variable, offset, raw):
    region, base = ORACLE.POINTERS[variable]
    return (region, (base + offset) & 0xFFFF, raw)


def case(routine, words, ds=(), patches=(), answers=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(patches), tuple(answers))


def queue(keys, rng):
    return [(0xDE8E, w16(len(keys))), (0xDE90, b''.join(w16(k) for k in keys) + rng.randbytes(20 - 2 * len(keys))), (0xF872, w16(0xC8))]


def question_keys(rng, n):
    """keys of `n` questions: each some keys outside the set, then a key of it (Y, y, N, n, code 1)"""
    out = []
    for _ in range(n):
        out += [rng.choice(b'abxq12 ') for _ in range(rng.choice([0, 0, 1]))]
        out.append(rng.choice([ord('Y'), ord('y'), ord('N'), ord('n'), 1]) | rng.choice([0, 0x100]))
    return out[:10]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    place = lambda: (rng.choice([1, 14, 23, rng.randrange(1, 26)]), rng.choice([10, 19, 40, rng.randrange(1, 80)]))
    name = lambda most: bytes(rng.choice(b'abcXYZ .. -12{}@`') for _ in range(rng.choice([0, 1, 2, 3, 4, 5, rng.randrange(most + 1), most])))
    for _ in range(runs['013C']):
        which = rng.choice([0, 1, 2, 3, rng.randrange(256)])
        ds = [(0xDCD8, bytes([which])), (0xDCDA, w16(rng.choice([0, 5, 9, 10, 95, 99, 100, 1995, rng.randrange(65536)])))]
        if which != 2:
            ds.append(((0x9A2C + 16 * which) & 0xFFFF, pstr(name(rng.choice([15, 15, 20])))))
        out.append(case('013C', [], ds))
    for _ in range(runs['0F3B']):
        club = rng.choice([0, rng.randrange(1, 177), rng.randrange(1, 177)])
        row, col = place()
        text = rng.randbytes(rng.choice([0, 1, 8, 15]))
        patches = [heap(0xD7B2, 16 * club - 16, pstr(text)), heap(0xD7C2, 62 * (club - 1) + 0x37, bytes([rng.choice([0, 1, 4, 6, 7, 0x7F, 0x80, 0xFF, rng.randrange(256)])]))]
        ds = [(0xDCBA, bytes([rng.choice([club, 0, 7])])), (0xDCBB, bytes([rng.choice([0, club & 0xFF, 9])])), (0xDD64, rng.randbytes(4)), (0xA1BC, rng.randbytes(128))]
        out.append(case('0F3B', [club, row, col], ds, patches))
    for _ in range(runs['1542']):
        value = rng.choice([0, 0x11, 0x99, 0xFF, 0x12, 0x21, 0xF0, 0x0F, rng.randrange(65536)])
        row, col = place()
        out.append(case('1542', [value, row, col], ds=((0xDD64, rng.randbytes(4)),)))
    for routine in ('357B', '364E'):
        for _ in range(runs[routine]):
            club = rng.randrange(1, 177)
            rec = 62 * (club - 1)
            staff = rng.randrange(1, 900)
            first = rng.randrange(1, 900)
            patches = [heap(0xD7C2, rec + 0x30, w16(staff)), heap(0xDCC8, 4 * staff + 2, bytes([rng.choice([0, 1, 100, 255, rng.randrange(256)])])),
                       heap(0xD7C2, rec + 0x33, bytes([rng.choice([0, 1, 0xB1, 0xC1, 255, rng.randrange(256)])])),
                       heap(0xD7C2, rec + 0x36, bytes([rng.choice([0, 0, 1, 255, rng.randrange(256)])])), heap(0xD7C2, rec, w16(first)),
                       heap(0xD7BA, 8 * first + 5, bytes([rng.choice([0, 255, rng.randrange(256)])]))]
            out.append(case(routine, [club], ds=((0xD935 + club, bytes([rng.choice([0, 200, 255, rng.randrange(256)])])),), patches=patches))
    for _ in range(runs['3B02']):
        a = rng.choice([0, 1, 2, rng.randrange(52), rng.randrange(256)])
        row, col = place()
        patches = [heap(0xD7D2, 0, bytes([rng.choice([(a - 1) & 0xFF, a & 0xFF, rng.randrange(256)])]))]
        ds = [(0xA26A + a, bytes([rng.choice([0, 1, 9])])), (0x10C7 + a, bytes([rng.randrange(8)])), (0x1101 + a, bytes([rng.choice([0, 0, 1, 20, 255])])),
              (0xDD64, rng.randbytes(4))]
        out.append(case('3B02', [a, row, col], ds, patches))
    for _ in range(runs['795A']):
        text = rng.choice([name(20), b'ABCDEFGHIJKLMNOPQRST'[:rng.randrange(14, 21)]]) + rng.choice([b'', b'.DAT', b'.1-0', b'..'])
        dest = rng.randrange(0x4000, 0x5000)
        out.append(case('795A', [ORACLE.REGIONS['heap'], dest], ds=((0xD731, pstr(text[:40])),)))
    for routine in ('0DE2', '0E40'):
        for _ in range(runs[routine]):
            answers = [rng.choice([0, 0, 1]) for _ in range(rng.choice([0, 1, 2, 3]))] + [rng.choice([1, 1, 0x55])]
            error = rng.choice([0, 5, 0xFF, 0x100, rng.randrange(1, 65536)])
            keys = question_keys(rng, 2 if routine == '0E40' else 0) + question_keys(rng, len(answers))
            keys = keys[:10]
            ds = [(0xDF02, w16(error)), (0xA336, b'\0'), (0xDD64, rng.randbytes(2)), (0xA2A6, rng.randbytes(2)), *queue(keys, rng)]
            patches = [heap(0xD7D2, 0xF4, bytes([rng.choice([0, 0, 1, 0xFF])]))] if routine == '0E40' else []
            out.append(case(routine, [], ds, patches, answers))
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


POPPED = {'013C': 2, '0DE2': 4, '0E40': 4, '0F3B': 10, '1542': 10, '357B': 6, '364E': 6, '3B02': 10, '795A': 4}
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


def usable(c):
    """the model reads the keys and save answers it is given; a case in which it would want more is not run (the machine would wait)"""
    ds, regions = state_of(c)
    w = MODEL.World(ds, regions, ORACLE.POINTERS, texts(), c[4])
    try:
        run_model(MODEL, w, c)
    except (RuntimeError, IndexError):
        return False
    return True


def run_case(c):
    if c not in _OUT:
        ds, regions = state_of(c)
        out = machine_of().run(c[0], ds, regions, list(c[1]), c[4])
        out['ds'] = changes(out['pointers'], out['ds'])
        del out['pointers']
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '013C':
        model.file_name_013c(w)
    elif routine == '0DE2':
        model.save_until_done_0de2(w)
    elif routine == '0E40':
        model.quit_0e40(w)
    elif routine == '0F3B':
        model.club_line_0f3b(w, *words)
    elif routine == '1542':
        model.score_1542(w, *words)
    elif routine == '357B':
        model.value_357b(w, words[0])
    elif routine == '364E':
        model.value_364e(w, words[0])
    elif routine == '3B02':
        model.entry_3b02(w, *words)
    else:
        model.base_name_795a(w, 'heap', words[1])


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, regions = state_of(c)
    pointed = bytearray(ds)
    for at, (region, offset) in ORACLE.POINTERS.items():
        pointed[at:at + 4] = w16(offset) + w16(ORACLE.REGIONS[region])
    w = model.World(bytes(pointed), regions, ORACLE.POINTERS, texts(), c[4])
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
        bad.append(f"calls {out['calls']} != {w.calls}")
    if w.ax is not None and (out['ax'], out['dx']) != (w.ax, w.dx):
        bad.append(f"DX:AX {out['dx']:04X}{out['ax']:04X} != {w.dx:04X}{w.ax:04X}")
    if out['df'] != w.df:
        bad.append(f"the direction flag is {out['df']}, not {w.df}")
    if out['popped'] != POPPED[c[0]]:
        bad.append(f"popped {out['popped']}")
    if (out['ds_reg'], out['bp']) != (ORACLE.DS_SEG, 0x1234):
        bad.append(f"DS {out['ds_reg']:04X} BP {out['bp']:04X}")
    return bad


_CASES = []


def kept_cases():
    """the cases whose keys and save answers suffice"""
    if not _CASES:
        _CASES.extend(c for c in cases_of() if c[0] not in ('0DE2', '0E40') or usable(c))
    return _CASES


def all_problems(model=MODEL, cases=None, first=False):
    bad = []
    for i, c in enumerate(cases if cases is not None else kept_cases()):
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
        ds, _ = state_of(c)
        ds = bytearray(ds)
        for at, value in out['ds']:
            ds[at] = value
        return ds, out

    for which, name, number, want in ((0, b'England', 95, b'ENGL-95.DAT'), (0, b'S. Africa', 4, b'SAFR-04.DAT'), (0, b'Fa', 100, b'FA---00.DAT'), (2, b'', 96, b'TRIA-96.DAT'), (0, b'.' * 15 + b'ab', 1, b'-----01.DAT'[:4] + b'-01.DAT')):
        ds, _ = run(case('013C', [], ds=((0xDCD8, bytes([which])), (0xDCDA, w16(number)), (0x9A2C, pstr(name)))))
        need(bytes(ds[0xD68C:0xD68D + len(want)]) == pstr(want), f'the file name of {name} {number}: {bytes(ds[0xD68D:0xD68D + 16])}')
    for marked, answers, called in ((0, b'N', []), (0, b'YN', [['0116']]), (1, b'Y', [['0C3A', 0, 0], ['0116']]), (0, b'YY', [['0C3A', 0, 0], ['0116']])):
        keys = list(answers)
        _, out = run(case('0E40', [], ds=((0xDF02, w16(0)), (0xA336, b'\\0'), *queue(keys, random.Random(5))), patches=[heap(0xD7D2, 0xF4, bytes([marked]))], answers=(1,)))
        need(out['calls'] == called, f'quit with the mark {marked} and the answers {answers}: {out["calls"]}')
    _, out = run(case('0DE2', [], ds=((0xDF02, w16(5)), (0xA336, b'\\0'), *queue([ord('Y'), ord('N')], random.Random(5))), answers=(0, 0)))
    need(out['calls'] == [['0C3A', 0, 0]] * 2, 'a failed save is tried again for Y and given up for N')
    return bad


def record_now():
    rows = []
    for c in kept_cases():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *[out[n] for n in ORACLE.REGIONS], out['calls'], out['popped'], *([out['ax'], out['dx']] if c[0] in ('357B', '364E') else [])])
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
    print(f'{len(kept_cases())} cases, {len(bad)} problems')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
