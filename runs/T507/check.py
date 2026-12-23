#!/usr/bin/env python3
"""T507: the 26C9 runtime routines `07A5 07E5 0806 0821 082F 083D 0878 08A4 08FA 092C 097D 09BE 09D3 09E8 0A03`: the listing they are run from, the rules the finding states (`model.py`) and their machine code run by Unicorn (`rtlib.py`).
The buffer drivers `06A1`, `06FF`, `074E` (T503) and the callbacks inside `07A5` and `083D` run for real; only the DOS interrupt and the far handlers of a file record are stubbed."""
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
    spec = importlib.util.spec_from_file_location(f't507_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


LIB = _load('rtlib')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'runtime-r0001.json'
DSB, S1, S2, S3 = LIB.DS, *LIB.SEGS
SSB = LIB.SS
CS = LIB.CS
ORACLE = LIB                       # the machine-code side (tools/model_probe.py caches its calls)
COUNT = 200
SEED = 1

ROUTINES = ['07A5', '07E5', '0806', '0821', '082F', '083D', '0878', '08A4', '08FA', '092C', '097D', '09BE', '09D3', '09E8', '0A03']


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
    """(the data segment, the four other segments: three test segments and the stack) as the machine starts: the data image, zero segments, then the overlay."""
    ds = bytearray(LIB.data())
    segs = [bytearray(0x10000) for _ in range(4)]
    for a, raw in mem.items():
        for base, buf in [(DSB, ds)] + list(zip(LIB.SEGS + (SSB,), segs)):
            if base * 16 <= a < base * 16 + 0x10000:
                buf[a - base * 16:a - base * 16 + len(raw)] = raw
    return ds, segs


def put(mem, seg, off, raw):
    mem[seg * 16 + off] = bytes(raw)


def w16(v):
    return (v & 0xFFFF).to_bytes(2, 'little')


def run_machine(case):
    m = LIB.machine(case['stubs'])
    return m.run(case['entry'], case['regs'], dict(case['mem']), case.get('args', []), case.get('far', True), case.get('script'), case.get('hooks'))


def run_model(case, model=MODEL):
    ds, segs = initial(case['mem'])
    st = model.State(ds, segs, case.get('script'))
    regs = {r: case['regs'].get(r, 0) for r in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'es', 'ds', 'bp')}
    case['model'](st, regs, model)
    return st, regs


def compare(label, out, case, model=MODEL):
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        st, regs = run_model(case, model)
    except model.Fail as e:
        return [f'{label}: the model could not run: {e}']
    except Exception as e:
        return [f'{label}: the model failed: {e!r}']
    problems = []
    for r in case['out_regs']:
        if out[r] != regs[r] & 0xFFFF:
            problems.append(f'{label}: {r.upper()} is {out[r]:04X}, the model says {regs[r] & 0xFFFF:04X}')
    got = list(out['events'])
    mine = st.events
    if len(got) != len(mine):
        problems.append(f'{label}: {len(got)} events, the model says {len(mine)}: {[e[0] for e in got][:6]} {[e[0] for e in mine][:6]}')
    else:
        for k, (a, b) in enumerate(zip(got, mine)):
            if a[0] != b[0] or any(a[1].get(key) != v for key, v in b[1].items()):
                problems.append(f'{label}: event {k} is {a[0]} {a[1]}, the model says {b[0]} {b[1]}')
                break
    if out['ds_bytes'] != bytes(st.mem[DSB]):
        a = next(i for i in range(0x10000) if out['ds_bytes'][i] != st.mem[DSB][i])
        problems.append(f'{label}: DS:{a:04X} is {out["ds_bytes"][a]:02x}, the model says {st.mem[DSB][a]:02x}')
    for n, seg in enumerate(LIB.SEGS):
        if out['seg_bytes'][n] != bytes(st.mem[seg]):
            a = next(i for i in range(0x10000) if out['seg_bytes'][n][i] != st.mem[seg][i])
            problems.append(f'{label}: {seg:04X}:{a:04X} is {out["seg_bytes"][n][a]:02x}, the model says {st.mem[seg][a]:02x}')
    if case.get('ss_window'):
        lo, hi = case['ss_window']
        if out['ss_bytes'][lo:hi] != bytes(st.mem[SSB][lo:hi]):
            a = next(i for i in range(lo, hi) if out['ss_bytes'][i] != st.mem[SSB][i])
            problems.append(f'{label}: the stack buffer byte {a:04X} is {out["ss_bytes"][a]:02x}, the model says {st.mem[SSB][a]:02x}')
    return problems


