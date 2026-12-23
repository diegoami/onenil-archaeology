#!/usr/bin/env python3
"""T591: the file open and the screen set-up run as machine code against plain models (F586)."""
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
    spec = importlib.util.spec_from_file_location(f't591_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['24BC:10A4', '24BC:1341', '232A:12C0', '24BC:0FD6', '24BC:01C2', '24BC:101C', '24BC:0E82', '24BC:0802', '24BC:0637', '24BC:1485', '24BC:039D',
            '24BC:0222', '232A:0008', '232A:005E', '24BC:1AD5', '26C9:0B53', '26C9:0B6D', '26C9:0BD2', '26C9:190A']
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

ENTRY = {'10A4': (0x24BC, 0x10A4, False, 8), '1341': (0x24BC, 0x1341, True, 8), '12C0': (0x232A, 0x12C0, True, 4)}
RUNS = {'10A4': 1500, '1341': 500, '12C0': 500}
CODES = [0, 1, 2, 3, 4, 5, 8, 9, 0x25, 0x64, 0x65, 0x96, 0x98, 0x99, 0x9A, 0x9C, 0xA0, 0xA1, 0x1234, 0xFFFF]
NAME_AT = 0xDD70
_BASE = []
_IMAGE = {}


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        _BASE.append((bytes(ds), {name: rng.randbytes(ORACLE.SIZE) for name in ORACLE.REGIONS}))
    return _BASE[0]


def cs_text(at, seg=0x24BC):
    """the Pascal string of a code segment at `at`"""
    if not _IMAGE:
        _IMAGE.update(ORACLE.image())
    base = seg * 16 + at
    return bytes(_IMAGE[base + 1 + i] for i in range(_IMAGE[base]))


def pascal(text):
    return bytes([len(text)]) + text


def case(routine, words, ds=(), script=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(sorted(dict(script).items())))


