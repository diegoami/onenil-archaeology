#!/usr/bin/env python3
"""T511: the 26C9 runtime routines `139F 149C 1545 15E8 1717 171D 1736 181A 1863 1955`: the listing they are run from, the rules the finding states (`model.py`) and their machine code run by Unicorn (`rtlib.py`).
The real-number primitives (`0FB1 0FB5 1078 117B 11F2 121C 1258`) run unchanged, in the routines and in the model (which calls them through `Ops`); only `int 21h` is stubbed."""
import argparse
import hashlib
import importlib.util
import json
import math
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't511_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


LIB = _load('rtlib')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'runtime-r0001.json'
DSB, S1, S2, S3 = LIB.DS, *LIB.SEGS
SSB, CS = LIB.SS, LIB.CS
ORACLE = LIB
COUNT = 200
SEED = 1
ROUTINES = ['139F', '149C', '1545', '15E8', '1717', '171D', '1736', '181A', '1863', '1955']


# ---- the listing -----------------------------------------------------------------------------------------------------------------------------------------------------

def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_text():
    return ''.join((CODE / f'seg_26C9_{i:02d}.asm').read_text() for i in (1, 2, 3))


def pins_now():
    text = listing_text()
    out = {}
    for a in ROUTINES:
        body = routine_lines(text, a)
        out[a] = [len(body), hashlib.sha256('\n'.join(body).encode()).hexdigest()]
    return out


# ---- the primitives, shared by the model --------------------------------------------------------------------------------------------------------------------------

PRIM = {'add': 0x0FB5, 'sub': 0x0FB1, 'mul': 0x1078, 'div': 0x117B, 'cmp': 0x11F2, 'l2r': 0x121C, 'r2l': 0x1258}


class Ops:
    """the original's real-number primitives run on their own machine; results are cached by their registers"""

    def __init__(self):
        self.machine = LIB.Machine({})
        self.cache = {}
        self.image = LIB.image()

    def call(self, entry, regs):
        key = (entry, tuple(sorted(regs.items())))
        if key not in self.cache:
            out = self.machine.run(entry, regs, {}, [], False)
            assert 'error' not in out, out
            self.cache[key] = {r: out[r] for r in ('ax', 'bx', 'dx', 'flags')}
        return self.cache[key]

    def binary(self, name, a, b):
        return self.call(PRIM[name], {'ax': a[0], 'bx': a[1], 'dx': a[2], 'cx': b[0], 'si': b[1], 'di': b[2]})

    def real(self, r):
        return r['ax'], r['bx'], r['dx']

    def add(self, a, b):
        return self.real(self.binary('add', a, b))

    def sub(self, a, b):
        return self.real(self.binary('sub', a, b))

    def mul(self, a, b):
        return self.real(self.binary('mul', a, b))

    def div(self, a, b):
        return self.real(self.binary('div', a, b))

    def less(self, a, b):
        return bool(self.binary('cmp', a, b)['flags'] & 1)

    def long_to_real(self, n):
        return self.real(self.call(PRIM['l2r'], {'ax': n & 0xFFFF, 'dx': n >> 16 & 0xFFFF}))

    def real_to_long(self, a, mode):
        r = self.call(PRIM['r2l'], {'ax': a[0], 'bx': a[1], 'dx': a[2], 'cx': mode << 8})
        v = r['dx'] << 16 | r['ax']
        return v - (1 << 32) if v >> 31 else v

    def const(self, off):
        raw = bytes(self.image[CS * 16 + off + i] for i in range(6))
        return tuple(int.from_bytes(raw[i:i + 2], 'little') for i in (0, 2, 4))


_OPS = []


def ops():
    if not _OPS:
        _OPS.append(Ops())
    return _OPS[0]


