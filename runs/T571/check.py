#!/usr/bin/env python3
"""T571: the text field and its helpers run as machine code against plain models (F566)."""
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
    spec = importlib.util.spec_from_file_location(f't571_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['232A:0C5C', '232A:0A60', '232A:09BF', '232A:0BBA', '232A:0167', '232A:0E60', '232A:039D', '232A:099B', '24BC:034B', '24BC:0277', '24BC:0222', '24BC:04C0',
            '24BC:04FA', '24BC:0C17', '24BC:0C58', '24BC:098F', '24BC:01C2', '26C9:0B91', '26C9:0B6D', '26C9:0BD2', '26C9:0C6F', '26C9:0C9C', '26C9:0CFB', '26C9:1986']
RUNS = {'0C5C': 1500, '09BF': 300, '0167': 300, '0E60': 600}
SEED = 1
DS, SCREEN, DATA, CLOCK = ORACLE.DS_SEG, ORACLE.SCREEN, ORACLE.DATA, ORACLE.CLOCK
STRING, VARIABLE = 0x0100, 0x0600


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


def case(routine, words, ds=(), data=(), ticks=None):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(data), ticks if ticks is None else tuple(ticks))


CODES = [0x0E, 0x0F, 0x0D, 7, 7, 8, 8, 9, 0x0A, 0x20, 0x20, 0x41, 0x61, 0x7A, 0x7E, 0x2E, 0, 3, 0x0B, 0x0C, 0x7F, 0xFF, 0x105, 0x207]


def keys_of(rng):
    keys = [rng.choice(CODES + [rng.randrange(0x20, 0x7F)] * 8) for _ in range(rng.choice([0, 1, 2, 4, 9, 9]))]
    keys = [k for k in keys if k & 0xFF not in (1, 2, 0xCD)]
    return keys + [rng.choice([1, 2, 2]) | rng.choice([0, 0x100])]


def queue(keys, rng):
    return [(0xDE8E, w16(len(keys))), (0xDE90, b''.join(w16(k) for k in keys) + rng.randbytes(20 - 2 * len(keys))), (0xF918 + 7, b'\0'), (0xDE8C, w16(0))]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    pointer = lambda: rng.choice([0, 2, 0x1000, 0xF000, rng.randrange(0x10000)])
    for _ in range(runs['0C5C']):
        maxlen = rng.choice([1, 2, 3, 5, 8, 12, 20, 80, 255, rng.randrange(1, 40)])
        length = rng.choice([0, 1, maxlen - 1, maxlen, rng.randrange(0, min(maxlen, 20) + 1), rng.choice([0, 3, 0x20, 25])])
        text = bytes(rng.choice(b'abc XY  .z') for _ in range(max(length, 0)))
        column = rng.choice([1, 4, 36, rng.randrange(1, 60)])
        width = rng.choice([1, 2, 3, 9, 12, rng.randrange(1, 20)])
        row = rng.choice([23, 25, rng.randrange(1, 26)])
        ds = [(0xDD58, w16(pointer()) + w16(SCREEN)), (0xA332, bytes([rng.choice([0, 0, 1])])), (0xDD64, rng.randbytes(2)), *queue(keys_of(rng), rng)]
        if rng.random() < 0.3:                  # a long name in a narrow window, the cursor at the end: the window scrolls
            maxlen, width = rng.choice([20, 40]), rng.choice([2, 3, 5])
            text = bytes(rng.choice(b'abcdefg XY') for _ in range(rng.randrange(width, maxlen + 1)))
            ds[-4:] = queue([0x0A] + keys_of(rng)[-8:], rng)
        data = ((STRING, bytes([len(text)]) + text + rng.randbytes(8)),)
        out.append(case('0C5C', [DATA, STRING, maxlen, column, column + width, row], ds, data))
    for _ in range(runs['09BF']):
        row, column = rng.randrange(1, 26), rng.randrange(1, 81)
        ticks = [rng.choice([0, 1, 2, 3, 4, 5, 6, 9, 0x10000, 0x30003, rng.randrange(1 << 32)]) for _ in range(rng.choice([0, 1, 2, 5, 9]))]
        ds = [(0xDD58, w16(pointer()) + w16(SCREEN)), (0xDE26, w16(0) + w16(CLOCK)), (0xDE8E, w16(0)), (0xDE8C, w16(0)), (0xF918 + 7, b'\0')]
        out.append(case('09BF', [row, column, 0x1234], ds, ticks=ticks))             # the third word is the caller's frame, as a nested procedure is called
    for _ in range(runs['0167']):
        above = rng.choice([0, 1, 5, 0xFFFF, rng.randrange(0x10000)])
        below, last = rng.choice([above, (above - 1) & 0xFFFF, (above + 1) & 0xFFFF, rng.randrange(0x10000)]), rng.choice([above, (above + 1) & 0xFFFF, rng.randrange(0x10000)])
        out.append(case('0167', [above, below, last, rng.choice([1, 24, rng.randrange(1, 26)]), rng.choice([1, 80, rng.randrange(1, 81)])], ds=((0xDD5C, w16(pointer()) + w16(SCREEN)),)))
    for _ in range(runs['0E60']):
        top = rng.choice([1, 2, 5, 0x7F, 0x80, 0xFF, 0x101, 0x8000, 0xFFFF, rng.randrange(256)])
        value = rng.choice([0, 1, 2, top & 0xFF, (top - 1) & 0xFF, (top + 1) & 0xFF, rng.randrange(256)])
        key = rng.choice([4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 0x105, 0x206, rng.randrange(0x10000)])
        out.append(case('0E60', [DATA, VARIABLE, top], ds=((0xDE88, w16(key)),), data=((VARIABLE, bytes([value])),)))
    return out