def file_name(rng):
    return bytes(rng.choice(b'ABCDEFGH.:\\ ') for _ in range(rng.choice([0, 1, 8, 12, 40, 79, 80, 81, 120])))


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for routine in ('10A4', '1341'):
        for _ in range(runs.get(routine, 0)):
            name = file_name(rng)
            if rng.random() < 0.05 and name:
                name = name[:len(name) // 2] + b'\0' + name[len(name) // 2:]
            opens = tuple((rng.choice([0x98, 0x98, rng.choice(CODES), rng.randrange(65536)]), rng.choice([0, 1, 1, 0x0246, 0x0247]))
                          for _ in range(rng.randrange(1, 5)))
            script = {'open': opens, 'retry': tuple(rng.choice([1, 1, 0, 0x100, 0x101]) for _ in range(5))}
            ds = [(0xA3F1, bytes([rng.choice([0, 1, 1])])), (0xA334, rng.randbytes(1)), (0xDF02, rng.randbytes(4)), (NAME_AT, pascal(name))]
            words = [ORACLE.DS_SEG, NAME_AT, rng.choice([0x3D02, 0x3D00])] if routine == '10A4' else [ORACLE.DS_SEG, NAME_AT]
            out.append(case(routine, words, ds, script))
    for _ in range(runs.get('12C0', 0)):
        heap = ORACLE.REGIONS['heap'] << 16 | rng.choice([0, 2, 0x10])
        avail = rng.choice([0, 0x0F9F, 0x0FA0, 0x0FA1, 0x10000, 0x20000, 0xFFFF, 0x80000000, 0xFFFFFFFF, rng.randrange(2 ** 32), 0x10000000])
        files = tuple((rng.choice([0, 1, 1]), rng.randbytes(0x1000 if i == 0 else 0x300)) for i in range(2))
        script = {'maxavail': (avail,), 'getmem': (heap,), 'file': files}
        ds = [(0xDE1E, rng.randbytes(8)), (0xDD58, rng.randbytes(12))]
        out.append(case('12C0', [], ds, script))
    return out


def state_of(c):
    ds, regions = base_state()
    ds = bytearray(ds)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    return bytes(ds), dict(regions)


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
        seg, off, far, _ = ENTRY[c[0]]
        out = machine_of().run(seg, off, far, list(c[1]), ds, regions, dict(c[3]))
        out['ds'] = changes(ds, out['ds'])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    routine = c[0]
    name = bytes(w.ds[NAME_AT + 1:NAME_AT + 1 + w.ds[NAME_AT]])
    if routine == '10A4':
        model.open_10a4(w, name, c[1][2])
    elif routine == '1341':
        model.open_1341(w, name)
    else:
        model.screen_setup_12c0(w)


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, regions = state_of(c)
    w = model.World(ORACLE, ds, regions, dict(c[3]), cs_text)
    halted = False
    try:
        run_model(model, w, c)
    except ORACLE.Halt:
        halted = True
    except Exception as e:
        return [f'the model fails: {e!r}']
    bad = []
    if halted != out['halted']:
        bad.append(f"halted {out['halted']} != {halted}")
    for name, before, after in (('ds', ds, w.ds), *((n, regions[n], w.r[n]) for n in ORACLE.REGIONS)):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if json.loads(json.dumps(out['calls'])) != json.loads(json.dumps(w.env.calls)):
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.env.calls)) if a != b), min(len(out['calls']), len(w.env.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.env.calls)}: {out['calls'][first:first + 2]} != {w.env.calls[first:first + 2]}")
    if not halted:
        if c[0] == '1341' and out['al'] != w.al:
            bad.append(f"AL {out['al']} != {w.al}")
        if out['popped'] != ENTRY[c[0]][3]:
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

    def after(c, name, at, n):
        ds, regions = state_of(c)
        out = run(c)
        data = bytearray({'ds': ds, **regions}[name])
        for i, value in out[name]:
            data[i] = value
        return bytes(data[at:at + n])

    def opened(script, loud=1, mode=0x3D02, routine='10A4', name=b'SAVE1.1-0'):
        words = [ORACLE.DS_SEG, NAME_AT] + ([mode] if routine == '10A4' else [])
        return case(routine, words, [(0xA3F1, bytes([loud])), (0xA334, b'\x07'), (NAME_AT, pascal(name))], script)

    def messages(out):
        return [bytes.fromhex(x[1]) for x in out['calls'] if x[0] == '066F']

    c = opened({'open': ((9, 0),)})
    out = run(c)
    need(after(c, 'ds', 0xDF02, 4) == b'\0\0\x09\0', 'a handle is kept and the error word cleared')
    need([x for x in out['calls'] if x[0] == 'int21'] == [['int21', 0x3D02, 0, b'SAVE1.1-0'.hex()]], f"the DOS call: {out['calls']}")
    need(out['calls'][0] == ['05C8', b'seeking SAVE1.1-0'.hex(), 7], f"the notice: {out['calls'][0]}")
    for code, text in ((2, b'SAVE1.1-0 not found'), (3, b'Path not found'), (5, b'File access denied'), (0x99, b'Unknown command'), (4, b'Dos error 4'),
                       (65535, b'Dos error 65535'), (1, None), (0, None)):
        c = opened({'open': ((code, 1),)})
        need(messages(run(c)) == ([text] if text else []), f'the message of the error {code}: {messages(run_case(c))}')
        need(after(c, 'ds', 0xDF02, 4) == code.to_bytes(2, 'little') + b'\0\0', f'the error word {code}')
    out = run(opened({'open': ((5, 1),)}, loud=0))
    need([x[0] for x in out['calls']] == ['int21'], 'a quiet open says nothing')
    out = run(opened({'open': ((0x98, 1), (0x98, 1), (6, 0)), 'retry': (1, 0x101)}))
    need([x[0] for x in out['calls']].count('int21') == 3 and [x[0] for x in out['calls']].count('0784') == 2, f'the drive is asked for again: {out["calls"]}')
    out = run(opened({'open': ((0x98, 1),), 'retry': (0x100,)}))
    need([x[0] for x in out['calls']].count('int21') == 1, 'a no in AL ends the asking')
    out = run(opened({'open': ((0x98, 1),)}, loud=0))
    need('0784' not in [x[0] for x in out['calls']], 'a quiet open does not ask')
    out = run(opened({'open': ((0x98, 1),)}))
    need([x[0] for x in out['calls']].count('int21') == 1, 'an unanswered question ends the asking')
    for code, text in ((8, b'Not enough memory'), (0x25, b'Write error'), (0x64, b'Disk read error - read beyond end of file'), (0x65, b'Disk is full'),
                       (0x96, b'Disk is write-protected'), (0x9C, b'Disk seek error'), (0xA0, b'Device write fault'), (0xA1, b'Device read fault'),
                       (0x9A, b'Dos error 154')):
        out = run(opened({'open': ((code, 1),)}))
        need(messages(out) == [text], f'the message of the error {code}: {messages(out)}')
    for flags, want in ((0, 1), (1, 0)):
        need(run(opened({'open': ((5, flags),)}, routine='1341'))['al'] == want, f'1341 answers {want}')
    heap = ORACLE.REGIONS['heap'] << 16
    font, palette = bytes(range(256)) * 16, bytes(range(255, -1, -1)) * 3
    c = case('12C0', [], [(0xDE1E, b'\x11\x22\x33\x44\x55\x66\x77\x88')], {'maxavail': (0x10000,), 'getmem': (heap,), 'file': ((1, font), (1, palette))})
    out = run(c)
    need(after(c, 'ds', 0xDD58, 8) == b'\x11\x22\x33\x44\x55\x66\x77\x88' and after(c, 'ds', 0xDD60, 4) == heap.to_bytes(4, 'little'), 'the pointers')
    need(after(c, 'heap', 0, 0x0FA2) == bytes(0x0FA0) + base_state()[1]['heap'][0x0FA0:0x0FA2], 'the buffer is 4000 zero bytes')
    need(out['calls'][2:] == [['1284', b'1-0.tfn'.hex(), 0x1000], ['int10', 0x1100, 0x1000, 0x100, font[:64].hex()], ['1284', b'1-0.pal'.hex(), 0x300],
                              ['int10', 0x1012, 0, 0x10, palette[3:67].hex()]], f"the font and the palette: {[x[:2] for x in out['calls']]}")
    out = run(case('12C0', [], [], {'maxavail': (0x10000,), 'getmem': (heap,), 'file': ((0, b''), (0, b''))}))
    need(not [x for x in out['calls'] if x[0] == 'int10'], 'a file that cannot be read sets nothing')
    for avail, short in ((0x0FA0, False), (0x0F9F, True), (0x10000, False), (0x80000000, True)):
        out = run(case('12C0', [], [], {'maxavail': (avail,), 'getmem': (heap,)}))
        need(out['halted'] == short and (messages(out) == [b'Out of memory']) == short, f'{avail:#x} free: {out["calls"][:2]}')
    return bad


def record_now():
    rows = []
    for c in cases_of():
        out = run_case(c)
        rows.append([c[0], list(c[1]), out['ds'], *(out[n] for n in ORACLE.REGIONS), out['calls'], out['halted'], out['popped'], out['al']])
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
