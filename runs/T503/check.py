#!/usr/bin/env python3
"""T503: the 26C9 runtime routines `00B1 01F0 01FE 020A 022A 028A 029F 0303 041E 047D 04EE 056C 0571 06A1 06FF 074E`: the listing they are run from, the rules the finding states (`model.py`) and their machine code run by Unicorn (`rtlib.py`)."""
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
    spec = importlib.util.spec_from_file_location(f't503_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


LIB = _load('rtlib')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'runtime-r0001.json'
DSB, S1, S2, S3 = LIB.DS, *LIB.SEGS
CS = LIB.CS
ORACLE = LIB                       # the machine-code side (tools/model_probe.py caches its calls)
COUNT = 200
SEED = 1
STR_AT = 0xE200                    # scratch string area in the code segment
FLAGS_HI = 0xF000

ROUTINES = ['00B1', '01F0', '01FE', '020A', '022A', '028A', '029F', '0303', '041E', '047D', '04EE', '056C', '0571', '06A1', '06FF', '074E']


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


def initial(mem, cs_bytes):
    """(the data segment, the three test segments) as the machine starts: the data image, zero segments, then the overlay."""
    ds = bytearray(LIB.data())
    segs = [bytearray(0x10000) for _ in LIB.SEGS]
    for a, raw in mem.items():
        for base, buf in [(DSB, ds)] + list(zip(LIB.SEGS, segs)):
            if base * 16 <= a < base * 16 + 0x10000:
                buf[a - base * 16:a - base * 16 + len(raw)] = raw
    return ds, segs


def put(mem, seg, off, raw):
    mem[seg * 16 + off] = bytes(raw)


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def run_machine(case):
    m = LIB.machine(case['stubs'])
    mem = dict(case['mem'])
    for off, raw in case.get('cs_mem', {}).items():
        mem[CS * 16 + off] = raw
    return m.run(case['entry'], case['regs'], mem, case.get('args', []), case.get('far', True), case.get('script'), case.get('hooks'))


def run_model(case, model=MODEL):
    mem = dict(case['mem'])
    ds, segs = initial(mem, case.get('cs_mem'))
    cs = {a - CS * 16: b for a, b in LIB.image().items()} if case.get('cs_image') else {}
    st = model.State(ds, segs, cs, case.get('script'))
    regs = {r: case['regs'].get(r, 0) for r in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'es', 'ds')}
    regs.setdefault('es', DSB)
    if 'es' not in case['regs']:
        regs['es'] = DSB
    if 'ds' not in case['regs']:
        regs['ds'] = DSB
    res = case['model'](st, regs, model)
    return st, regs, res


def compare(label, out, case, model=MODEL):
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        st, regs, res = run_model(case, model)
    except model.Fail as e:
        return [f'{label}: the model could not run: {e}']
    except Exception as e:
        return [f'{label}: the model failed: {e!r}']
    problems = []
    names = case['out_regs']
    for r in names:
        if out[r] != regs[r] & 0xFFFF:
            problems.append(f'{label}: {r.upper()} is {out[r]:04X}, the model says {regs[r] & 0xFFFF:04X}')
    for k, expect in case.get('flags', {}).items():
        pass
    got = []
    for e in out['events']:
        if e[0] in ('int21', 'runerror'):
            got.append(e)
        else:
            got.append((e[0], e[1]))
    mine = []
    for e in st.events:
        mine.append(e if e[0] in ('int21', 'runerror') else (e[0], e[1]))

    def norm(ev, keys):
        return ev if ev[0] in ('int21', 'runerror') else (ev[0], {k: ev[1].get(k) for k in keys.get(ev[0], ev[1].keys())})
    keys = {n: [k for k in e[1]] for n, e in ((e[0], e) for e in st.events if e[0] not in ('int21', 'runerror'))}
    got = [norm(e, keys) for e in got]
    mine = [norm(e, keys) for e in mine]
    if got != mine:
        k = next((i for i, (a, b) in enumerate(zip(got, mine)) if a != b), min(len(got), len(mine)))
        problems.append(f'{label}: events differ at {k}: {got[k:k + 2]} != model {mine[k:k + 2]} ({len(got)} against {len(mine)})')
    if case.get('carry') is not None or case.get('check_carry'):
        c = bool(out['flags'] & 1)
        if c != bool(res):
            problems.append(f'{label}: carry is {c}, the model says {bool(res)}')
    if out['ds_bytes'] != bytes(st.mem[DSB]):
        a = next(i for i in range(0x10000) if out['ds_bytes'][i] != st.mem[DSB][i])
        problems.append(f'{label}: DS:{a:04X} is {out["ds_bytes"][a]:02x}, the model says {st.mem[DSB][a]:02x}')
    for n, seg in enumerate(LIB.SEGS):
        if out['seg_bytes'][n] != bytes(st.mem[seg]):
            a = next(i for i in range(0x10000) if out['seg_bytes'][n][i] != st.mem[seg][i])
            problems.append(f'{label}: {seg:04X}:{a:04X} is {out["seg_bytes"][n][a]:02x}, the model says {st.mem[seg][a]:02x}')
    return problems


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

