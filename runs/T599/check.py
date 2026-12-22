#!/usr/bin/env python3
"""T599: the season list and the opening question run as machine code against plain models (F594)."""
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
    spec = importlib.util.spec_from_file_location(f't599_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:05D8', '1B55:0CF2', '1B55:0541', '1B55:04BB', '1B55:050B', '1B55:00C1', '232A:0098', '232A:07C9', '26C9:190A', '26C9:0A12', '26C9:0B53',
            '26C9:0B6D', '26C9:0BD2']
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

ENTRY = {'05D8': (0x05D8, False, 4), '0CF2': (0x0CF2, True, 4)}
RUNS = {'05D8': 1500, '0CF2': 700}
FRAME_BP = ORACLE.SP0 - 6                     # the frame of `05D8`, near, with one word pushed
_BASE = []
_IMAGE = {}


def base_state():
    if not _BASE:
        rng = random.Random(SEED)
        ds = bytearray(ORACLE.LISTING.data_bytes(0, 0x10000))
        for at, seg in ORACLE.POINTERS.items():
            ds[at:at + 4] = bytes(2) + seg.to_bytes(2, 'little')
        _BASE.append((bytes(ds), rng.randbytes(0x10000), {name: rng.randbytes(0x1000) for name in ORACLE.REGIONS}))
    return _BASE[0]


def cs_text(at):
    """the Pascal string of the code segment 1B55 at `at`"""
    if not _IMAGE:
        _IMAGE.update(ORACLE.image())
    base = 0x1B55 * 16 + at
    return bytes(_IMAGE[base + 1 + i] for i in range(_IMAGE[base]))


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def case(routine, words, ds=(), script=()):
    return (routine, tuple(w & 0xFFFF for w in words), tuple(ds), tuple(sorted(dict(script).items())))


def data_files(rng):
    """what the directory search gives, whether each file opens and what its first bytes are"""
    n = rng.choice([0, 0, 1, 1, 2, 3, 9, 10, 17, 39, 40, 41, 45])
    found = [(0, rng.choice([b'ENGL-95.DAT', b'SCOT-94.DAT', b'X.DAT'])) for _ in range(n)] + [(rng.choice([18, 1, 0x100]), b'')]
    opens = tuple(rng.choice([1, 1, 1, 0]) for _ in range(n + 1))
    reads = []
    for _ in range(n + 1):
        reads += [bytes([rng.choice([0, 1, 2, 3, 7, 8, rng.randrange(256)])]), w16(rng.choice([0, 1, 1900, 1994, 1996, 2000, 2009, 2010, 65535, rng.randrange(65536)]))]
    return tuple(found), opens, tuple(reads), sum(opens[:min(n, 40)])


def selector(rng, count):
    """what the list selector leaves: the line, the first line and the code, ending with code 2 on a line of a counted file"""
    out = [(rng.randrange(0, 10), rng.choice([1, 2, 5, 9, 33, 41, 0xFFF8, 0xFFFF]), rng.choice([0, 1, 3])) for _ in range(rng.choice([0, 0, 1, 2]))]
    chosen = rng.randrange(1, max(count, 1) + 1)
    row = rng.randrange(0, min(chosen, 9) + 1)
    out.append((row, chosen + 1 - row, 2))
    return tuple(out)


def cases_of(runs=RUNS, seed=SEED):
    rng = random.Random(seed + 1)
    out = []
    for _ in range(runs.get('05D8', 0)):
        found, opens, reads, count = data_files(rng)
        script = {'find': found, '1250': opens, '1208': reads, '0FD7': selector(rng, count)}
        ds = [(0xF924, w16(rng.choice([0, 18]))), (0x0EAA, bytes([rng.randrange(10)])), (0x0EAC, w16(rng.choice([1, 2, 3, 9, 30, 41, 0xFFF9, 0xFFFF]))),
              (0xDE88, bytes([rng.choice([0, 1, 2, 13])])), (0xDCD8, rng.randbytes(4))]
        out.append(case('05D8', [0x1234], ds, script))
    for _ in range(runs.get('0CF2', 0)):
        script = {'06E5': (rng.choice([0, 0, 1, 1, 0x100, 0x101, 0xFF]),), '0C3A': tuple(rng.choice([0, 0, 1, 1, 0x100, 0x101]) for _ in range(rng.randrange(8))),
                  '1194': tuple(rng.choice([1, 1, 0, 0x100]) for _ in range(rng.randrange(8)))}
        out.append(case('0CF2', [], [], script))
    return out


def state_of(c):
    ds, ss, regions = base_state()
    ds = bytearray(ds)
    for at, raw in c[2]:
        ds[at:at + len(raw)] = raw
    return bytes(ds), ss, dict(regions)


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
        ds, ss, regions = state_of(c)
        off, far, _ = ENTRY[c[0]]
        out = machine_of().run(off, far, list(c[1]), ds, ss, regions, dict(c[3]))
        out['ds'] = changes(ds, out['ds'])
        for name in ORACLE.REGIONS:
            out[name] = changes(regions[name], out[name])
        del out['ss']
        _OUT[c] = out
    return _OUT[c]


def run_model(model, w, c):
    if c[0] == '05D8':
        model.season_list_05d8(w, FRAME_BP)
    else:
        model.opening_0cf2(w)


