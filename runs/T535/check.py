#!/usr/bin/env python3
"""T535: the runtime's random generator (`24BC:0CDC`, `0D01`, `0D1C`, `0CA0`) and set and string helpers (`26C9:0C81`, `0D94`, `0DAA`), run as machine code against plain models (F530)."""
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
    spec = importlib.util.spec_from_file_location(f't535_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'random-r0001.json'
ROUTINES = ['24BC:0CA0', '24BC:0CDC', '24BC:0D01', '24BC:0D1C', '26C9:0C81', '26C9:0D94', '26C9:0DAA']
COUNT = 200
SEED = 1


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


# ---- the cases ------------------------------------------------------------------------------------------------------------------------------------------------------

S1, S2, S3, DS = MODEL.S1, MODEL.S2, MODEL.S3, MODEL.DS
W16 = lambda v: (v & 0xFFFF).to_bytes(2, 'little')


def rbytes(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def word(rng):
    return rng.choice([rng.randrange(0x10000), rng.randrange(0x10000), 0, 1, 2, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(40)])


def base(routine, args=(), mem=None, near=False, model=None):
    return {'routine': routine, 'args': list(args), 'mem': dict(mem or {}), 'near': near, 'model': model}


def cdc_case(rng):
    seed, n, off = word(rng), word(rng), rng.randrange(0, 0xFF00)
    return base('24BC:0CDC', [S1, off, n], {S1 * 16 + off: W16(seed)}, model=lambda st: MODEL.rand_from(st, S1, off, n))


def rand_case(rng):
    seed, n, off = word(rng), word(rng), rng.randrange(0, 0xFF00)
    return base('24BC:0D01', [n], {DS * 16 + MODEL.SEEDPTR: W16(off) + W16(S2), S2 * 16 + off: W16(seed)}, model=lambda st: MODEL.rand(st, n))


def chance_case(rng):
    seed, off = word(rng), rng.randrange(0, 0xFF00)
    n = rng.choice([0, 1, 2, 3, 5, 100, 0x100, 0x200, 0x8000, 0xFFFF, rng.randrange(0x10000)])
    return base('24BC:0D1C', [n], {DS * 16 + MODEL.SEEDPTR: W16(off) + W16(S2), S2 * 16 + off: W16(seed)}, model=lambda st: MODEL.one_chance(st, n))


def init_case(rng):
    mem = {DS * 16 + 0xDE80: rbytes(rng, 0x80)}
    return base('24BC:0CA0', mem=mem, near=True, model=MODEL.init)


def string_case(rng):
    count = rng.choice([0, 1, 2, rng.randrange(0, 40), 255, 256, 257, rng.randrange(0, 0x400)])
    do, so = rng.randrange(0, 0x8000), rng.randrange(0, 0x8000)
    mem = {S1 * 16 + do: rbytes(rng, 0x40), S3 * 16 + so: rbytes(rng, count + 8)}
    return base('26C9:0C81', [S1, do, S3, so, count], mem, model=lambda st: MODEL.chars_to_string(st, (S1, do), (S3, so), count))


def empty_case(rng):
    do, low = rng.randrange(0, 0xFF00), word(rng)
    return base('26C9:0D94', [S1, do, low], {S1 * 16 + do: rbytes(rng, 40)}, model=lambda st: MODEL.empty_set(st, (S1, do), low))


def include_case(rng):
    do, element = rng.randrange(0, 0xFF00), word(rng)
    return base('26C9:0DAA', [S1, do, element], {S1 * 16 + do: rbytes(rng, 40)}, model=lambda st: MODEL.include(st, (S1, do), element))


KINDS = {'cdc': cdc_case, 'rand': rand_case, 'chance': chance_case, 'init': init_case, 'string': string_case, 'empty': empty_case, 'include': include_case}
# the words the far helpers with a destination pointer leave on the stack (the pointer stays for the caller: `retf 6` pops the count and source, `retf 2` the element)
LEFT = {'26C9:0C81': 4, '26C9:0D94': 4, '26C9:0DAA': 4}


def cases_of(kind, count, seed=0):
    return [KINDS[kind](random.Random(seed * 100003 + n)) for n in range(count)]


def run_machine(case):
    seg, off = (int(x, 16) for x in case['routine'].split(':'))
    return ORACLE.call(seg=seg, off=off, near=case['near'], args=case['args'], regs={}, mem=case['mem'])


def initial_mem(case):
    mem = {DS: bytearray(ORACLE.data()), S1: bytearray(0x10000), S2: bytearray(0x10000), S3: bytearray(0x10000)}
    for a, raw in case['mem'].items():
        for base_seg in mem:
            d = a - base_seg * 16
            if 0 <= d < 0x10000:
                mem[base_seg][d:d + len(raw)] = raw
                break
    return mem


def run_model(case, model=MODEL):
    st = model.State(initial_mem(case))
    fn = case['model']
    if fn is MODEL.init:
        fn = model.init
    elif model is not MODEL:
        fn = rebind(case, model)
    return st, fn(st)


def rebind(case, model):
    """the same case's model call, on a mutant model"""
    r, a, mem = case['routine'], case['args'], case['mem']
    if r == '24BC:0CDC':
        return lambda st: model.rand_from(st, a[0], a[1], a[2])
    if r == '24BC:0D01':
        return lambda st: model.rand(st, a[0])
    if r == '24BC:0D1C':
        return lambda st: model.one_chance(st, a[0])
    if r == '26C9:0C81':
        return lambda st: model.chars_to_string(st, (a[0], a[1]), (a[2], a[3]), a[4])
    if r == '26C9:0D94':
        return lambda st: model.empty_set(st, (a[0], a[1]), a[2])
    return lambda st: model.include(st, (a[0], a[1]), a[2])


def compare(label, out, case, model=MODEL):
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        st, result = run_model(case, model)
    except Exception as e:
        return [f'{label}: the model failed: {e!r}']
    problems = []
    if out['events'] != st.events:
        problems.append(f'{label}: the events are {out["events"]}, the model says {st.events}')
    want_sp = 0xF000 - LEFT.get(case['routine'], 0)
    if out['sp'] != want_sp:
        problems.append(f'{label}: SP ends at {out["sp"]:04X}, not {want_sp:04X}')
    if result:
        for reg, v in result.items():
            if out[reg] != v:
                problems.append(f'{label}: {reg} is {out[reg]:04X}, the model says {v:04X}')
    got = [out['ds_bytes']] + out['seg_bytes']
    for name, mine, have in zip(('DS', 'S1', 'S2', 'S3'), (st.mem[DS], st.mem[S1], st.mem[S2], st.mem[S3]), got):
        if have != bytes(mine):
            a = next(i for i in range(0x10000) if have[i] != mine[i])
            problems.append(f'{label}: {name} byte {a:04X} is {have[a]:02x}, the model says {mine[a]:02x}')
    return problems


_OUT = {}


def all_problems(model=MODEL, cases=None, kinds=None, count=COUNT, seed=SEED, first=False):
    problems = []
    for kind in (kinds or KINDS):
        for n, case in enumerate(cases_of(kind, count, seed)):
            key = (kind, n, count, seed)
            if key not in _OUT:
                _OUT[key] = run_machine(case)
            problems += compare(f'{kind} case {n}', _OUT[key], case, model)
            if first and problems:
                return problems
    return problems


# ---- the instructions, the call sites -----------------------------------------------------------------------------------------------------------------------------

OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')
HEAD = re.compile(r'^; ---- routine (\w+:\w+)\b')


def cited_now():
    out = []
    for r in ROUTINES:
        name, body = routine_lines(r)
        for line in body:
            m = OPERAND.match(line)
            if m:
                out.append([f'{r}:{m.group(1)}', m.group(2).strip()])
    return out


def call_sites():
    """({routine: number of direct calls in the whole listing}, {next instruction after a call of 24BC:0D1C: count})"""
    sites = {r: 0 for r in ROUTINES}
    follow = {}
    for path in sorted(CODE.glob('seg_*.asm')):
        rows = []
        for line in path.read_text().splitlines():
            m = OPERAND.match(line)
            if m:
                rows.append(m.group(2).strip())
        for k, ins in enumerate(rows):
            for r in ROUTINES:
                seg, off = r.split(':')
                near = re.fullmatch(r'call 0x([0-9a-f]+)', ins)
                if re.search(rf'\bcall far {r}\b', ins) or (near and path.name.startswith(f'seg_{seg}_') and int(near.group(1), 16) & 0xFFFF == int(off, 16)):
                    sites[r] += 1
                    if r == '24BC:0D1C':
                        after = rows[k + 1].split(';')[0].strip()
                        follow[after] = follow.get(after, 0) + 1
    return sites, follow


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    problems = []
    now = pins_now()
    for r, v in record['pins'].items():
        if now.get(r) != v:
            problems.append(f'{r} changed in the listing')
    if cited_now() != record['cited']:
        problems.append('a cited instruction changed')
    sites, follow = call_sites()
    if sites != record['call_sites'] or follow != record['after_0d1c']:
        problems.append('the call sites changed')
    return problems


# ---- the named claims ------------------------------------------------------------------------------------------------------------------------------------------------

def claim_problems(model=MODEL):
    problems = []

    def need(ok, text):
        if not ok:
            problems.append(text)

    def run(case, label):
        out = run_machine(case)
        problems.extend(compare(label, out, case, model))
        return out

    def seedmem(seed):
        return {DS * 16 + MODEL.SEEDPTR: W16(0x100) + W16(S2), S2 * 16 + 0x100: W16(seed)}
    # n = 0 and n = 1 answer 1; n > 0x7FFF is unsigned
    for seed, n in ((0x1234, 0), (0x1234, 1), (0x0000, 0x8000), (0x9999, 0xFFFF), (0xFFFF, 0xFFFF)):
        out = run(base('24BC:0D01', [n], seedmem(seed), model=lambda st, n=n: MODEL.rand(st, n)), f'rand seed {seed:04X} n {n:04X}')
        x = (seed * 0x7ABD + 0x1B0F) % 0x10000
        need(out.get('ax') == (x * n >> 16) + 1 and out.get('dx') == out.get('ax'), f'0D01({n:#x}) with seed {seed:#x} is not (x\' * n >> 16) + 1')
        need(out.get('seg_bytes', [b''] * 3)[1][0x100:0x102] == W16(x), f'0D01 does not store the new seed {x:#x}')
    # 0D1C: AX = 1 when the draw is 1, else the draw's high byte with AL = 0
    for seed, n, hit in ((0x0000, 1, True), (0x1234, 0x400, False), (0xFFFF, 0x300, False)):
        x = (seed * 0x7ABD + 0x1B0F) % 0x10000
        r = (x * n >> 16) + 1
        out = run(base('24BC:0D1C', [n], seedmem(seed), model=lambda st, n=n: MODEL.one_chance(st, n)), f'chance seed {seed:04X} n {n:04X}')
        need((r == 1) == hit and out.get('ax') == (1 if r == 1 else r & 0xFF00), f'0D1C({n}) with seed {seed:#x}: draw {r}, AX {out.get("ax")}')
        need(hit or out.get('ax', 0) >> 8 != 0, 'the second kind of 0D1C case does not show a nonzero AH')
    # full period: 65536 draws from seed 0 visit every seed once (the model is compared with the machine above)
    seen, x = set(), 0
    for _ in range(0x10000):
        x = model.step(x)
        seen.add(x)
    need(len(seen) == 0x10000, 'the generator does not have the full period of 65536')
    # 0CA0
    mem = {DS * 16 + 0xDE80: bytes([0xAA] * 0x80)}
    out = run(base('24BC:0CA0', mem=mem, near=True, model=model.init), 'init')
    ds = out.get('ds_bytes', bytes(0x10000))
    need(ds[0xDE88:0xDE8A] == bytes(2) and ds[0xDE8A:0xDE8C] == bytes([0xAA, 0xAA]) and ds[0xDEA4:0xDEFA] == bytes(0x56) and ds[0xDEFA] == 0xAA and ds[0xDEA2:0xDEA4] == bytes([0xAA, 0xAA]),
         '0CA0 clears other bytes than DE88, DE8C, DE8E and DEA4..DEF9')
    need(out.get('events') == [('getvec', (0xDEFA, DS, 9)), ('setvec', (0x0AD0, 0x24BC, 9))], '0CA0 does not save vector 9 to DS:DEFA and install 24BC:0AD0')
    # 0C81: count 0x105 gives a length byte of 5 and 0x105 characters copied
    src = bytes(i * 7 & 0xFF for i in range(0x105))
    out = run(base('26C9:0C81', [S1, 0x10, S3, 0x20, 0x105], {S3 * 16 + 0x20: src}, model=lambda st: MODEL.chars_to_string(st, (S1, 0x10), (S3, 0x20), 0x105)), 'string 0x105')
    got = out.get('seg_bytes', [bytes(0x10000)])[0]
    need(got[0x10] == 5 and got[0x11:0x11 + 0x105] == src, '0C81 does not copy the whole count under a length byte of its low byte')
    # 0D94 then 0DAA build a set
    out = run(base('26C9:0D94', [S1, 0x40, 0x8001], {S1 * 16 + 0x40: bytes([0xFF] * 40)}, model=lambda st: MODEL.empty_set(st, (S1, 0x40), 0x8001)), 'set of 0x8001')
    got = out.get('seg_bytes', [bytes(0x10000)])[0]
    need(got[0x40:0x60] == bytes([1, 0x80]) + bytes(30) and got[0x60] == 0xFF, '0D94 does not make a 32-byte set of one word')
    for element, byte, bit in ((0, 0, 1), (7, 0, 0x80), (8, 1, 1), (0x1FF, 31, 0x80)):
        out = run(base('26C9:0DAA', [S1, 0x40, element], {S1 * 16 + 0x40: bytes([0x04] * 32)}, model=lambda st, e=element: MODEL.include(st, (S1, 0x40), e)), f'include {element}')
        got = out.get('seg_bytes', [bytes(0x10000)])[0]
        want = bytearray([0x04] * 32)
        want[byte] |= bit
        need(got[0x40:0x60] == bytes(want), f'0DAA({element}) does not set bit {element % 256} of the set')
    sites, follow = call_sites()
    need(sorted(follow) == ['mov byte ptr [bp - 1], al', 'or al, al'], f'a caller of 0D1C uses more than AL: {follow}')
    return problems


def record_now():
    sites, follow = call_sites()
    return {'schema': 'random-routines/1', 'routines': ROUTINES, 'pins': pins_now(), 'cited': cited_now(), 'call_sites': sites, 'after_0d1c': follow,
            'cases': {'count': COUNT, 'seed': SEED, 'kinds': list(KINDS)}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--write', action='store_true', help='write the record (a new file only)')
    a = ap.parse_args()
    if a.write:
        if RECORD.exists():
            sys.exit(f'{RECORD.name} exists: records are never overwritten')
        RECORD.write_text(json.dumps(record_now(), indent=1) + '\n')
    problems = listing_problems() + claim_problems() + all_problems()
    for p in problems[:40]:
        print(p)
    print(f'T535: {len(problems)} problem(s)')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