def decode(v):
    """a Real48 (AX, BX, DX) as a float"""
    e = v[0] & 0xFF
    if e == 0:
        return 0.0
    m = v[0] >> 8 | v[1] << 8 | (v[2] & 0x7FFF) << 24
    x = (1 + m / 2 ** 39) * 2.0 ** (e - 129)
    return -x if v[2] & 0x8000 else x


def encode(x):
    if x == 0:
        return (0, 0, 0)
    f, k = math.frexp(abs(x))
    m = round((2 * f - 1) * 2 ** 39)
    e = k + 128
    if m >> 39:
        m, e = 0, e + 1
    return (e | (m & 0xFF) << 8, m >> 8 & 0xFFFF, (m >> 24) | (0x8000 if x < 0 else 0))


# ---- the machine and the model run on the same memory ----------------------------------------------------------------------------------------------------------------

def rnd(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def initial(mem):
    ds = bytearray(LIB.data())
    segs = [bytearray(0x10000) for _ in range(3)]
    for a, raw in mem.items():
        for base, buf in [(DSB, ds)] + list(zip(LIB.SEGS, segs)):
            if base * 16 <= a < base * 16 + 0x10000:
                buf[a - base * 16:a - base * 16 + len(raw)] = raw
    return {DSB: ds, S1: segs[0], S2: segs[1], S3: segs[2]}


def put(mem, seg, off, raw):
    mem[seg * 16 + off] = bytes(raw)


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def run_machine(case):
    m = LIB.machine(case['stubs'])
    return m.run(case['entry'], case['regs'], dict(case['mem']), case.get('args', []), case.get('far', True), case.get('script'))


def run_model(case, model=MODEL):
    st = model.State(initial(case['mem']), ops(), case.get('script'))
    regs = {r: case['regs'].get(r, 0) for r in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'es')}
    result = case['model'](st, regs, model)
    return st, result


def compare(label, out, case, model=MODEL):
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        st, result = run_model(case, model)
    except model.Fail as e:
        return [f'{label}: the model could not run: {e}']
    except Exception as e:
        return [f'{label}: the model failed: {e!r}']
    problems = []
    for r, v in result.items():
        if r == 'carry':
            if bool(out['flags'] & 1) != v:
                problems.append(f'{label}: carry is {bool(out["flags"] & 1)}, the model says {v}')
        elif out[r] != v & 0xFFFF:
            problems.append(f'{label}: {r.upper()} is {out[r]:04X}, the model says {v & 0xFFFF:04X}')
    got = [e if e[0] == 'runerror' else (e[0], {k: e[1].get(k) for k in st.events[n][1]}) if n < len(st.events) else e for n, e in enumerate(out['events'])]
    if got != st.events:
        problems.append(f'{label}: events {got} != model {st.events}')
    if out['ds_bytes'] != bytes(st.mem[DSB]):
        a = next(i for i in range(0x10000) if out['ds_bytes'][i] != st.mem[DSB][i])
        problems.append(f'{label}: DS:{a:04X} is {out["ds_bytes"][a]:02x}, the model says {st.mem[DSB][a]:02x}')
    for n, seg in enumerate(LIB.SEGS):
        if out['seg_bytes'][n] != bytes(st.mem[seg]):
            a = next(i for i in range(0x10000) if out['seg_bytes'][n][i] != st.mem[seg][i])
            problems.append(f'{label}: {seg:04X}:{a:04X} is {out["seg_bytes"][n][a]:02x}, the model says {st.mem[seg][a]:02x}')
    return problems


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

def base_case(entry, **kw):
    case = {'entry': entry, 'regs': {}, 'mem': {}, 'stubs': (), 'script': {}, 'far': True}
    case.update(kw)
    return case


def random_real(rng, lo=0x60, hi=0x9F, positive=False):
    e = rng.choice([0, rng.randrange(lo, hi), rng.randrange(1, 256), 0x81, 0x80, 0x82])
    return (e | rng.randrange(256) << 8, rng.randrange(0x10000), rng.randrange(0x8000) | (0 if positive or rng.random() < 0.7 else 0x8000))


