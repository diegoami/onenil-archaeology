#!/usr/bin/env python3
"""T523: the 26C9 runtime routines `0353 0218 021F 0B53 0B6D 0BD2 0C44`: the listing they are run from, the rules the finding states (`model.py`) and their machine code run by Unicorn (`rtlib.py`).
Only the far function `HeapError` (`DS:A508`) and `int 21h` are stubbed."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't523_{name}', HERE / f'{name}.py')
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
COUNT = 250
SEED = 1
ROUTINES = ['0353', '0218', '021F', '0B53', '0B6D', '0BD2', '0C44']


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
    st = model.State(initial(case['mem']), case.get('script'))
    regs = {r: case['regs'].get(r, 0) for r in ('ax', 'bx', 'cx', 'dx')}
    return st, case['model'](st, regs, model)


def stack_after(case):
    """SP after the return: the near routines here pop nothing, the far ones `retf n`"""
    args = case.get('args', [])
    if not case.get('far', True):
        return 0xFFF0
    return 0xFFF0 - 2 * len(args) - 4 + 4 + case['pops']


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
        elif r == 'zero':
            if bool(out['flags'] & 0x40) != v:
                problems.append(f'{label}: the zero flag is {bool(out["flags"] & 0x40)}, the model says {v}')
        elif out[r] != v & 0xFFFF:
            problems.append(f'{label}: {r.upper()} is {out[r]:04X}, the model says {v & 0xFFFF:04X}')
    if out['sp'] != stack_after(case):
        problems.append(f'{label}: SP is {out["sp"]:04X} after the return, not {stack_after(case):04X}')
    got = [('heaperror', {'arg': e[2][2]}) if e[0] == 'heaperror' else (e[0], {k: e[1].get(k) for k in st.events[n][1]}) if n < len(st.events) else e for n, e in enumerate(out['events'])]
    if got != st.events:
        problems.append(f'{label}: events {got[:6]} != model {st.events[:6]}')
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
    case = {'entry': entry, 'regs': {}, 'mem': {}, 'stubs': (), 'script': {}, 'far': True, 'pops': 0}
    case.update(kw)
    return case


def heap(rng, mem, free_blocks=None):
    """a heap in the first test segment: the organiser words, the free list (blocks of 8-byte units in address order, the last linked to the heap top) and random bytes elsewhere"""
    NP = rng.choice([0x40, 0x100, 0x300])
    top_units = NP * 2 + rng.choice([0, 0, 1])
    put(mem, S1, 0, rnd(rng, min(0x10000, NP * 16 + 0x100)))
    blocks, u = [], rng.randrange(0, 6)
    for _ in range(rng.randrange(0, 7) if free_blocks is None else free_blocks):
        length = rng.choice([1, 1, 2, 3, 5, 8, 16, 31])
        if u + length >= top_units - 2:
            break
        blocks.append((u, length))
        u += length + rng.choice([1, 1, 2, 4, 9, 20])
    ptr = lambda unit: (S1 + unit // 2, (unit % 2) * 8)
    top = ptr(top_units)
    if rng.random() < 0.15:                        # the same top under another segment and offset: the walk compares the segment only
        top = (top[0] - 0x10, top[1] + 0x100)
    end = (S1 + NP + rng.choice([0, 1, 5, 0x40, 0x100, 0x800]), rng.choice([0, 3, 8, 0xF]))
    ds = {0xA4F4: 0, 0xA4F6: S1, 0xA4F8: top[1], 0xA4FA: top[0], 0xA4FC: end[1], 0xA4FE: end[0]}
    for k, (u0, length) in enumerate(blocks):
        seg, off = ptr(u0)
        nxt = ptr(blocks[k + 1][0]) if k + 1 < len(blocks) else top
        put(mem, seg, off, w16(nxt[1]) + w16(nxt[0]) + w16((length % 2) * 8) + w16(length // 2))
    head = ptr(blocks[0][0]) if blocks else top
    ds.update({0xA500: head[1], 0xA502: head[0], 0xA504: 0, 0xA506: 0, 0xA508: 0x20, 0xA50A: LIB.HANDLER_SEG, 0xFB72: rng.randrange(0x10000)})
    for a, v in ds.items():
        put(mem, DSB, a, w16(v))
    return blocks, top, end, NP


def alloc_case(rng):
    mem = {}
    blocks, top, end, NP = heap(rng, mem)
    lengths = [length for u, length in blocks]
    size = rng.choice([0] * 1 + [8, 1, 7, 16, 100] + [8 * length for length in lengths] * 3 + [8 * length - 3 for length in lengths] + [8 * (length + 1) for length in lengths]
                      + [NP * 16, 0x1000, 0x8000, 0xFFF8, 0xFFF9, 0xFFFF, rng.randrange(1, 0x10000)])
    effects = []
    for _ in range(rng.choice([1, 2, 3])):
        effects.append({'regs': {'ax': rng.choice([0, 1, 1, 0x0102, 0x0200])}, 'mem': {}})
    if rng.random() < 0.35:                        # the handler frees space: the heap end moves up, and it answers "retry"
        effects = [{'regs': {'ax': 2}, 'mem': {DSB * 16 + 0xA4FC: w16(0) + w16(S1 + NP + 0x1400)}}]
    effects += [{'regs': {'ax': 0}}] * 6

    def model(st, regs, M):
        dx, ax, carry = M.alloc(st, regs)
        return {'carry': True} if carry else {'dx': dx, 'ax': ax, 'carry': False}           # with the carry set AX is what HeapError left
    return base_case(0x353, mem=mem, regs={'ax': size}, far=False, script={'heaperror': effects}, model=model)


def hex_case(rng, entry, fn):
    ax = rng.choice([rng.randrange(0x10000), rng.randrange(0x100), 0x0A0B, 0xF09F, 0x1234])
    regs = {'ax': ax, 'cx': rng.randrange(0x10000), 'dx': rng.randrange(0x10000)}

    def model(st, r, M):
        getattr(M, fn)(st, r)
        return {'ax': r['ax'], 'cx': r['cx'], 'dx': r['dx']}
    return base_case(entry, regs=regs, far=False, model=model)


def pstring(rng, n=None):
    n = rng.choice([0, 1, 5, 40, 127, 200, 254, 255]) if n is None else n
    return bytes([n]) + rnd(rng, n)


def two_strings(rng, mem, overlap=True):
    """a source and a destination: far apart, or overlapping in the same segment"""
    put(mem, S2, 0, rnd(rng, 0x400))
    put(mem, S3, 0, rnd(rng, 0x400))
    src = (S2, rng.choice([0, 0x80]))
    if overlap and rng.random() < 0.2:
        dst = (S2, src[1] + rng.choice([0, 1, 2, 5, 0x10]))
    else:
        dst = (S3, rng.choice([0, 0x10, 0x100]))
    put(mem, src[0], src[1], pstring(rng))
    if dst[0] == S3:
        put(mem, dst[0], dst[1], pstring(rng))
    return src, dst


def copy_case(rng):
    mem = {}
    src, dst = two_strings(rng, mem)
    args = [dst[0], dst[1], src[0], src[1]]
    return base_case(0xB53, mem=mem, args=args, pops=4, model=lambda st, r, M: (M.str_copy(st, dst, src), {})[1])


def assign_case(rng):
    mem = {}
    src, dst = two_strings(rng, mem)
    limit = rng.choice([0, 1, 5, 40, 127, 200, 254, 255])
    args = [src[0], src[1], dst[0], dst[1], limit]
    return base_case(0xB6D, mem=mem, args=args, pops=10, model=lambda st, r, M: (M.str_assign(st, src, dst, limit), {})[1])


def append_case(rng):
    mem = {}
    src, dst = two_strings(rng, mem, overlap=rng.random() < 0.3)
    args = [dst[0], dst[1], src[0], src[1]]
    return base_case(0xBD2, mem=mem, args=args, pops=4, model=lambda st, r, M: (M.str_append(st, dst, src), {})[1])


def compare_case(rng):
    mem = {}
    put(mem, S2, 0, rnd(rng, 0x400))
    put(mem, S3, 0, rnd(rng, 0x400))
    n = rng.choice([0, 1, 3, 10, 40, 255])
    base = bytes(rng.choice(b'AB ab\x00\xff') for _ in range(n))
    other = bytearray(base)
    r = rng.random()
    if r < 0.3 and other:
        k = rng.randrange(len(other))
        other[k] = rng.choice([other[k] - 1 & 0xFF, other[k] + 1 & 0xFF, 0, 0xFF, 0x80])
    elif r < 0.6:
        other = other[:rng.randrange(len(other) + 1)] if rng.random() < 0.5 else other + rnd(rng, rng.choice([1, 2]))
        other = other[:255]
    one, two = (S2, 0), (S3, rng.choice([0, 0x10]))
    put(mem, one[0], one[1], bytes([len(base)]) + base)
    put(mem, two[0], two[1], bytes([len(other)]) + bytes(other))
    args = [one[0], one[1], two[0], two[1]]

    def model(st, r, M):
        equal, less = M.str_compare(st, one, two)
        return {'zero': equal, 'carry': less}
    return base_case(0xC44, mem=mem, args=args, pops=8, model=model)


KINDS = {'alloc': alloc_case, 'hex_word': lambda rng: hex_case(rng, 0x218, 'put_hex_word'), 'hex_byte': lambda rng: hex_case(rng, 0x21F, 'put_hex_byte'),
         'copy': copy_case, 'assign': assign_case, 'append': append_case, 'compare': compare_case}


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

    def word(out, off):
        return int.from_bytes(out['ds_bytes'][off:off + 2], 'little')

    def alloc_of(mem, size, answers):
        def model_(st, regs, M):
            dx, ax, carry = M.alloc(st, regs)
            return {'carry': True} if carry else {'dx': dx, 'ax': ax, 'carry': False}
        return base_case(0x353, mem=mem, regs={'ax': size}, far=False, script={'heaperror': [{'regs': {'ax': a}} for a in answers] + [{'regs': {'ax': 0}}] * 3}, model=model_)

    def one_block(length):
        """a heap whose free list holds one block of `length` 8-byte units at S1:0 and whose top is 0x400 units higher"""
        mem = {}
        rng = random.Random(9)
        heap(rng, mem, free_blocks=0)
        top, end = (S1 + 0x200, 0), (S1 + 0x400, 0)
        for a, v in ((0xA4F4, 0), (0xA4F6, S1), (0xA4F8, top[1]), (0xA4FA, top[0]), (0xA4FC, end[1]), (0xA4FE, end[0]), (0xA500, 0), (0xA502, S1)):
            put(mem, DSB, a, w16(v))
        put(mem, S1, 0, w16(top[1]) + w16(top[0]) + w16((length % 2) * 8) + w16(length // 2))
        return mem
    out = run(alloc_of(one_block(4), 0, []), 'size 0')
    need((out['ax'], out['dx'], out['flags'] & 1) == (0, 0, 0) and not out['events'], 'GetMem(0) is not nil without a carry')
    out = run(alloc_of(one_block(4), 32, []), 'exact')
    need((out['dx'], out['ax']) == (S1, 0) and (word(out, 0xA500), word(out, 0xA502)) == (0, S1 + 0x200), 'an exact fit is not taken off the list')
    out = run(alloc_of(one_block(8), 16, []), 'split')
    need((out['dx'], out['ax']) == (S1, 0) and (word(out, 0xA500), word(out, 0xA502)) == (0, S1 + 1), 'a split does not leave the rest on the list')
    out = run(alloc_of(one_block(1), 64, []), 'top')
    need((out['dx'], out['ax']) == (S1 + 0x200, 0) and word(out, 0xA4FA) == S1 + 0x204 and [e[2][2] for e in out['events']] == [0], 'an allocation at the top does not move it and call HeapError(0)')
    out = run(alloc_of(one_block(1), 0x4000, [0]), 'overflow')
    need(out['flags'] & 1 and [e[2][2] for e in out['events']] == [0x4000], 'a request past the heap end with the answer 0 does not set the carry')
    out = run(alloc_of(one_block(1), 0x4000, [1]), 'nil')
    need((out['ax'], out['dx'], out['flags'] & 1) == (0, 0, 0), 'HeapError answering 1 does not give nil without a carry')
    for value, fn, entry, text in ((0x12AF, 'put_hex_word', 0x218, '12AF'), (0x000F, 'put_hex_word', 0x218, '000F'), (0x12AF, 'put_hex_byte', 0x21F, 'AF'), (0x00FE, 'put_hex_byte', 0x21F, 'FE')):
        def model_(st, r, M, fn=fn):
            getattr(M, fn)(st, r)
            return {'ax': r['ax'], 'cx': r['cx'], 'dx': r['dx']}
        out = run(base_case(entry, regs={'ax': value, 'cx': 0, 'dx': 0}, far=False, model=model_), f'hex {value:04X}')
        need(bytes(e[1]['dl'] for e in out['events']).decode() == text, f'{entry:04X} of {value:04X} does not print {text}')

    def strings(a, b):
        mem = {}
        put(mem, S2, 0, bytes([len(a)]) + a)
        put(mem, S3, 0, bytes([len(b)]) + b)
        return mem
    mem = strings(b'hello', b'')
    out = run(base_case(0xB6D, mem=mem, args=[S2, 0, S3, 0, 3], pops=10, model=lambda st, r, M: (M.str_assign(st, (S2, 0), (S3, 0), 3), {})[1]), 'assign cut')
    need(out['seg_bytes'][2][:4] == b'\x03hel', '0B6D does not cut to the capacity')
    mem = strings(b'x' * 200, b'y' * 100)
    out = run(base_case(0xBD2, mem=mem, args=[S3, 0, S2, 0], pops=4, model=lambda st, r, M: (M.str_append(st, (S3, 0), (S2, 0)), {})[1]), 'append cut')
    need(out['seg_bytes'][2][:256] == b'\xff' + b'y' * 100 + b'x' * 155, '0BD2 does not cut the sum at 255')
    out = run(base_case(0xB53, mem=strings(b'ABC', b''), args=[S3, 0, S2, 0], pops=4, model=lambda st, r, M: (M.str_copy(st, (S3, 0), (S2, 0)), {})[1]), 'copy')
    need(out['seg_bytes'][2][:4] == b'\x03ABC', '0B53 does not copy the string')
    for a, b, less, equal in ((b'abc', b'abd', True, False), (b'abd', b'abc', False, False), (b'ab', b'abc', True, False), (b'abc', b'ab', False, False), (b'ab', b'ab', False, True), (b'', b'', False, True),
                              (b'\x80', b'A', False, False), (b'A', b'\x80', True, False), (b'', b'a', True, False)):
        def model_(st, r, M, a=a, b=b):
            eq, lt = M.str_compare(st, (S2, 0), (S3, 0))
            return {'zero': eq, 'carry': lt}
        out = run(base_case(0xC44, mem=strings(a, b), args=[S2, 0, S3, 0], pops=8, model=model_), f'compare {a!r} {b!r}')
        need((bool(out['flags'] & 1), bool(out['flags'] & 0x40)) == (less, equal), f'0C44 of {a!r} and {b!r} is not less={less}, equal={equal}')
    return problems


# ---- the record ------------------------------------------------------------------------------------------------------------------------------------------------------


def build_record():
    MODEL.HIT.clear()
    for kind in KINDS:
        for case in cases_of(kind, COUNT, SEED):
            run_model(case)
    return {'schema': 'runtime-26c9/4', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'26C9:{a}' for a in ROUTINES],
            'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(), 'cases': {'per kind': COUNT, 'kinds': list(KINDS), 'seed': SEED}, 'reached': dict(sorted(MODEL.HIT.items()))}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + all_problems(count=COUNT, seed=SEED) + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T523 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T523 ok: {len(ROUTINES)} routines pinned, {len(rec["cited"])} instructions cited, the call sites as recorded, {len(KINDS)} kinds of {COUNT} random cases against the machine code, the named claims, branches reached {len(rec["reached"])}')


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