# ---- the cases -------------------------------------------------------------------------------------------------------------------------------------------------------

def base_case(entry, rng, **kw):
    case = {'entry': entry, 'regs': {}, 'mem': {}, 'stubs': (), 'script': {}, 'out_regs': [], 'far': True}
    case.update(kw)
    return case


def entry_bp(args, far=True):
    """BP after `push bp` of a routine called with these word arguments (the stack starts at 0xFFF0)"""
    return 0xFFF0 - 2 * len(args) - (4 if far else 2) - 2


FILE_AT = 0x100
ALPHA = [0x41, 0x42, 0x20, 0x31, 0x0D, 0x0A, 0x1A, 0x61, 0x0D, 0x0A]


def file_record(rng, mem, mode, buf_seg=S2, size=None, pos=None, end=None, flush=True):
    size = rng.choice([0x10, 0x40, 0x80]) if size is None else size
    boff = rng.choice([0, 0x100, 0x3000])
    rec = bytearray(rnd(rng, 0x30))
    rec[2:4] = w16(mode)
    rec[4:6] = w16(size)
    rec[8:10] = w16(rng.randrange(0, size + 1) if pos is None else pos)
    rec[10:12] = w16(rng.randrange(0, size + 1) if end is None else end)
    if pos is None and end is None and rec[8] > rec[10]:
        rec[8:10], rec[10:12] = rec[10:12], rec[8:10]
    rec[12:14] = w16(boff)
    rec[14:16] = w16(buf_seg)
    for off in (0x10, 0x14):
        rec[off:off + 4] = w16(0) + w16(LIB.HANDLER_SEG)
    rec[0x1C:0x20] = w16(0x10) + w16(LIB.HANDLER_SEG - 1)                                    # the close handler, named another way, so that the word at +0x1B is not 0
    rec[0x18:0x1C] = (w16(0x10) + w16(LIB.HANDLER_SEG)) if flush else (w16(0) + w16(0))      # the word at +0x1A is the flush function's segment: 0 means none
    put(mem, S1, FILE_AT, bytes(rec))
    return boff, size


def text(rng, n):
    return bytes(rng.choice(ALPHA) for _ in range(n))


def refills(rng, size, boff, count=5):
    """the effects of `0821` on a file: BufPos 0, a BufEnd, new buffer bytes"""
    out = []
    for _ in range(count):
        end = rng.choice([0, 3, 0x10, size, rng.randrange(0, size + 1)])
        out.append({'regs': {'ax': rng.choice([0, 0, 0, 5, 0x1234])}, 'mem': {S1 * 16 + FILE_AT + 8: w16(0) + w16(end), S2 * 16 + boff: text(rng, size)}})
    return out


def io_state(rng, mem):
    put(mem, DSB, 0xA51A, w16(rng.choice([0, 0, 0, 0, 0, 7])))
    put(mem, DSB, 0xA52E, rng.choice([b'\r\n', b'\r\n', b'\n\r', rnd(rng, 2)]))


def readln_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x400))
    mode = rng.choice([FMIN] * 5 + [0xD7B2, 0xD7B0])
    flush = rng.random() < 0.7
    boff, size = file_record(rng, mem, mode, flush=flush)
    put(mem, S2, boff, text(rng, size + 4))
    io_state(rng, mem)
    script = {'handler': refills(rng, size, boff), 'flushfn': [{'regs': {'ax': rng.choice([0, 0, 5, 0x1234])}} for _ in range(3)]}
    return base_case(0x7A5, rng, mem=mem, args=[S1, FILE_AT], script=script, out_regs=[], model=lambda st, regs, M: M.read_ln(st, regs, (S1, FILE_AT)))


FMIN = 0xD7B1