def base_case(entry, rng, **kw):
    case = {'entry': entry, 'regs': {}, 'mem': {}, 'stubs': (), 'script': {}, 'out_regs': [], 'far': True}
    case.update(kw)
    return case


def heap(rng, mem, free_blocks=None):
    """a heap in the first test segment: the organiser words, the free list (blocks of 8-byte units, linked in address order, the last pointing at the heap top) and random bytes elsewhere; returns the unit list"""
    NP = rng.choice([0x40, 0x100, 0x300])
    top_units = NP * 2 + rng.choice([0, 0, 1])           # the heap top is at a paragraph boundary or 8 bytes above
    put(mem, S1, 0, rnd(rng, min(0x10000, NP * 16 + 0x100)))
    blocks, u = [], rng.randrange(0, 6)
    for _ in range(rng.randrange(0, 7) if free_blocks is None else free_blocks):
        length = rng.choice([1, 1, 2, 3, 5, 8, 16, 31])
        if u + length >= top_units - 2:
            break
        blocks.append((u, length))
        u += length + rng.choice([0, 0, 1, 2, 4, 9, 20])
    ptr = lambda unit: (S1 + unit // 2, (unit % 2) * 8)
    top = ptr(top_units)
    org = (S1 + rng.choice([0, 0, 0, 2]), 0)
    ds = {0xA4F4: org[1], 0xA4F6: org[0], 0xA4F8: top[1], 0xA4FA: top[0], 0xA4FC: rng.choice([0, 3, 0xF, 0x7FF0]), 0xA4FE: S1 + NP + rng.choice([0, 1, 5, 0x100, 0x1100, 0x2000])}
    for k, (u0, length) in enumerate(blocks):
        seg, off = ptr(u0)
        nxt = ptr(blocks[k + 1][0]) if k + 1 < len(blocks) else top
        put(mem, seg, off, w16(nxt[1]) + w16(nxt[0]) + w16((length % 2) * 8) + w16(length // 2))
    head = ptr(blocks[0][0]) if blocks else top
    ds.update({0xA500: head[1], 0xA502: head[0], 0xA504: 0, 0xA506: 0, 0xA508: 0, 0xA50A: 0, 0xA51A: 0})
    for a, v in ds.items():
        put(mem, DSB, a, w16(v))
    return NP, top_units, blocks, ptr


def gen_free(rng, kind):
    mem = {}
    NP, top_units, blocks, ptr = heap(rng, mem)
    taken = set()
    for u, length in blocks:
        taken.update(range(u, u + length))
    pick = rng.random()
    if blocks and pick < 0.2:
        u = rng.choice(blocks)[0]
        size = rng.choice([8, 16, 40])
    elif pick < 0.7:
        # a position after a free block or before the next one: adjacency
        cand = [x for x in range(0, top_units - 1) if x not in taken]
        u = rng.choice(cand)
        nxt = min([b[0] for b in blocks if b[0] > u] + [top_units])
        size = rng.choice([8 * (nxt - u), 8 * (nxt - u), 8 * (nxt - u) - 3, rng.randrange(1, 300), 0, 8])
    else:
        u = rng.choice([top_units, top_units, rng.randrange(0, top_units + 6)])
        size = rng.choice([0, 1, 7, 8, 9, 100, 1000, 0xFFF8, 0xFFFF])
    seg, off = S1 + u // 2, (u % 2) * 8
    r = rng.random()
    if r < 0.08:
        off |= rng.choice([1, 2, 4, 0x10])
    elif r < 0.12:
        seg = S1 - rng.choice([0, 1, 2])
        if seg < S1:
            seg = S1
    if rng.random() < 0.05:
        size = 0
    return mem, seg, off, size


def heap_free_case(rng):
    mem, seg, off, size = gen_free(rng, 'free')

    def model(st, regs, M):
        return M.free_block(st, regs)
    return base_case(0x41E, rng, mem=mem, regs={'ax': size, 'bx': seg, 'cx': off, 'es': 0x1234, 'si': 0x77, 'dx': 0x55, 'di': 0x66}, out_regs=['ax', 'bx', 'cx', 'dx', 'di', 'es', 'si'], far=False, model=model, check_carry=True)


def heap_free_far_case(rng):
    mem, seg, off, size = gen_free(rng, 'free')

    def model(st, regs, M):
        return M.free_mem_far(st, regs, [seg, off, size], (0, 0xF000))
    return base_case(0x29F, rng, mem=mem, args=[seg, off, size], regs={'es': 0x1234}, out_regs=['ax', 'bx', 'cx', 'dx', 'di', 'es', 'si'], model=model)


def heap_max_case(rng):
    mem = {}
    NP, top_units, blocks, ptr = heap(rng, mem)
    if blocks and rng.random() < 0.3:          # a size low word that carries into the high word when the gap's is added
        seg, off = ptr(blocks[0][0])
        put(mem, seg, off + 4, w16(rng.choice([0xFFFF, 0xFFF8, 0x8000, rng.randrange(0x10000)])))

    def model(st, regs, M):
        return M.max_avail(st, regs)
    return base_case(0x303, rng, mem=mem, regs={'es': 0x1234}, out_regs=['ax', 'dx', 'cx', 'bx', 'si', 'di'], model=model)


def merge_case(rng):
    mem, seg, off, size = gen_free(rng, 'free')
    NP = (int.from_bytes(mem[DSB * 16 + 0xA4FA], 'little') - S1) if (DSB * 16 + 0xA4FA) in mem else 0
    heap_top = int.from_bytes(mem[DSB * 16 + 0xA4FA], 'little')
    blk = (seg, off)
    if rng.random() < 0.6:
        put(mem, blk[0], blk[1] + 4, w16(rng.choice([0, 8])) + w16(rng.randrange(0, 4)))
    nxt = rng.choice([(S1 + rng.randrange(0, 0x40), rng.choice([0, 8])), (heap_top, 0), (blk[0] + rng.randrange(0, 4), blk[1] ^ rng.choice([0, 8]))])
    if rng.random() < 0.5:         # make the successor exactly adjacent to the block
        lo, hi = rng.choice([0, 8, 0xF8]), rng.randrange(0, 5)
        if lo == 0xF8:
            blk = (blk[0], 0)
            seg, off = blk
        put(mem, blk[0], blk[1] + 4, w16(lo) + w16(hi))
        end = blk[0] * 16 + blk[1] + hi * 16 + lo
        nxt = (end // 16, end % 16)
        if rng.random() < 0.2:
            nxt = (heap_top, 0)
            end = heap_top * 16
            put(mem, blk[0], blk[1] + 4, w16(0) + w16((end - blk[0] * 16 - blk[1]) // 16 & 0xFFFF))
    put(mem, nxt[0], nxt[1], rnd(rng, 4) + w16(rng.choice([0, 8, 0xF8, 0x80])) + w16(rng.randrange(0, 6)))
    nxt_seg, nxt_off = nxt

    def model(st, regs, M):
        M.merge(st, regs)
    return base_case(0x47D, rng, mem=mem, regs={'bx': blk[0], 'cx': blk[1], 'di': nxt_off, 'es': nxt_seg, 'ax': 9, 'dx': 9, 'si': 7}, out_regs=['ax', 'bx', 'cx', 'dx', 'di', 'es', 'si'], far=False, model=model)


IMAGE_END = 0x19B0
FILE_AT = {S1: 0x100}


def cpu_case(rng, kind='386'):
    import unicorn
    from unicorn import x86_const as X

    def hi_set(uc):
        uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) | FLAGS_HI)

    def hi_clear(uc):
        uc.reg_write(X.UC_X86_REG_EFLAGS, uc.reg_read(X.UC_X86_REG_EFLAGS) & ~FLAGS_HI)
    hooks = {'8086': {0xBA: hi_set, 0xCA: hi_set}, '286': {0xBA: hi_clear, 0xCA: hi_clear}, '386': {}}[kind]
    return base_case(0xB1, rng, mem={}, hooks=hooks, out_regs=['ax'], far=False, model=lambda st, regs, M: M.cpu_probe(st, regs, kind), kind=kind)


def asciiz_case(rng):
    img = {a - CS * 16: b for a, b in LIB.image().items()}
    zeros = [o for o in range(IMAGE_END) if img.get(o, 0) == 0]
    start = rng.choice([0x23B, 0x23C, 0x257, 0x25B, 0x25F, 0x262, 0x267] + [rng.randrange(0, IMAGE_END - 1) for _ in range(6)])
    while start < IMAGE_END - 1 and img.get(start, 0) == 0 and rng.random() < 0.9:
        start += 1
    if not any(img.get(o, 0) == 0 for o in range(start, IMAGE_END)):
        start = 0x23B
    return base_case(0x1F0, rng, mem={}, regs={'bx': start, 'ax': rng.randrange(0x10000), 'dx': rng.randrange(0x10000)}, out_regs=['ax', 'bx', 'dx'], far=False,
                     model=lambda st, regs, M: M.print_asciiz(st, regs), cs_image=True)


def digits_case(rng, which):
    ax = rng.choice([rng.randrange(0x10000), rng.randrange(256), 0, 0xFF, 99, 100, 255])
    cl = rng.choice([1, 2, 3, 10, 16, 100, rng.randrange(1, 256)])
    regs = {'ax': ax, 'cx': rng.randrange(0x10000) & 0xFF00 | (cl if which == 'div' else rng.randrange(256)), 'dx': rng.randrange(0x10000)}
    entry, fn = {'div': (0x20A, 'digit_div'), 'three': (0x1FE, 'three_digits'), 'hex': (0x22A, 'hex_digit')}[which]
    if which == 'hex':
        regs['ax'] = rng.choice([ax & 0xFFFF, rng.randrange(0, 0x20), rng.randrange(0, 0x20), 0xA, 0x9, 0xB])
    return base_case(entry, rng, mem={}, regs=regs, out_regs=['ax', 'cx', 'dx'], far=False, model=lambda st, regs, M: getattr(M, fn)(st, regs))


def get_mem_case(rng):
    arg = rng.randrange(0x10000)
    script = {'check353': [{'carry': rng.random() < 0.4, 'regs': {'ax': rng.randrange(0x10000)}}]}
    return base_case(0x28A, rng, mem={}, args=[arg], script=script, stubs=('check353',), out_regs=['ax'], model=lambda st, regs, M: M.get_mem(st, regs, [arg], (0, 0xF000)))


def assign_case(rng):
    mem = {}
    put(mem, S2, 0, rnd(rng, 0x400))
    put(mem, S3, 0, rnd(rng, 0x400))
    fo = rng.choice([0, 0x10, 0x100, 0x1F0])
    n = rng.choice([0, 1, 5, 20, 78, 79, 80, 100, 200])
    body = bytes((rng.randrange(1, 256) if rng.random() > 0.02 else 0) for _ in range(n))
    no = rng.choice([0, 0x20, 0x100])
    put(mem, S3, no, bytes([n]) + body)
    return base_case(0x4EE, rng, mem=mem, args=[S2, fo, S3, no], out_regs=['ax', 'dx'], model=lambda st, regs, M: M.assign(st, regs, [(S2, fo), (S3, no)]))


def file_record(rng, mem, seg, fo, mode, buf_seg, size=None, pos=None, end=None):
    size = rng.choice([0x10, 0x80, 0x200]) if size is None else size
    boff = rng.choice([0, 0x100, 0x3000])
    rec = bytearray(rnd(rng, 0x30))
    rec[0:2] = w16(rng.randrange(0x10000))
    rec[2:4] = w16(mode)
    rec[4:6] = w16(size)
    rec[6:8] = w16(rng.randrange(0x10000))
    rec[8:10] = w16(rng.randrange(0, size + 1) if pos is None else pos)
    rec[10:12] = w16(rng.randrange(0, size + 1) if end is None else end)
    rec[12:14] = w16(boff)
    rec[14:16] = w16(buf_seg)
    for off in (0x10, 0x14, 0x18, 0x1C):
        rec[off:off + 2] = w16(0)
        rec[off + 2:off + 4] = w16(LIB.HANDLER_SEG)
    put(mem, seg, fo, bytes(rec))
    return boff, size


def open_case(rng, entry):
    mem = {}
    put(mem, DSB, 0xA51A, w16(0))
    fo = FILE_AT[S1]
    put(mem, S1, 0, rnd(rng, 0x400))
    mode = rng.choice([0xD7B0, 0xD7B0, 0xD7B1, 0xD7B2, 0x1234, 0])
    file_record(rng, mem, S1, fo, mode, S2)
    put(mem, DSB, 0xA51A, w16(rng.choice([0, 0, 0, 0x55])))
    script = {'handler': [{'regs': {'ax': rng.choice([0, 0, 0, 5, 0x99])}} for _ in range(4)]}
    mode_new = 0xD7B1 if entry == 0x56C else 0xD7B2
    return base_case(entry, rng, mem=mem, args=[S1, fo], script=script, stubs=(), out_regs=[], model=lambda st, regs, M: M.open_file(st, mode_new, S1, fo))


def flush_script(rng, fo, count, size, to=None):
    """the flush's effect on the file record: BufPos 0 and a BufEnd"""
    effects = []
    for _ in range(count):
        end = rng.randrange(0, 0x40) if to is None else to
        effects.append({'mem': {S1 * 16 + fo + 8: w16(0) + w16(end)}})
    return effects


def read_case(rng):
    mem = {}
    fo = FILE_AT[S1]
    put(mem, S1, 0, rnd(rng, 0x400))
    put(mem, S2, 0, rnd(rng, 0x400))
    mode = rng.choice([0xD7B1, 0xD7B1, 0xD7B1, 0xD7B2, 0xD7B0])
    boff, size = file_record(rng, mem, S1, fo, mode, S2, size=0x80, pos=rng.choice([0, 5, 0x20]), end=rng.choice([0, 0x20, 0x20, 0x40]))
    put(mem, DSB, 0xA51A, w16(rng.choice([0, 0, 0, 0, 7])))
    script = {'fn': [{'regs': {'ax': rng.choice([0, 0, LIB.FN_OFF, LIB.FN_OFF]), 'si': rng.randrange(0x10000), 'es': rng.randrange(0x10000)}} for _ in range(4)],
              'flush': flush_script(rng, fo, 6, size)}
    script['fn'].append({'regs': {'ax': 0, 'si': 0, 'es': 0}})        # the scan ends at its fifth call at the latest
    for fx in script['fn']:
        fx['regs']['si'] = (boff + rng.randrange(0, 0x41)) & 0xFFFF
    regs = {'es': S1, 'bx': fo, 'ax': LIB.FN_OFF, 'dx': rng.randrange(0x10000), 'cx': rng.randrange(0x10000), 'di': rng.randrange(0x10000)}
    return base_case(0x6A1, rng, mem=mem, regs=regs, script=script, stubs=('flush',), out_regs=['ax', 'dx', 'bx', 'es'], far=False, model=lambda st, regs_, M: M.read_loop(st, regs_))


def write_spaces_case(rng):
    mem = {}
    fo = FILE_AT[S1]
    put(mem, S1, 0, rnd(rng, 0x400))
    put(mem, S2, 0, rnd(rng, 0x4000))
    mode = rng.choice([0xD7B2, 0xD7B2, 0xD7B2, 0xD7B1])
    size = rng.choice([0x10, 0x40, 0x100])
    boff, size = file_record(rng, mem, S1, fo, mode, S2, size=size, pos=rng.choice([0, 3, size - 1, size]))
    put(mem, DSB, 0xA51A, w16(rng.choice([0, 0, 0, 0, 3])))
    script = {'flush': [{'mem': {S1 * 16 + fo + 8: w16(rng.choice([0, 0, 5]))}} for _ in range(200)]}
    regs = {'es': S1, 'bx': fo, 'dx': rng.choice([0, 1, 7, 0x10, 0x41, 0x100, 0x230]), 'cx': rng.randrange(0x10000), 'di': rng.randrange(0x10000), 'si': rng.randrange(0x10000)}
    return base_case(0x6FF, rng, mem=mem, regs=regs, script=script, stubs=('flush',), out_regs=['dx', 'cx', 'di', 'si'], far=False, model=lambda st, regs_, M: M.write_spaces(st, regs_))


def write_bytes_case(rng):
    mem = {}
    fo = FILE_AT[S1]
    put(mem, S1, 0, rnd(rng, 0x400))
    put(mem, S2, 0, rnd(rng, 0x4000))
    put(mem, S3, 0, rnd(rng, 0x1000))
    mode = rng.choice([0xD7B2, 0xD7B2, 0xD7B2, 0xD7B1])
    size = rng.choice([0x10, 0x40, 0x100])
    boff, size = file_record(rng, mem, S1, fo, mode, S2, size=size, pos=rng.choice([0, 3, size - 1, size]))
    put(mem, DSB, 0xA51A, w16(rng.choice([0, 0, 0, 0, 3])))
    script = {'flush': [{'mem': {S1 * 16 + fo + 8: w16(rng.choice([0, 0, 5]))}} for _ in range(200)]}
    regs = {'es': S1, 'bx': fo, 'ax': rng.choice([0, 1, 7, 0x10, 0x41, 0x100, 0x230]), 'dx': S3, 'si': rng.randrange(0, 0x400), 'cx': rng.randrange(0x10000), 'di': rng.randrange(0x10000)}
    return base_case(0x74E, rng, mem=mem, regs=regs, script=script, stubs=('flush',), out_regs=['ax', 'si', 'cx', 'di'], far=False, model=lambda st, regs_, M: M.write_bytes(st, regs_))


KINDS = {'cpu8086': lambda rng: cpu_case(rng, '8086'), 'cpu286': lambda rng: cpu_case(rng, '286'), 'cpu386': lambda rng: cpu_case(rng, '386'), 'asciiz': asciiz_case,
         'div': lambda rng: digits_case(rng, 'div'), 'three': lambda rng: digits_case(rng, 'three'), 'hex': lambda rng: digits_case(rng, 'hex'), 'get_mem': get_mem_case,
         'free': heap_free_case, 'free_far': heap_free_far_case, 'max': heap_max_case, 'merge': merge_case, 'assign': assign_case, 'reset': lambda rng: open_case(rng, 0x56C),
         'rewrite': lambda rng: open_case(rng, 0x571), 'read': read_case, 'spaces': write_spaces_case, 'bytes': write_bytes_case}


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
            out = _OUT[key]
            problems += compare(f'{kind} case {n}', out, case, model)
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

def crafted(entry, regs=None, mem=None, args=(), script=None, stubs=(), far=True):
    return base_case(entry, None, regs=regs or {}, mem=mem or {}, args=list(args), script=script or {}, stubs=stubs, far=far)


def ints(out):
    return [e[2] for e in out['events'] if e[0] == 'int21']


def claim_problems(model=MODEL):
    problems = []

    def need(ok, text):
        if not ok:
            problems.append(text)
    # 00B1 stores 0, 1 or 2 at DS:A52A (8086, 80286, later), and the model agrees with the machine on each
    for kind, v in (('8086', 0), ('286', 1), ('386', 2)):
        case = cpu_case(None, kind)
        out = run_machine(case)
        need(out['ds_bytes'][0xA52A] == v and out['ax'] == v, f'the CPU probe of a {kind} answers {out["ds_bytes"][0xA52A]}, not {v}')
        problems += compare(f'cpu {kind}', out, case, model)
    # 01FE: the three decimal digits of AL, always three
    for v, text in ((0, '000'), (7, '007'), (99, '099'), (100, '100'), (255, '255')):
        out = run_machine(crafted(0x1FE, {'ax': v}, far=False))
        need(bytes(ints(out)).decode() == text, f'01FE prints {bytes(ints(out))!r} for {v}, not {text}')
    # 022A: 0 .. 9 and A .. F, and a value of 0x10 and more goes on from `:` + 7 (not a digit)
    for v, ch in ((0, '0'), (9, '9'), (10, 'A'), (15, 'F'), (16, 'G')):
        out = run_machine(crafted(0x22A, {'ax': v}, far=False))
        need(chr(ints(out)[0]) == ch, f'022A prints {chr(ints(out)[0])!r} for {v}, not {ch!r}')
    # 028A: the answer of 0353 is the carry: set, it is run-time error 203 (0xCB)
    out = run_machine(crafted(0x28A, args=[5], script={'check353': [{'carry': True}]}, stubs=('check353',)))
    need(out['events'][-1] == ('runerror', 0xCB, 0, 0xF000), f'028A with the carry set ends {out["events"][-1]}')
    out = run_machine(crafted(0x28A, args=[5], script={'check353': [{'carry': False, 'regs': {'ax': 0x1234}}]}, stubs=('check353',)))
    need(out['ax'] == 0x1234 and out['events'][-1][0] == 'check353', '028A with the carry clear does not return the answer of 0353')
    # 029F: a pointer 041E refuses is run-time error 204 (0xCC); the heap top is a pointer it refuses
    mem = {}
    heap(random.Random(5), mem)
    top = int.from_bytes(mem[DSB * 16 + 0xA4FA], 'little')
    out = run_machine(crafted(0x29F, mem=dict(mem), args=[top, 0, 8]))
    need(out['events'][-1] == ('runerror', 0xCC, 0, 0xF000), f'029F of the heap top ends {out["events"][-1]}')
    # 041E: a block next to the heap top is not linked: the top moves down to it
    mem = {}
    heap(random.Random(6), mem, free_blocks=0)
    top = int.from_bytes(mem[DSB * 16 + 0xA4FA], 'little')
    out = run_machine(crafted(0x41E, {'ax': 16, 'bx': top - 1, 'cx': 0}, mem=dict(mem), far=False))
    need(not out['flags'] & 1 and int.from_bytes(out['ds_bytes'][0xA4FA:0xA4FC], 'little') == top - 1, '041E of the block below the heap top does not move the top down')
    # 041E: a block on an empty list becomes the list
    mem = {}
    heap(random.Random(6), mem, free_blocks=0)
    out = run_machine(crafted(0x41E, {'ax': 8, 'bx': S1 + 2, 'cx': 0}, mem=dict(mem), far=False))
    need(not out['flags'] & 1 and int.from_bytes(out['ds_bytes'][0xA500:0xA502], 'little') == 0 and int.from_bytes(out['ds_bytes'][0xA502:0xA504], 'little') == S1 + 2, '041E does not put a block on an empty list')
    # 04EE: the name is cut at 79 characters
    mem = {}
    put(mem, S2, 0, rnd(random.Random(1), 0x400))
    put(mem, S3, 0, bytes([100]) + bytes([65]) * 100)
    out = run_machine(crafted(0x4EE, mem=mem, args=[S2, 0, S3, 0]))
    name = bytes(out['seg_bytes'][1][0x30:0x30 + 90])
    need(name == bytes([65]) * 79 + b'\0' + name[80:], 'Assign does not cut the name at 79 characters')
    need(int.from_bytes(out['seg_bytes'][1][2:4], 'little') == 0xD7B0 and int.from_bytes(out['seg_bytes'][1][4:6], 'little') == 0x80, 'Assign does not leave a closed file with a 0x80-byte buffer')
    # 056C: a file in no known mode is error 0x66 and is left as it is
    mem = {}
    file_record(random.Random(2), mem, S1, 0x100, 0x1234, S2)
    out = run_machine(crafted(0x56C, mem=mem, args=[S1, 0x100]))
    need(int.from_bytes(out['ds_bytes'][0xA51A:0xA51C], 'little') == 0x66 and not out['events'], 'Reset of a file in no mode is not error 0x66 without a handler call')
    # 056C: a closed file is opened through the handler at +0x10 (bx 0x10 at the call)
    mem = {}
    file_record(random.Random(2), mem, S1, 0x100, 0xD7B0, S2)
    out = run_machine(crafted(0x56C, mem=mem, args=[S1, 0x100], script={'handler': [{'regs': {'ax': 0}}]}))
    need([(e[0], e[1]['bx']) for e in out['events']] == [('handler', 0x10)] and int.from_bytes(out['seg_bytes'][0][0x102:0x104], 'little') == 0xD7B1, 'Reset of a closed file does not call the open handler (+0x10) and leave the mode 0xD7B1')
    # 06FF: spaces are the byte 0x20 written into the buffer at BufPos
    mem = {}
    put(mem, S1, 0, rnd(random.Random(3), 0x400))
    put(mem, S2, 0, bytes([0x41]) * 0x400)
    file_record(random.Random(2), mem, S1, 0x100, 0xD7B2, S2, size=0x40, pos=2)
    put(mem, DSB, 0xA51A, w16(0))
    out = run_machine(crafted(0x6FF, {'es': S1, 'bx': 0x100, 'dx': 5}, mem=mem, stubs=('flush',), far=False))
    boff = int.from_bytes(mem[S1 * 16 + 0x100][12:14], 'little')
    need(out['seg_bytes'][1][boff + 2:boff + 7] == bytes([0x20]) * 5 and out['seg_bytes'][1][boff + 7] == 0x41, '06FF does not write DX spaces at BufPos')
    return problems


# ---- the record ------------------------------------------------------------------------------------------------------------------------------------------------------


def build_record():
    MODEL.HIT.clear()
    for kind in KINDS:
        for case in cases_of(kind, COUNT, SEED):
            run_model(case)
    return {'schema': 'runtime-26c9/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'26C9:{a}' for a in ROUTINES],
            'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(), 'cases': {'per kind': COUNT, 'kinds': list(KINDS), 'seed': SEED}, 'reached': dict(sorted(MODEL.HIT.items()))}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + all_problems(count=COUNT, seed=SEED) + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T503 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T503 ok: {len(ROUTINES)} routines pinned, {len(rec["cited"])} instructions cited, the call sites as recorded, {len(KINDS)} kinds of {COUNT} random cases against the machine code, the named claims, branches reached {len(rec["reached"])}')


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
