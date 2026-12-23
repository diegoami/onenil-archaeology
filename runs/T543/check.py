#!/usr/bin/env python3
"""T543: library leftovers `24BC:0098`, `0FD6`, `26C9:0000`, `1999`, run as machine code against plain models (F538)."""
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
    spec = importlib.util.spec_from_file_location(f't543_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'library-r0001.json'
ROUTINES = ['24BC:0098', '24BC:0FD6', '26C9:0000', '26C9:1999']
COUNT = 150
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
ENTRY_SP = 0xF000 - 4                  # the stack pointer at the entry of `26C9:0000` (the far return address pushed)
LOCAL_OFF = 0xF000 - 8 - 2 - 2 - 0x51  # the offset of `0FD6`'s local copy of the characters: 8 bytes of arguments, the return and BP, then bp - 0x51


def rbytes(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def length(rng):
    return rng.choice([0, 1, 2, 3, 79, 80, 81, 254, 255, rng.randrange(256), rng.randrange(20)])


def pstr(rng, n):
    return bytes([n]) + rbytes(rng, n)


def base(routine, args=(), mem=None, near=False, model=None, regs=None):
    return {'routine': routine, 'args': list(args), 'mem': dict(mem or {}), 'near': near, 'model': model, 'regs': dict(regs or {})}


def pad_case(rng):
    do, so = rng.randrange(0, 0x8000), rng.randrange(0, 0x8000)
    src = pstr(rng, length(rng))
    width = length(rng) | rng.choice([0, 0xAB00])
    mem = {S1 * 16 + do: rbytes(rng, 300), S3 * 16 + so: src}
    return base('24BC:0098', [S1, do, S3, so, width], mem, model=lambda st: MODEL.pad(st, (S1, do), (S3, so), width))


def zero_case(rng):
    do = rng.choice([rng.randrange(0, 0x8000), rng.randrange(LOCAL_OFF - 3, LOCAL_OFF + 4), rng.randrange(0xF000, 0xFF00)])
    so = rng.randrange(0, 0x8000)
    mem = {S1 * 16 + do: rbytes(rng, 90), S3 * 16 + so: pstr(rng, length(rng))}
    return base('24BC:0FD6', [S3, so, S1, do], mem, near=True, model=lambda st: MODEL.zero_ended(st, (S1, do), (S3, so), LOCAL_OFF))


def clear_mem(rng):
    noise = rbytes(rng, 0x200)
    return {DS * 16 + at: noise for at in (0xA520, 0xB000, 0xFB00, 0xFB60)}


def clear_case(rng):
    return base('26C9:1999', mem=clear_mem(rng), near=True, model=MODEL.clear_variables)


def entry_case(rng):
    psp = rng.choice([S1, S2])
    mem = clear_mem(rng)
    mem[DS * 16 + 0xA4E2] = W16(rng.randrange(0x10000))
    mem[psp * 16 + 2] = W16(rng.randrange(0x10000))
    return base('26C9:0000', mem=mem, regs={'es': psp}, model=lambda st: MODEL.entry(st, psp, 0x9000, ENTRY_SP))


KINDS = {'pad': pad_case, 'zero': zero_case, 'clear': clear_case, 'entry': entry_case}
LEFT = {'24BC:0098': 4}


def cases_of(kind, count, seed=0):
    return [KINDS[kind](random.Random(seed * 100003 + n)) for n in range(count)]


def run_machine(case):
    seg, off = (int(x, 16) for x in case['routine'].split(':'))
    return ORACLE.call(seg=seg, off=off, near=case['near'], args=case['args'], regs=case['regs'], mem=case['mem'])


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
    r, a = case['routine'], case['args']
    if r == '24BC:0098':
        result = model.pad(st, (a[0], a[1]), (a[2], a[3]), a[4])
    elif r == '24BC:0FD6':
        result = model.zero_ended(st, (a[2], a[3]), (a[0], a[1]), LOCAL_OFF)
    elif r == '26C9:1999':
        result = model.clear_variables(st)
    else:
        result = model.entry(st, case['regs']['es'], 0x9000, ENTRY_SP)
    return st, result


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
    if result and out['df'] != result['df']:
        problems.append(f'{label}: DF is {out["df"]}, the model says {result["df"]}')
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


def probe_problems(model=MODEL, cases=None):
    """the mutation probe's comparison: 20 cases a kind (clearing the variables is slow in the model)"""
    return all_problems(model, count=20, first=True)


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
    """{routine: number of direct calls in the whole listing}"""
    sites = {r: 0 for r in ROUTINES}
    for path in sorted(CODE.glob('seg_*.asm')):
        for line in path.read_text().splitlines():
            m = OPERAND.match(line)
            if not m:
                continue
            ins = m.group(2).strip()
            for r in ROUTINES:
                seg, off = r.split(':')
                near = re.fullmatch(r'call 0x([0-9a-f]+)', ins)
                if re.search(rf'\bcall far {r}\b', ins) or (near and path.name.startswith(f'seg_{seg}_') and int(near.group(1), 16) & 0xFFFF == int(off, 16)):
                    sites[r] += 1
    return sites


def listing_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    problems = []
    now = pins_now()
    for r, v in record['pins'].items():
        if now.get(r) != v:
            problems.append(f'{r} changed in the listing')
    if cited_now() != record['cited']:
        problems.append('a cited instruction changed')
    if call_sites() != record['call_sites']:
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

    def pad(src, width, label):
        mem = {S1 * 16 + 0x100: bytes([0xEE] * 300), S3 * 16 + 0x200: src}
        out = run(base('24BC:0098', [S1, 0x100, S3, 0x200, width], mem, model=lambda st: model.pad(st, (S1, 0x100), (S3, 0x200), width)), label)
        return out.get('seg_bytes', [bytes(0x10000)])[0][0x100:0x100 + 300]
    got = pad(b'\x03ab' + b'c', 5, 'pad 5')
    need(got[:7] == b'\x05abc  \xee', 'abc to width 5 is not abc and two spaces')
    got = pad(b'\x05abcde', 3, 'cut 3')
    need(got[:5] == b'\x03abc\xee', 'abcde to width 3 is not abc')
    got = pad(bytes([100]) + bytes(range(1, 101)), 100, 'a hundred')
    need(got[:101] == bytes([100]) + bytes(range(1, 101)), 'a source over 80 characters is cut')

    def zero(src, do, label):
        mem = {S1 * 16 + do: bytes([0xEE] * 100), S3 * 16 + 0x200: src}
        out = run(base('24BC:0FD6', [S3, 0x200, S1, do], mem, near=True, model=lambda st: model.zero_ended(st, (S1, do), (S3, 0x200), LOCAL_OFF)), label)
        return out, out.get('seg_bytes', [bytes(0x10000)])[0][do:do + 100]
    out, got = zero(b'\x04name', 0x100, 'name')
    need(got[:6] == b'name\x00\xee' and out.get('df') == 0, 'a string is not ended with a zero, or the direction flag is set')
    out, got = zero(bytes([100]) + b'x' * 100, 0xF100, 'a long one above the local')
    need(got[:82] == b'x' * 80 + b'\x00\xee' and out.get('df') == 1, 'a long string is not cut at 80, or the direction flag is not left set')
    for do, df in ((LOCAL_OFF - 1, 0), (LOCAL_OFF, 1)):
        out, _ = zero(b'\x02hi', do, f'at {do:04X}')
        need(out.get('df') == df, f'the direction flag for a destination at {do:04X} is {out.get("df")}')
    # 1999 and the entry
    rng = random.Random(7)
    mem = clear_mem(rng)
    mem[DS * 16 + 0xFB70] = bytes([0x11] * 8)
    out = run(base('26C9:1999', mem=mem, near=True, model=model.clear_variables), 'clear')
    ds = out.get('ds_bytes', bytes(0x10000))
    need(ds[0xA530:0xFB74] == bytes(0xFB74 - 0xA530) and ds[0xFB74:0xFB78] == bytes([0x11] * 4), '1999 does not clear A530 up to FB74 only')
    mem = {DS * 16 + 0xA4E2: W16(0x0100), S1 * 16 + 2: W16(0xA000)}
    out = run(base('26C9:0000', mem=mem, regs={'es': S1}, model=lambda st: model.entry(st, S1, 0x9000, ENTRY_SP)), 'entry')
    ds = out.get('ds_bytes', bytes(0x10000))
    word = lambda at: ds[at] | ds[at + 1] << 8
    top = ((ENTRY_SP + 0x13) >> 4) + 0x9000
    need((word(0xA4E8), word(0xA4EA), word(0xA4EC), word(0xA502), word(0xA4FE), word(0xA516)) == (top, top, top + 0x100, top + 0x100, 0xA000, S1), 'the entry does not set the stack top and the PSP words')
    need((word(0xFB26), word(0xFB28), word(0xFB26 + 18 * 4)) == (0x200, 0x1000, 0x275), 'the nineteen old vectors are not at FB26')
    need([e for e in out.get('events', []) if e[0] == 'int25'] == [('int25', (0, 0x26C9, 0x10C)), ('int25', (0x23, 0x26C9, 0x113)), ('int25', (0x24, 0x26C9, 0xDB)), ('int25', (0x3F, 0x26C9, 0x104))],
         'the four handlers are not installed')
    return problems


def record_now():
    return {'schema': 'library-leftovers/1', 'routines': ROUTINES, 'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(),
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
    print(f'T543: {len(problems)} problem(s)')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