def state_of(c):
    ds, screen, data = base_state()
    ds, data = bytearray(ds), bytearray(data)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    for at, raw in c[3]:
        data[at:at + len(raw)] = raw
    return bytes(ds), screen, bytes(data)


POPPED = {'0C5C': 16, '09BF': 8, '0167': 14, '0E60': 10}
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
        out = machine_of().run(c[0], ds, screen, data, list(c[1]), None if c[4] is None else list(c[4]))
        out['ds'] = changes(ds, out['ds'])
        out['screen'] = changes(screen, out['screen'])
        out['data'] = changes(data, out['data'])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine, words = c[0], c[1]
    if routine == '0C5C':
        model.field_0c5c(w, words[1], words[2], words[3], words[4], words[5])
    elif routine == '09BF':
        model.blink_09bf(w, words[0], words[1], c[4])
    elif routine == '0167':
        model.marks_0167(w, *words)
    else:
        model.step_0e60(w, words[1], words[2])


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
    if c[0] == '0C5C' and out['frames'] != w.frames:
        at = next((i for i, (a, b) in enumerate(zip(out['frames'], w.frames)) if a != b), min(len(out['frames']), len(w.frames)))
        bad.append(f"the screen or the cursor before key {at} differs")
    if c[0] == '09BF' and out['writes'] != w.writes:
        bad.append(f"writes {out['writes'][:4]} != {w.writes[:4]}")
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

    def edit(start, keys, maxlen=12, insert=0, width=9):
        ds = [(0xDD58, w16(0) + w16(SCREEN)), (0xA332, bytes([insert])), *queue(keys, random.Random(2))]
        _, screen, data, _ = run(case('0C5C', [DATA, STRING, maxlen, 36, 36 + width, 25], ds, ((STRING, bytes([len(start)]) + start),)))
        return bytes(data[STRING + 1:STRING + 1 + data[STRING]])

    cr, esc = 2, 1
    need(edit(b'Save1', [ord('x'), cr]) == b'X', 'the first key replaces the name with its capital')
    need(edit(b'Save1', [8, ord('x'), cr]) == b'Sxve1', 'after another key the character overwrites')
    need(edit(b'Save1', [8, ord('x'), cr], insert=1) == b'Sxave1', 'in insert mode it is put in')
    need(edit(b'Save1', [8, 8, 8, 8, 8, 0x20, ord('b'), cr]) == b'Save1 B', 'after a blank the letter is a capital')
    need(edit(b'Save1', [ord('x'), ord('y'), esc]) == b'Save1', 'Escape restores the name')
    need(edit(b'ab', [ord('q'), ord('r'), ord('s'), cr], maxlen=2) == b'Qs', 'at the maximum the last place is overwritten')
    need(edit(b'abc', [0x0A, 0x0F, cr]) == b'Ab', 'End then backspace deletes the last character; the first letter is shown in capitals and kept so')
    need(edit(b'abc ', [3, cr]) == b'Abc', 'trailing blanks are trimmed')
    _, screen, _, _ = run(case('0C5C', [DATA, STRING, 12, 36, 45, 25], ((0xDD58, w16(0) + w16(SCREEN)), *queue([cr], random.Random(2))), ((STRING, b'\x02ab'),)))
    row = 160 * 25 + 2 * 36 - 162
    need(bytes(screen[row:row + 18:2]) == b'Ab' + b'\xb1' * 7, 'the field: the name, then the shade to nine cells')
    out = run(case('09BF', [3, 5, 0], ((0xDD58, w16(0) + w16(SCREEN)), (0xDE26, w16(0) + w16(CLOCK)), (0xDE8E, w16(0)), (0xDE8C, w16(0)), (0xF918 + 7, b'\0')), ticks=[0, 2, 3, 5, 6]))[3]
    saved = out['writes'][-1][1]
    cursor = saved & 0xF000 | 0x0F02
    need([word for _, word in out['writes']] == [cursor, cursor, saved, saved, cursor, saved], 'the cursor shows for three clock units, then the cell for three')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], out['screen'], out['data'], out['writes'], out['frames'] if c[0] == '0C5C' else [], out['popped']])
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