def real_regs(v):
    return {'ax': v[0], 'bx': v[1], 'dx': v[2]}


def real_case(entry, v, fn):
    return base_case(entry, regs=real_regs(v), model=lambda st, regs, M: getattr(M, fn)(st, regs))


def sqrt_case(rng):
    return real_case(0x139F, random_real(rng, positive=rng.random() < 0.8), 'sqrt')


def ln_case(rng):
    v = random_real(rng, positive=rng.random() < 0.8)
    if rng.random() < 0.15:
        v = encode(1.0 + rng.choice([-1, 1]) * 2.0 ** -rng.randrange(20, 39))
    return real_case(0x149C, v, 'ln')


def exp_case(rng):
    v = random_real(rng, lo=0x70, hi=0x8A)
    if rng.random() < 0.3:
        v = encode(rng.choice([-1, 1]) * rng.uniform(0, 95))
    return real_case(0x1545, v, 'exp')


def atan_case(rng):
    v = random_real(rng, lo=0x70, hi=0x90)
    if rng.random() < 0.4:
        v = encode(rng.choice([-1, 1]) * rng.choice([rng.uniform(0, 2), rng.uniform(0.05, 0.5), 1.0, 0.1988, 0.199, 0.667, 0.668, 1.497, 5.0, 100.0]))
    return real_case(0x15E8, v, 'arctan')


def poly_case(rng, entry, fn):
    table, n_max = rng.choice([(0x16F9, 5), (0x1521, 6), (0x15B8, 8)])
    n = rng.randrange(1, n_max + 1)
    v = encode(rng.uniform(-0.5, 0.5)) if rng.random() < 0.7 else random_real(rng, lo=0x70, hi=0x84)
    case = real_case(entry, v, fn)
    case['regs'].update(di=table, cx=n)
    case['far'] = False
    return case


def series_case(rng):
    v = encode(rng.uniform(-0.3, 0.3)) if rng.random() < 0.8 else random_real(rng, lo=0x70, hi=0x82)
    case = real_case(0x1717, v, 'arctan_series_call')
    case['far'] = False
    return case


def randomize_case(rng):
    mem = {}
    put(mem, DSB, 0xA51C, rnd(rng, 4))
    cx, dx = rng.randrange(0x10000), rng.randrange(0x10000)
    return base_case(0x181A, mem=mem, script={'int21': [{'regs': {'cx': cx, 'dx': dx}}]}, model=lambda st, regs, M: M.randomize(st, regs))


def number_string(rng):
    head = rng.choice(['', '', '', '+', '-', '-'])
    if rng.random() < 0.3:
        body = '$' + ''.join(rng.choice('0123456789ABCDEFabcdef') for _ in range(rng.choice([0, 1, 4, 8, 9])))
    else:
        body = rng.choice([str(rng.randrange(0, 2 ** 33)), str(rng.randrange(1000)), '2147483647', '2147483648', '4294967296', '0', '', '268435456', '99999999999'])
    tail = rng.choice(['', '', '', 'x', ' ', 'g', '.5', ':'])
    return (head + body + tail)[:40]


def val_near_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x100))
    s = number_string(rng).encode()
    di = rng.choice([0, 0x20])
    put(mem, S1, di, s + b'\xff')
    return base_case(0x1863, mem=mem, regs={'es': S1, 'di': di, 'cx': len(s)}, far=False, model=lambda st, regs, M: M.val_near(st, regs))


def val_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x100))
    put(mem, S2, 0, rnd(rng, 0x40))
    s = (' ' * rng.choice([0, 0, 1, 3]) + number_string(rng)).encode()
    soff = rng.choice([0, 0x20])
    put(mem, S1, soff, bytes([len(s)]) + s)
    coff = rng.choice([0, 6])
    args = [S1, soff, S2, coff]
    return base_case(0x1955, mem=mem, args=args, model=lambda st, regs, M: M.val(st, regs, args))