def writeln_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x400))
    put(mem, S2, 0, rnd(rng, 0x4000))
    mode = rng.choice([0xD7B2] * 5 + [FMIN])
    boff, size = file_record(rng, mem, mode, size=rng.choice([0x10, 0x40]), pos=rng.choice([0, 1, 0x0E, 0x0F, 0x10, 0x3F]), flush=rng.random() < 0.7)
    rec_size = int.from_bytes(mem[S1 * 16 + FILE_AT][4:6], 'little')
    if int.from_bytes(mem[S1 * 16 + FILE_AT][8:10], 'little') > rec_size:
        put(mem, S1, FILE_AT + 8, w16(rec_size))
    io_state(rng, mem)
    script = {'handler': [{'regs': {'ax': rng.choice([0, 0, 5, 0x1234])}, 'mem': {S1 * 16 + FILE_AT + 8: w16(rng.choice([0, 0, 1]))}} for _ in range(6)], 'flushfn': [{'regs': {'ax': rng.choice([0, 0, 5, 0x1234])}} for _ in range(3)]}
    return base_case(0x7E5, rng, mem=mem, args=[S1, FILE_AT], script=script, model=lambda st, regs, M: M.write_ln(st, regs, (S1, FILE_AT)))


def flush_dev_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x400))
    file_record(rng, mem, rng.choice([FMIN, 0xD7B2]), flush=rng.random() < 0.6)
    io_state(rng, mem)
    script = {'flushfn': [{'regs': {'ax': rng.choice([0, 0, 5, 0x1234])}}]}
    return base_case(0x806, rng, mem=mem, args=[S1, FILE_AT], script=script, model=lambda st, regs, M: M.flush_dev(st, regs, (S1, FILE_AT)))


def flush_call_case(rng, entry, kind):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x400))
    file_record(rng, mem, rng.choice([FMIN, 0xD7B2]))
    io_state(rng, mem)
    script = {kind: [{'regs': {'ax': rng.choice([0, 0, 5, 0x99, 0x1234])}}]}
    fn = 'flush_io' if kind == 'handler' else 'flush_fn'
    return base_case(entry, rng, mem=mem, regs={'es': S1, 'bx': FILE_AT}, script=script, far=False, model=lambda st, regs, M: getattr(M, fn)(st, regs))


def read_string_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x400))
    put(mem, S3, 0, rnd(rng, 0x400))
    boff, size = file_record(rng, mem, rng.choice([FMIN] * 5 + [0xD7B2]), flush=False)
    put(mem, S2, boff, text(rng, size + 4))
    io_state(rng, mem)
    count = rng.choice([0, 1, 3, 10, 40, 0x7F])
    doff = rng.choice([0, 0x20, 0x100])
    script = {'handler': refills(rng, size, boff)}
    return base_case(0x83D, rng, mem=mem, args=[S1, FILE_AT, S3, doff, count], script=script, model=lambda st, regs, M: M.read_string(st, regs, (S1, FILE_AT, S3, doff, count)))


def write_string_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x400))
    put(mem, S2, 0, rnd(rng, 0x4000))
    put(mem, S3, 0, rnd(rng, 0x400))
    n = rng.choice([0, 1, 5, 20, 0xFF])
    soff = rng.choice([0, 0x40])
    put(mem, S3, soff, bytes([n]) + rnd(rng, n))
    boff, size = file_record(rng, mem, rng.choice([0xD7B2] * 5 + [FMIN]), size=0x80, pos=rng.choice([0, 3, 0x0F]), flush=False)
    io_state(rng, mem)
    width = rng.choice([0, 1, n, n + 1, n + 7, 40, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x10000)])
    script = {'handler': [{'regs': {'ax': rng.choice([0, 0, 5, 0x1234])}, 'mem': {S1 * 16 + FILE_AT + 8: w16(rng.choice([0, 0, 1]))}} for _ in range(300)]}
    return base_case(0x878, rng, mem=mem, args=[S1, FILE_AT, S3, soff, width], script=script, model=lambda st, regs, M: M.write_string(st, regs, (S1, FILE_AT, S3, soff, width)))


def psp_state(rng, mem, long_name=0.05):
    """a PSP in the third test segment: its command tail at 0x80, the environment segment at 0x2C (the second test segment)"""
    put(mem, S3, 0, rnd(rng, 0x100))
    n = rng.choice([0, 1, 2, 3, 5])
    tail = b''.join(bytes([rng.choice([0x20, 0x09, 0x01])]) * rng.choice([0, 1, 2]) + bytes(rng.randrange(0x21, 0x7F) for _ in range(rng.choice([1, 3, 8]))) for _ in range(n))
    tail += bytes([0x20]) * rng.choice([0, 1])
    tail = tail[:0x7E]
    put(mem, S3, 0x80, bytes([len(tail) + 1]) + b' ' + tail)
    put(mem, S3, 0x2C, w16(S2))
    put(mem, DSB, 0xA516, w16(S3))
    put(mem, DSB, 0xA51A, w16(0))
    env = b''.join(bytes(rng.randrange(0x41, 0x5B) for _ in range(rng.choice([4, 9]))) + b'\0' for _ in range(rng.choice([0, 1, 3]))) + b'\0' + w16(1)
    name = bytes(rng.randrange(0x41, 0x7B) for _ in range(rng.choice([0, 1, 7, 30]))) + b'\0'
    if rng.random() < long_name:
        name = bytes([0x41]) * 0x100
    put(mem, S2, 0, env + name + rnd(rng, 8))
    return mem


