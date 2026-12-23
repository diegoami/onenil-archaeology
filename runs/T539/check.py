#!/usr/bin/env python3
"""T539: the squad browser's drawing `0AB9:AC87` and the wrapper `232A:0085`, run as machine code against plain models (F534)."""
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
    spec = importlib.util.spec_from_file_location(f't539_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'draw-r0001.json'
ROUTINES = ['0AB9:AC87', '232A:0085']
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


def far(seg, off):
    return W16(off) + W16(seg)


def rbytes(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def random_block(rng):
    """a well-formed stored screen inside a 4000-byte buffer: runs never pass the end of a row"""
    width = rng.randrange(1, 31)
    rows = rng.randrange(1, 8)
    row = rng.randrange(0, 25 - rows + 1)
    start = row * 80 + rng.randrange(0, 81 - width) + 1
    out = bytearray(W16(start)) + bytes([rows, width])
    for _ in range(rows):
        left = width
        while left:
            k = rng.random()
            if k < 0.15:
                out += bytes([0xFF, rng.randrange(256)])
            elif k < 0.4:
                n = rng.randrange(0, left + 1)
                out += bytes([0, n])
                left -= n
            else:
                out.append(rng.randrange(1, 255))
                left -= 1
    return bytes(out)


def base(routine, args=(), mem=None, near=False, model=None):
    return {'routine': routine, 'args': list(args), 'mem': dict(mem or {}), 'near': near, 'model': model}


def screens(rng, target_at):
    off = rng.randrange(0, 0x4000) & ~1
    seg = rng.choice([S1, S2])
    return seg, off, {DS * 16 + target_at: far(seg, off), seg * 16 + off: rbytes(rng, 4000)}


def title_case(rng):
    seg, off, mem = screens(rng, MODEL.SCREEN_DD58)
    if rng.random() < 0.9:
        mem[DS * 16 + MODEL.BLOCK_TITLE] = random_block(rng)
    return base('232A:0085', mem=mem, model=MODEL.title_screen)


def draw_case(rng):
    seg, off, mem = screens(rng, MODEL.SCREEN_DD5C)
    for at in (MODEL.HINT, MODEL.TRANSFER, MODEL.VIEW, MODEL.EXTRA):
        if rng.random() < 0.6:
            mem[DS * 16 + at] = random_block(rng)
    slot = rng.choice([1, 11, 12, 14, 15, 20, rng.randrange(1, 21), rng.randrange(256)])
    mode = rng.choice([0, 1, 2, 2, 3, 0xFF, rng.randrange(256)]) | rng.choice([0, 0xAB00])
    lo = rng.randrange(0, 0x8000)
    mem[DS * 16 + 0x037E] = bytes([slot])
    mem[S3 * 16 + lo] = rbytes(rng, 0x400)
    return base('0AB9:AC87', [S3, lo, mode], mem, model=lambda st: MODEL.draw(st, (S3, lo), mode))


KINDS = {'title': title_case, 'draw': draw_case}
LEFT = {}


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
    if case['routine'] == '232A:0085':
        model.title_screen(st)
    else:
        a = case['args']
        model.draw(st, (a[0], a[1]), a[2])
    return st, None


def compare(label, out, case, model=MODEL):
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        st, _ = run_model(case, model)
    except Exception as e:
        return [f'{label}: the model failed: {e!r}']
    problems = []
    if out['events'] != st.events:
        problems.append(f'{label}: the events are {out["events"]}, the model says {st.events}')
    if out['sp'] != 0xF000:
        problems.append(f'{label}: SP ends at {out["sp"]:04X}, not F000')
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

    def draw(slot, mode, blocks, label):
        mem = {DS * 16 + MODEL.SCREEN_DD5C: far(S1, 0x100), DS * 16 + 0x037E: bytes([slot]), S3 * 16 + 0x200: bytes(range(64))}
        for at, raw in blocks.items():
            mem[DS * 16 + at] = raw
        return run(base('0AB9:AC87', [S3, 0x200, mode], mem, model=lambda st: MODEL.draw(st, (S3, 0x200), mode)), label)

    def mark(cell, ch):
        return W16(cell) + bytes([1, 1, ch])
    blocks = {MODEL.HINT: mark(1, 0x41), MODEL.TRANSFER: mark(2, 0x42), MODEL.VIEW: mark(3, 0x43), MODEL.EXTRA: mark(4, 0x44)}
    for mode, drawn in ((0, (1, 2)), (1, (1, 3)), (2, (1, 2, 4)), (3, (1,))):
        out = draw(1, mode, blocks, f'mode {mode}')
        screen = out.get('seg_bytes', [bytes(0x10000)])[0][0x100:0x100 + 8]
        need([c + 1 for c in range(4) if screen[2 * c]] == list(drawn), f'mode {mode} draws the blocks {[c + 1 for c in range(4) if screen[2 * c]]}, not {list(drawn)}')
    for slot, row in ((1, 2), (11, 12), (12, 14), (14, 16), (15, 18), (20, 23)):
        out = draw(slot, 0, {}, f'slot {slot}')
        need(out.get('events', [])[-1:] == [('bar', (0x0E, 0x3B, row))], f'slot {slot} does not put the bar on the row {row}')
        need(out.get('events', [])[1:2] == [('panel', ((2 * slot - 2) | (2 * slot - 1) << 8,))], f'slot {slot}: the panel is not given the word at list offset 2 slot - 2')
    # a stored screen: the 1-based start, rows 160 bytes apart, an attribute change and a repeat of the last cell
    block = W16(82) + bytes([2, 4, 0xFF, 0x1E, 0x41, 0, 3, 0x42, 0, 0, 0xFF, 0x2F, 0x43, 0x44, 0x45])
    out = run(base('232A:0085', mem={DS * 16 + MODEL.SCREEN_DD58: far(S2, 0), DS * 16 + MODEL.BLOCK_TITLE: block}, model=model.title_screen), 'a stored screen')
    got = out.get('seg_bytes', [bytes(0x10000)] * 2)[1]
    cells = lambda at: [int.from_bytes(got[at + 2 * i:at + 2 * i + 2], 'little') for i in range(4)]
    need(cells(162) == [0x1E41] * 4 and cells(322) == [0x1E42, 0x2F43, 0x2F44, 0x2F45], f'the stored screen is {cells(162)}, {cells(322)}')
    # an attribute change just before a repeat is lost: the repeat makes the last cell's attribute current again
    block = W16(1) + bytes([1, 4, 0xFF, 0x1E, 0x41, 0xFF, 0x2F, 0, 2, 0x42])
    out = run(base('232A:0085', mem={DS * 16 + MODEL.SCREEN_DD58: far(S2, 0), DS * 16 + MODEL.BLOCK_TITLE: block}, model=model.title_screen), 'an attribute before a repeat')
    got = out.get('seg_bytes', [bytes(0x10000)] * 2)[1]
    need([int.from_bytes(got[2 * i:2 * i + 2], 'little') for i in range(4)] == [0x1E41] * 3 + [0x1E42], 'the attribute change before a repeat is kept')
    return problems


def record_now():
    return {'schema': 'draw-routines/1', 'routines': ROUTINES, 'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(),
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
    print(f'T539: {len(problems)} problem(s)')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
