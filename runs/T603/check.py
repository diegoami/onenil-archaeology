#!/usr/bin/env python3
"""T603: the file routines of segment 232A run as machine code against plain models (F598)."""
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
    spec = importlib.util.spec_from_file_location(f't603_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['232A:1194', '232A:121C', '232A:1250', '232A:1284', '24BC:1341', '24BC:1304', '24BC:12CD', '24BC:10A4', '24BC:0FD6', '24BC:01C2', '24BC:101C',
            '24BC:0E82', '24BC:0802', '24BC:0637', '24BC:1389', '24BC:11E1', '24BC:1054', '26C9:0B53', '26C9:0B6D', '26C9:0BD2', '26C9:190A']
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

ENTRY = {'1194': (0x232A, 0x1194, True, 6), '121C': (0x232A, 0x121C, True, 8), '1250': (0x232A, 0x1250, True, 8), '1284': (0x232A, 0x1284, True, 14)}
RUNS = {'1194': 500, '121C': 700, '1250': 500, '1284': 1200}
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


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def pascal(text):
    return bytes([len(text)]) + text


def case(routine, words, ds=(), script=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(sorted(dict(script).items())))


def file_name(rng):
    return bytes(rng.choice(b'ABCDEFGH.:\\ ') for _ in range(rng.choice([0, 1, 8, 12, 40, 79, 80, 81, 120])))


def opening(rng):
    return tuple((rng.choice([0x98, rng.choice(CODES), rng.randrange(1, 65536), 5]), rng.choice([0, 0, 1, 1, 0x0246, 0x0247])) for _ in range(rng.randrange(1, 5)))