def param_str_case(rng):
    mem = psp_state(rng, {}, long_name=0.4)
    put(mem, S1, 0, rnd(rng, 0x400))
    n = rng.choice([0, 0, 1, 2, 3, 4, 6])
    doff = rng.choice([0, 0x100])
    script = {'int21': [{'regs': {'ax': rng.choice([0x0205, 0x0303, 0x0500, 0x6300])}}]}
    return base_case(0x8A4, rng, mem=mem, args=[S1, doff, n], script=script, model=lambda st, regs, M: M.param_str(st, regs, (S1, doff, n)))


def params_case(rng):
    mem = psp_state(rng, {})
    n = rng.choice([1, 2, 3, 5, 0xFFFF])

    def model(st, regs, M):
        bx, si, ax, dx = M.command_words(st, st.rd16(DSB, 0xA516), n)
        regs.update(bx=bx, si=si, ax=ax, dx=dx, es=S3)
    return base_case(0x8FA, rng, mem=mem, regs={'dx': n}, far=False, out_regs=['bx', 'si', 'ax', 'dx', 'es'], model=model)


def get_dir_case(rng):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x200))
    drive = rng.choice([0, 0, 1, 3, 26])
    count = rng.choice([0, 1, 3, 20, 60, 0x7F])
    path = bytes(rng.choice(b'ABC\\DIR12') for _ in range(rng.choice([0, 1, 7, 40, 100])))
    script = {'int21': ([{'regs': {'ax': rng.choice([0x0000, 0x0102, 0x0202])}}] if drive == 0 else []) + [{'carry': rng.random() < 0.2, 'dsi': path}]}
    doff = rng.choice([0, 0x80])
    args = [drive, S1, doff, count]
    bp = entry_bp(args)
    put(mem, SSB, bp - 0x80, rnd(rng, 0x80))                  # stale bytes on the stack
    return base_case(0x92C, rng, mem=mem, args=args, script=script, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.get_dir(st, dict(regs, bp=bp), (drive, S1, doff, count)))


def path_string(rng):
    first = rng.choice([b'', b'C:', b'c:\\GAME', b'D:DIR', b'\\TOP', b'SUB\\X', b'A:\\', b'z:'])
    s = first + bytes(rng.choice(b'abcXYZ\\.') for _ in range(rng.choice([0, 0, 3, 130, 200])))
    return s[:255]


def path_case(rng, entry, fn):
    mem = {}
    put(mem, S1, 0, rnd(rng, 0x200))
    s = path_string(rng)
    put(mem, S3, 0, bytes([len(s)]) + s)
    put(mem, DSB, 0xA51A, w16(0))
    dos = {'carry': rng.random() < 0.4, 'regs': {'ax': rng.choice([3, 5, 0x10, 0x1234])}}
    script = {'int21': [dos]}
    if entry == 0x97D and len(s) >= 2 and s[1] == 0x3A:
        # the drive is selected first (no effect), then read back (AL); the change of directory only for a longer path
        script = {'int21': [{}, {'regs': {'ax': rng.choice([(s[0] & 0xDF) - 0x41 & 0xFF, (s[0] & 0xDF) - 0x41 & 0xFF, 1, 2])}}] + ([dos] if len(s) > 2 else [])}
    args = [S3, 0]
    bp = entry_bp(args)
    return base_case(entry, rng, mem=mem, args=args, script=script, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: getattr(M, fn)(st, dict(regs, bp=bp), (S3, 0)))


def zstr_case(rng):
    mem = {}
    s = bytes(rng.randrange(1, 256) for _ in range(rng.choice([0, 1, 20, 0x7E, 0x7F, 0x80, 200, 255])))
    put(mem, S3, 0, bytes([len(s)]) + s)
    bp = 0x8000
    put(mem, SSB, bp + 6, w16(0) + w16(S3))
    put(mem, SSB, bp - 0x80, rnd(rng, 0x80))
    return base_case(0x9E8, rng, mem=mem, regs={'bp': bp}, far=False, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.z_string(st, bp, S3, 0))