def compare(c, model=MODEL):
    out = run_case(c)
    if not out['returned']:
        return ['did not return']
    ds, ss, regions = state_of(c)
    w = model.World(ORACLE, ds, ss, regions, dict(c[3]), cs_text)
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
    for name, before, after in (('ds', ds, w.m[ORACLE.DS_SEG]), *((n, regions[n], w.m[seg]) for n, seg in ORACLE.REGIONS.items())):
        got = changes(before, bytes(after))
        if got != out[name]:
            bad.append(f'{name}: machine {out[name][:6]} model {got[:6]}')
    if json.loads(json.dumps(out['calls'])) != json.loads(json.dumps(w.env.calls)):
        first = next((i for i, (a, b) in enumerate(zip(out['calls'], w.env.calls)) if a != b), min(len(out['calls']), len(w.env.calls)))
        bad.append(f"calls differ at {first} of {len(out['calls'])}/{len(w.env.calls)}: {out['calls'][first:first + 2]} != {w.env.calls[first:first + 2]}")
    if not halted:
        if c[0] == '0CF2' and out['al'] != w.al:
            bad.append(f"AL {out['al']} != {w.al}")
        if out['popped'] != ENTRY[c[0]][2]:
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

    def calls(out, name):
        return [x for x in out['calls'] if x[0] == name]

    none = case('05D8', [0x1234], [(0xF924, w16(0))], {'find': ((18, b''),)})
    out = run(none)
    need(out['halted'] and [x[0] for x in out['calls']][-2:] == ['24BC:0702', '26C9:0116'] and calls(out, '24BC:0702')[0][1] == b'Cannot find any data files'.hex(),
         f'no data file: {out["calls"][-2:]}')
    one = {'find': ((0, b'ENGL-95.DAT'), (18, b'')), '1250': (1,), '1208': (b'\x02', w16(1995))}
    c = case('05D8', [0x1234], [(0xF924, w16(0))], one)
    out = run(c)
    need(not out['halted'] and not calls(out, '232A:099B'), 'one file is taken without asking')
    need(calls(out, '232A:052F') == [], 'and nothing is drawn')
    two = {'find': ((0, b'ENGL-95.DAT'), (0, b'SCOT-94.DAT'), (18, b'')), '1250': (1, 1), '1208': (b'\x02', w16(1995), b'\x01', w16(2000)), '0FD7': ((2, 1, 2),)}
    c = case('05D8', [0x1234], [(0xF924, w16(0)), (0x0EAC, w16(1))], two)
    out = run(c)
    texts = [bytes.fromhex(x[2]) for x in calls(out, '232A:041B')]
    need(texts[1] == b'1994/95' and texts[3] == b'1999/00', f'the seasons: {texts}')
    need(after(c, 0xDCD8, 1) == b'\x01' and after(c, 0xDCDA, 2) == w16(2000), 'the second line is chosen')
    zero = dict(one, **{'1208': (b'\x00', w16(0))})
    zero['find'] = ((0, b'A.DAT'), (0, b'B.DAT'), (18, b''))
    zero['1250'] = (1, 1)
    zero['1208'] = (b'\x00', w16(0), b'\x00', w16(9))
    zero['0FD7'] = ((1, 1, 2),)
    out = run(case('05D8', [0x1234], [(0xF924, w16(0)), (0x0EAC, w16(1))], zero))
    texts = [bytes.fromhex(x[2]) for x in calls(out, '232A:041B')]
    need(texts[1] == b'65535/00' and texts[3] == b'8/09', f'the years 0 and 9: {texts}')
    many = {'find': tuple((0, b'E.DAT') for _ in range(45)) + ((18, b''),), '1250': (1,) * 45, '1208': (b'\x00', w16(1996)) * 45, '0FD7': ((0, 33, 2),)}
    out = run(case('05D8', [0x1234], [(0xF924, w16(0)), (0x0EAC, w16(33))], many))
    need(len(calls(out, '26B8:003E')) == 40 and calls(out, '232A:0FD7')[0][4] == 40, 'at most forty files are counted')
    need(len(calls(out, '232A:041B')) == 16, f'eight lines from the thirty-third: {len(calls(out, "232A:041B"))}')

    out = run(case('0CF2', [], [], {'06E5': (0,)}))
    need([x[0] for x in out['calls']] == ['232A:052F', '232A:06E5', '1B55:0AE5', '1B55:0730', '1B55:0BA1'] and out['al'] == 0, f'a new game: {out["calls"]}')
    need(out['calls'][1][1] == b'Do you want to load a saved game'.hex(), 'the question')
    out = run(case('0CF2', [], [], {'06E5': (1,), '0C3A': (1, 1)}))
    need(out['calls'][2:] == [['1B55:0C3A', 1, 1], ['1B55:0730', 0], ['1B55:0C3A', 1, 0]] and out['al'] == 1, f'a load: {out["calls"]}')
    out = run(case('0CF2', [], [], {'06E5': (1,), '0C3A': (0, 1, 0, 1), '1194': (1, 1)}))
    need([x[0] for x in out['calls']].count('232A:1194') == 2 and [x[0] for x in out['calls']].count('1B55:0C3A') == 4, f'retried: {out["calls"]}')
    out = run(case('0CF2', [], [], {'06E5': (1,), '0C3A': (0, 0), '1194': (0, 0)}))
    need([x[0] for x in out['calls']].count('1B55:0C3A') == 2 and out['al'] == 1, f'given up, still a load: {out["calls"]}')
    need(run(case('0CF2', [], [], {'06E5': (0x100,)}))['al'] == 0, 'the answer is its low byte')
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