def quiet_ds(rng, name):
    return [(0xA3F1, bytes([rng.choice([0, 1, 1])])), (0xA334, rng.randbytes(1)), (0xDF00, rng.randbytes(6)), (NAME_AT, pascal(name))]


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('1194', 0)):
        error = rng.choice([0, 0xFF, 1, 2, 0x98, 0x100, 0x1FF, rng.randrange(65536)])
        ds = [(0xDF02, error.to_bytes(2, 'little'))]
        out.append(case('1194', [rng.choice([0, 1, 0x100, 0x101])], ds, {'06E5': (rng.choice([0, 1, 0x100, 0x101]),)}))
    for routine in ('121C', '1250'):
        for _ in range(runs.get(routine, 0)):
            name = file_name(rng)
            script = {'open': opening(rng), '0784': tuple(rng.choice([1, 1, 0, 0x100, 0x101]) for _ in range(5))}
            out.append(case(routine, [ORACLE.DS_SEG, NAME_AT], quiet_ds(rng, name), script))
    for _ in range(runs.get('1284', 0)):
        name = file_name(rng)
        size = rng.choice([0, 1, 2, 0x300, 0x1000, rng.randrange(0x1000)])
        read = rng.choice([0, 1, size, max(size - 1, 0), size + 1, rng.randrange(65536)])
        script = {'open': opening(rng), '0784': tuple(rng.choice([1, 0]) for _ in range(5)),
                  'read': ((read, rng.choice([0, 0, 1, 0x0247]), rng.randbytes(rng.choice([0, 16, 0x1000]))),)}
        out.append(case('1284', [ORACLE.DS_SEG, NAME_AT, ORACLE.REGIONS['buffer'], rng.choice([0, 2, 0x100]), size], quiet_ds(rng, name), script))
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
    routine, words = c[0], c[1]
    name = bytes(w.ds[NAME_AT + 1:NAME_AT + 1 + w.ds[NAME_AT]])
    if routine == '1194':
        model.retry_1194(w, words[0])
    elif routine == '121C':
        model.create_121c(w, name)
    elif routine == '1250':
        model.open_1250(w, name)
    else:
        model.load_1284(w, name, (words[2], words[3]), words[4])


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
        if out['al'] != w.al:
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

    def after(c, at, n):
        ds = state_of(c)[0]
        out = run(c)
        data = bytearray(ds)
        for i, value in out['ds']:
            data[i] = value
        return bytes(data[at:at + n])

    def named(out, name):
        return [x for x in out['calls'] if x[0] == name]

    def retry(error, stop, answer):
        return run(case('1194', [stop], [(0xDF02, error.to_bytes(2, 'little'))], {'06E5': (answer,)}))

    out = retry(0, 1, 1)
    need(out['al'] == 0 and not out['calls'] and not out['halted'], f'no error, nothing to retry: {out["calls"]}')
    out = retry(5, 0, 1)
    need(out['al'] == 1 and out['calls'] == [['06E5', b'try again'.hex()]], f'yes tries again: {out["calls"]}')
    out = retry(5, 0, 0x100)
    need(out['al'] == 0 and not out['halted'], 'a no in AL, not stopping')
    out = retry(5, 1, 0)
    need(out['halted'] and [x[0] for x in out['calls']] == ['06E5', 'halt'], f'a no with stop ends the program: {out["calls"]}')
    out = retry(0xFF, 0, 1)
    need(out['al'] == 0 and not out['calls'], 'the error 0xFF is not asked about')
    out = retry(0xFF, 1, 1)
    need(out['halted'] and [x[0] for x in out['calls']] == ['halt'], f'0xFF with stop: {out["calls"]}')
    out = retry(0x1FF, 0x100, 0)
    need(out['al'] == 0 and not out['halted'] and named(out, '06E5'), 'the stop byte is its low byte, the error a word')

    out = run(case('1194', [1], [(0xDF02, b'\x05\x00')]))
    need(out['halted'], 'an unanswered question is a no')

    def opened(routine, script, loud=1, size=16, name=b'SAVE1.1-0'):
        words = [ORACLE.DS_SEG, NAME_AT] + ([ORACLE.REGIONS['buffer'], 0, size] if routine == '1284' else [])
        return case(routine, words, [(0xA3F1, bytes([loud])), (0xA334, b'\x07'), (0xDF00, b'\x11\x22'), (NAME_AT, pascal(name))], script)

    out = run(opened('1250', {'open': ((7, 0),)}))
    need(out['al'] == 1 and named(out, 'open') == [['open', 0x3D02, 0, b'SAVE1.1-0'.hex()]], f'1250 opens: {out["calls"]}')
    need(run(opened('1250', {'open': ((5, 1),)}))['al'] == 0, '1250 fails')
    out = run(opened('1250', {'open': ((0x98, 1),)}))
    need(len(named(out, 'open')) == 1, 'an unanswered drive question is a no')
    out = run(opened('121C', {'open': ((7, 0),)}))
    need(out['al'] == 1 and named(out, 'open')[0][1] == 0x3C00, '121C makes the file')
    out = run(opened('121C', {'open': ((0x98, 1), (0x98, 1), (9, 0)), '0784': (0, 0)}))
    need(len(named(out, 'open')) == 3 and len(named(out, '0784')) == 2 and out['al'] == 1, f'121C asks again even after a no: {out["calls"]}')
    out = run(opened('1284', {'open': ((7, 0),), 'read': ((10, 0, bytes(range(16))),)}))
    need(out['al'] == 1 and [x[0] for x in out['calls']] == ['05C8', 'open', '05C8', 'read', 'close'], f'a load: {out["calls"]}')
    need(out['calls'][2][1] == b'loading SAVE1.1-0'.hex() and out['calls'][3] == ['read', 7, 16, ORACLE.REGIONS['buffer'], 0] and out['calls'][4] == ['close', 0x3E, 7],
         f'the calls of a load: {out["calls"]}')
    for count, flags, want, error in ((10, 0, 10, 0), (16, 0, 16, 0), (20, 0, 16, 0), (0, 0, 16, 0), (6, 1, 6, 6)):
        c = opened('1284', {'open': ((7, 0),), 'read': ((count, flags, b''),)})
        got = after(c, 0xDF00, 4)
        need(got == want.to_bytes(2, 'little') + error.to_bytes(2, 'little'), f'the count after {count}: {got.hex()}')
    need(after(opened('1284', {'open': ((7, 0),)}), 0xDF00, 4) == w16(16) + w16(0), 'a read that says nothing keeps the size asked, without an error')
    out = run(opened('1284', {'open': ((7, 0),)}, size=0))
    need([x[0] for x in out['calls']] == ['05C8', 'open', '05C8', 'close'], 'nothing is read for a size of 0')
    out = run(opened('1284', {'open': ((5, 1),)}))
    need(out['al'] == 0 and not named(out, 'read') and not named(out, 'close'), 'a file that does not open is not read')
    out = run(opened('1284', {'open': ((0, 0),)}))
    need(out['al'] == 1 and not named(out, 'read') and not named(out, 'close'), 'the handle 0 is neither read nor closed')
    out = run(opened('1284', {'open': ((7, 0),)}, loud=0))
    need([x[0] for x in out['calls']] == ['open', 'read', 'close'], 'a quiet load shows nothing')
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