def dos_case(rng):
    mem = {}
    bp = 0x8000
    s = bytes(rng.randrange(1, 256) for _ in range(rng.choice([0, 3, 20]))) + b'\0'
    put(mem, SSB, bp - 0x80, s)
    put(mem, DSB, 0xA51A, w16(0))
    ah = rng.choice([0x39, 0x3A, 0x3B, 0x41])
    script = {'int21': [{'carry': rng.random() < 0.5, 'regs': {'ax': rng.choice([2, 3, 5, 0x10, 0x1234])}}]}
    return base_case(0xA03, rng, mem=mem, regs={'bp': bp, 'ax': ah << 8 | rng.randrange(256)}, script=script, far=False, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.dos_call(st, bp, ah))


KINDS = {'readln': readln_case, 'writeln': writeln_case, 'flush_dev': flush_dev_case, 'flush_io': lambda rng: flush_call_case(rng, 0x821, 'handler'), 'flush_fn': lambda rng: flush_call_case(rng, 0x82F, 'flushfn'),
         'read_string': read_string_case, 'write_string': write_string_case, 'param_str': param_str_case, 'params': params_case, 'get_dir': get_dir_case,
         'ch_dir': lambda rng: path_case(rng, 0x97D, 'ch_dir'), 'mk_dir': lambda rng: path_case(rng, 0x9BE, 'mk_dir'), 'rm_dir': lambda rng: path_case(rng, 0x9D3, 'rm_dir'), 'zstr': zstr_case, 'dos': dos_case}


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

def crafted_file(content, mode=FMIN, pos=0, end=None, size=0x80, flush=False, boff=0x100):
    mem = {}
    put(mem, S1, 0, bytes(0x400))
    rec = bytearray(0x30)
    rec[2:4] = w16(mode)
    rec[4:6] = w16(size)
    rec[8:10] = w16(pos)
    rec[10:12] = w16(len(content) if end is None else end)
    rec[12:14] = w16(boff)
    rec[14:16] = w16(S2)
    for off in (0x10, 0x14):
        rec[off:off + 4] = w16(0) + w16(LIB.HANDLER_SEG)
    rec[0x1C:0x20] = w16(0x10) + w16(LIB.HANDLER_SEG - 1)
    rec[0x18:0x1C] = (w16(0x10) + w16(LIB.HANDLER_SEG)) if flush else bytes(4)
    put(mem, S1, FILE_AT, bytes(rec))
    put(mem, S2, boff, content)
    put(mem, DSB, 0xA51A, w16(0))
    put(mem, DSB, 0xA52E, b'\r\n')
    return mem