KINDS = {'sqrt': sqrt_case, 'ln': ln_case, 'exp': exp_case, 'arctan': atan_case, 'poly': lambda rng: poly_case(rng, 0x1736, 'poly_call'),
         'odd_poly': lambda rng: poly_case(rng, 0x171D, 'odd_poly_call'), 'series': series_case, 'randomize': randomize_case, 'val_near': val_near_case, 'val': val_case}


def cases_of(kind, count, seed=0):
    return [KINDS[kind](random.Random(seed * 100003 + n)) for n in range(count)]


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


# ---- the instructions the findings cite, the call sites ---------------------------------------------------------------------------------------------------------------

OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')
HEAD = re.compile(r'^; ---- routine (\w+:\w+)\b')


def cited_now():
    out = []
    text = listing_text()
    for a in ROUTINES:
        for line in routine_lines(text, a):
            m = OPERAND.match(line)
            if m:
                out.append([f'{a}:{m.group(1)}', m.group(2).strip()])
    return out


def call_sites():
    """{routine: ['file ADDR in seg:routine', ...]}: the direct calls and jumps to each routine, in the whole listing (far calls by `call far 26C9:ADDR`, near ones in the 26C9 files by `call|jmp|jcc 0xADDR`)"""
    sites = {a: [] for a in ROUTINES}
    for path in sorted(CODE.glob('seg_*.asm')):
        here = None
        for line in path.read_text().splitlines():
            h = HEAD.match(line)
            if h:
                here = h.group(1)
                continue
            m = OPERAND.match(line)
            if not m:
                continue
            for a in ROUTINES:
                if re.search(rf'\bcall far 26C9:{a}\b', m.group(2)) or (path.name.startswith('seg_26C9') and re.fullmatch(rf'(?:call|jmp|j[a-z]+) 0x0*{a.lstrip("0").lower() or "0"}', m.group(2).strip())):
                    sites[a].append(f'{path.name} {m.group(1)} in {here}')
    return sites


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    problems = []
    now = pins_now()
    for a, v in record['pins'].items():
        if now.get(a) != v:
            problems.append(f'26C9:{a} changed in the listing')
    if cited_now() != record['cited']:
        problems.append('a cited instruction changed')
    sites = call_sites()
    if sites != record['call_sites']:
        problems.append('the call sites changed: ' + ', '.join(a for a in ROUTINES if sites[a] != record['call_sites'].get(a)))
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

    def value(out):
        return decode((out['ax'], out['bx'], out['dx']))

    def near(got, want):
        return abs(got - want) <= 1e-9 * max(1.0, abs(want))
    for x, want in ((4.0, 2.0), (2.0, math.sqrt(2)), (1e10, 1e5), (0.25, 0.5), (0.0, 0.0)):
        out = run(real_case(0x139F, encode(x), 'sqrt'), f'sqrt {x}')
        need(near(value(out), want), f'139F of {x} is {value(out)}, not {want}')
    for x, want in ((1.0, 0.0), (2.0, math.log(2)), (math.e, 1.0), (1000.0, math.log(1000)), (0.01, math.log(0.01))):
        out = run(real_case(0x149C, encode(x), 'ln'), f'ln {x}')
        need(near(value(out), want), f'149C of {x} is {value(out)}, not {want}')
    for x, want in ((0.0, 1.0), (1.0, math.e), (-1.0, 1 / math.e), (10.0, math.exp(10)), (-20.0, math.exp(-20))):
        out = run(real_case(0x1545, encode(x), 'exp'), f'exp {x}')
        need(abs(value(out) / want - 1) <= 1e-9, f'1545 of {x} is {value(out)}, not {want}')
    for x in (0.0, 0.1, 0.5, 1.0, -1.0, 3.0, 1000.0, -0.7):
        out = run(real_case(0x15E8, encode(x), 'arctan'), f'atan {x}')
        need(near(value(out), math.atan(x)), f'15E8 of {x} is {value(out)}, not {math.atan(x)}')
    # ArcTan at its thresholds exactly (the constant of TAN pi/32 and of the table) takes the higher side
    for v in (ops().const(0x16C9), ops().const(0x16DB), MODEL.SMALL_BOUND):
        out = run(real_case(0x15E8, v, 'arctan'), f'atan threshold {v}')
        need(near(value(out), math.atan(decode(v))), f'15E8 of {decode(v)} is {value(out)}')
    out = run(real_case(0x1545, encode(88.5), 'exp'), 'exp 88.5')
    need(out['events'] == [('runerror', 0xCD, 0, 0xF000)], '1545 of 88.5 is not run-time error 205')
    for entry, fn, x, code in ((0x139F, 'sqrt', -1.0, 0xCF), (0x149C, 'ln', 0.0, 0xCF), (0x149C, 'ln', -2.0, 0xCF), (0x1545, 'exp', 200.0, 0xCD), (0x1545, 'exp', -200.0, 0xCD)):
        out = run(real_case(entry, encode(x), fn), f'error {x}')
        need(out['events'] == [('runerror', code, 0, 0xF000)], f'{entry:04X} of {x} is not run-time error {code}')
    for s, want, code in ((b'  123', 123, 0), (b'-45', -45, 0), (b'$FF', 255, 0), (b'$ffffffff', -1, 0), (b'-2147483648', -2 ** 31, 0), (b'12a', 0, 3), (b'2147483648', 0, 11), (b'', 0, 1), (b'+', 0, 2)):
        mem = {}
        put(mem, S1, 0, bytes([len(s)]) + s)
        args = [S1, 0, S2, 0]
        out = run(base_case(0x1955, mem=mem, args=args, model=lambda st, regs, M: M.val(st, regs, args)), f'val {s!r}')
        got = out['dx'] << 16 | out['ax']
        got = got - (1 << 32) if got >> 31 else got
        read = int.from_bytes(out['seg_bytes'][1][0:2], 'little')
        need((got, read) == (want, code), f'Val of {s!r} is {got} with code {read}, not {want} and {code}')
    mem = {}
    put(mem, DSB, 0xA51C, bytes(4))
    out = run(base_case(0x181A, mem=mem, script={'int21': [{'regs': {'cx': 0x0C1E, 'dx': 0x2A07}}]}, model=lambda st, regs, M: M.randomize(st, regs)), 'randomize')
    need(out['ds_bytes'][0xA51C:0xA520] == bytes([0x1E, 0x0C, 0x07, 0x2A]), '181A does not store CX and DX at DS:A51C')
    return problems


# ---- the record ------------------------------------------------------------------------------------------------------------------------------------------------------


def build_record():
    MODEL.HIT.clear()
    for kind in KINDS:
        for case in cases_of(kind, COUNT, SEED):
            run_model(case)
    return {'schema': 'runtime-26c9/3', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'26C9:{a}' for a in ROUTINES],
            'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(), 'cases': {'per kind': COUNT, 'kinds': list(KINDS), 'seed': SEED}, 'reached': dict(sorted(MODEL.HIT.items()))}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + all_problems(count=COUNT, seed=SEED) + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T511 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T511 ok: {len(ROUTINES)} routines pinned, {len(rec["cited"])} instructions cited, the call sites as recorded, {len(KINDS)} kinds of {COUNT} random cases against the machine code, the named claims, branches reached {len(rec["reached"])}')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    p.add_argument('--try', nargs='*')
    a = p.parse_args()
    if a.__dict__['try'] is not None:
        ps = all_problems(kinds=a.__dict__['try'] or None, count=40)
        print(len(ps), 'problems')
        print('\n'.join(ps[:12]))
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