def claim_problems(model=MODEL):
    problems = []

    def need(ok, text):
        if not ok:
            problems.append(text)

    def run(case, label):
        out = run_machine(case)
        problems.extend(compare(label, out, case, model))
        return out

    def rec16(out, off):
        return int.from_bytes(out['seg_bytes'][0][FILE_AT + off:FILE_AT + off + 2], 'little')
    nothing = {'handler': [{'regs': {'ax': 0}}] * 4, 'flushfn': [{'regs': {'ax': 0}}] * 2}
    # 07A5: Readln skips to after the CR LF; a Ctrl-Z is left unread
    out = run(base_case(0x7A5, None, mem=crafted_file(b'abc\r\ndef\r\n'), args=[S1, FILE_AT], script=nothing, model=lambda st, regs, M: M.read_ln(st, regs, (S1, FILE_AT))), 'readln')
    need(rec16(out, 8) == 5 and not out['events'], f'Readln of "abc CR LF def" leaves BufPos {rec16(out, 8)}, not 5')
    out = run(base_case(0x7A5, None, mem=crafted_file(b'ab\x1acd'), args=[S1, FILE_AT], script=nothing, model=lambda st, regs, M: M.read_ln(st, regs, (S1, FILE_AT))), 'readln ^Z')
    need(rec16(out, 8) == 2, f'Readln stops at a Ctrl-Z with BufPos {rec16(out, 8)}, not 2')
    # 07A5: the flush function of the file is called after the line when its segment word (+0x1A) is not 0
    out = run(base_case(0x7A5, None, mem=crafted_file(b'x\r\n', flush=True), args=[S1, FILE_AT], script=nothing, model=lambda st, regs, M: M.read_ln(st, regs, (S1, FILE_AT))), 'readln flush')
    need([e[0] for e in out['events']] == ['flushfn'], 'Readln does not call the flush function of a file that has one')
    # 083D: ReadString takes the characters up to the CR, at most the count, and stores the length first
    mem = crafted_file(b'hello\r\nrest')
    put(mem, S3, 0, bytes([0xEE]) * 16)
    out = run(base_case(0x83D, None, mem=mem, args=[S1, FILE_AT, S3, 0, 0x20], script=nothing, model=lambda st, regs, M: M.read_string(st, regs, (S1, FILE_AT, S3, 0, 0x20))), 'readstr')
    need(out['seg_bytes'][2][:6] == b'\x05hello' and rec16(out, 8) == 5, 'ReadString of "hello CR LF rest" is not the string "hello" with BufPos 5')
    mem = crafted_file(b'hello\r\nrest')
    out = run(base_case(0x83D, None, mem=mem, args=[S1, FILE_AT, S3, 0, 3], script=nothing, model=lambda st, regs, M: M.read_string(st, regs, (S1, FILE_AT, S3, 0, 3))), 'readstr 3')
    need(out['seg_bytes'][2][:4] == b'\x03hel' and rec16(out, 8) == 3, 'ReadString with the count 3 does not stop after "hel"')
    # 07E5: the end of a line is the two bytes at DS:A52E
    mem = crafted_file(b'', mode=0xD7B2, pos=0, end=0)
    out = run(base_case(0x7E5, None, mem=mem, args=[S1, FILE_AT], script=nothing, model=lambda st, regs, M: M.write_ln(st, regs, (S1, FILE_AT))), 'writeln')
    need(out['seg_bytes'][1][0x100:0x102] == b'\r\n' and rec16(out, 8) == 2, 'Writeln does not put the two bytes of DS:A52E into the buffer')
    # 0878: a string written in a wider field is preceded by spaces
    mem = crafted_file(b'', mode=0xD7B2, pos=0, end=0)
    put(mem, S3, 0, b'\x03abc')
    out = run(base_case(0x878, None, mem=mem, args=[S1, FILE_AT, S3, 0, 8], script=nothing, model=lambda st, regs, M: M.write_string(st, regs, (S1, FILE_AT, S3, 0, 8))), 'writestr')
    need(out['seg_bytes'][1][0x100:0x108] == b'     abc' and rec16(out, 8) == 8, 'Write(s:8) of "abc" is not five spaces and abc')
    # 08FA: the words of the command tail
    mem = {}
    put(mem, S3, 0, bytes(0x100))
    put(mem, S3, 0x80, bytes([10]) + b'  ab cd  e')
    put(mem, DSB, 0xA516, w16(S3))
    case = base_case(0x8FA, None, mem=mem, regs={'dx': 0xFFFF}, far=False, out_regs=['bx', 'si', 'ax', 'dx', 'es'], model=lambda st, regs, M: regs.update(zip(('bx', 'si', 'ax', 'dx'), M.command_words(st, S3, 0xFFFF)), es=S3))
    out = run(case, 'params')
    need(out['bx'] == 3, f'the command tail "  ab cd  e" has {out["bx"]} words, not 3')
    # 26C9:08F3 (the bytes after 08A4 that the listing leaves as data) is ParamCount: the same tail has 3 words
    case = base_case(0x8F3, None, mem=mem, out_regs=['ax'], model=lambda st, regs, M: regs.update(ax=M.command_words(st, S3, 0)[0]))
    out = run(case, 'paramcount')
    need(out['ax'] == 3, f'ParamCount of "  ab cd  e" is {out["ax"]}, not 3')
    # 097D: a drive letter alone selects the drive and reads it back; a different one is I/O error 15 and no directory call
    mem = {}
    put(mem, S3, 0, b'\x02C:')
    put(mem, DSB, 0xA51A, w16(0))
    args = [S3, 0]
    bp = entry_bp(args)
    out = run(base_case(0x97D, None, mem=mem, args=args, script={'int21': [{}, {'regs': {'ax': 1}}]}, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.ch_dir(st, dict(regs, bp=bp), (S3, 0))), 'chdir C: wrong')
    need(int.from_bytes(out['ds_bytes'][0xA51A:0xA51C], 'little') == 0x0F and [e[1]['ah'] for e in out['events']] == [0x0E, 0x19], 'ChDir("C:") with another drive selected is not error 15')
    out = run(base_case(0x97D, None, mem=mem, args=args, script={'int21': [{}, {'regs': {'ax': 2}}]}, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.ch_dir(st, dict(regs, bp=bp), (S3, 0))), 'chdir C:')
    need(int.from_bytes(out['ds_bytes'][0xA51A:0xA51C], 'little') == 0 and [e[1]['ah'] for e in out['events']] == [0x0E, 0x19], 'ChDir("C:") with the drive selected is not a drive change only')
    put(mem, S3, 0, b'\x04C:\\X')
    out = run(base_case(0x97D, None, mem=mem, args=args, script={'int21': [{}, {'regs': {'ax': 2}}, {'carry': False, 'regs': {'ax': 0}}]}, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.ch_dir(st, dict(regs, bp=bp), (S3, 0))), 'chdir C:\\X')
    need([e[1]['ah'] for e in out['events']] == [0x0E, 0x19, 0x3B] and out['events'][-1][1]['str'] == b'C:\\X', 'ChDir("C:\\X") does not select the drive and then call function 3Bh with the path')
    # 092C: the drive letter, colon, backslash and the DOS path
    mem = {}
    put(mem, S1, 0, bytes([0xEE]) * 32)
    args = [3, S1, 0, 40]
    bp = entry_bp(args)
    out = run(base_case(0x92C, None, mem=mem, args=args, script={'int21': [{'carry': False, 'dsi': b'GAME\\SAVES'}]}, ss_window=(bp - 0x80, bp), model=lambda st, regs, M: M.get_dir(st, dict(regs, bp=bp), (3, S1, 0, 40))), 'getdir')
    need(out['seg_bytes'][0][:14] == b'\x0dC:\\GAME\\SAVES', f'GetDir(3) is not "C:\\GAME\\SAVES": {out["seg_bytes"][0][:14]!r}')
    # 09E8: a string longer than 0x7F characters is cut there
    case = zstr_case(random.Random(2))
    mem = {}
    put(mem, S3, 0, bytes([200]) + bytes([0x41]) * 200)
    put(mem, SSB, 0x8006, w16(0) + w16(S3))
    out = run(base_case(0x9E8, None, mem=mem, regs={'bp': 0x8000}, far=False, ss_window=(0x8000 - 0x80, 0x8000), model=lambda st, regs, M: M.z_string(st, 0x8000, S3, 0)), 'zstr')
    need(out['ss_bytes'][0x8000 - 0x80:0x8000] == bytes([0x41]) * 0x7F + b'\0', '09E8 does not cut a 200-character string at 0x7F and end it with a zero')
    # 08A4: ParamStr(0) is the program name behind the environment (DOS 3 and later), empty before
    mem = psp_state(random.Random(3), {})
    put(mem, S2, 0, b'PATH=C\0\0\x01\0MYGAME.EXE\0')
    put(mem, S1, 0, bytes([0xEE]) * 16)
    out = run(base_case(0x8A4, None, mem=mem, args=[S1, 0, 0], script={'int21': [{'regs': {'ax': 0x0005}}]}, model=lambda st, regs, M: M.param_str(st, regs, (S1, 0, 0))), 'paramstr 0')
    need(out['seg_bytes'][0][:11] == b'\x0aMYGAME.EXE', f'ParamStr(0) is {out["seg_bytes"][0][:12]!r}, not the program name')
    return problems


# ---- the record ------------------------------------------------------------------------------------------------------------------------------------------------------


def build_record():
    MODEL.HIT.clear()
    for kind in KINDS:
        for case in cases_of(kind, COUNT, SEED):
            run_model(case)
    return {'schema': 'runtime-26c9/2', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'26C9:{a}' for a in ROUTINES],
            'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(), 'cases': {'per kind': COUNT, 'kinds': list(KINDS), 'seed': SEED}, 'reached': dict(sorted(MODEL.HIT.items()))}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + all_problems(count=COUNT, seed=SEED) + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T507 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T507 ok: {len(ROUTINES)} routines pinned, {len(rec["cited"])} instructions cited, the call sites as recorded, {len(KINDS)} kinds of {COUNT} random cases against the machine code, the named claims, branches reached {len(rec["reached"])}')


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
