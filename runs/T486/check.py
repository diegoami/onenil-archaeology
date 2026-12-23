#!/usr/bin/env python3
"""T486: seven start-up, sort and card routines run as machine code against plain models (F481)."""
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
    spec = importlib.util.spec_from_file_location(f't486_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
CODE = ROOT / 'static/1-0-exe/code'
RECORD = HERE / 'routines-r0001.json'
ROUTINES = ['1B55:74AF', '1B55:7541', '1B55:7688', '1998:0008', '1998:12BE', '2316:0000', '2317:0000']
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

S1, S2, S3, DS, SS = MODEL.S1, MODEL.S2, MODEL.S3, MODEL.DS, MODEL.SS
W16 = lambda v: (v & 0xFFFF).to_bytes(2, 'little')
FRAME = 0x8000                          # the parent frame's BP in the sorts


def far(seg, off):
    return W16(off) + W16(seg)


def rbytes(rng, n):
    return bytes(rng.randrange(256) for _ in range(n))


def base(routine, args=(), mem=None, near=False, model=None, regs=None):
    return {'routine': routine, 'args': list(args), 'mem': dict(mem or {}), 'near': near, 'model': model, 'regs': dict(regs or {})}


def qualify_case(rng):
    clubs = bytearray(rbytes(rng, 62 * 256 + 62))
    for c in range(1, 257):
        clubs[62 * (c - 1) + 0x38] = rng.choice([rng.randrange(0, 12), 6, 7, 8, 9, 0x80 + rng.randrange(128)])
    listing = bytearray(rbytes(rng, 0x800))
    for k in range(1, 201):
        listing[k] = rng.randrange(1, 200)
    club = lambda: rng.randrange(1, 200)
    c1, c3, c6, c7 = club(), club(), club(), club()
    if rng.random() < 0.6:
        clubs[62 * (c3 - 1) + 0x38] = 6 if rng.random() < 0.5 else clubs[62 * (c3 - 1) + 0x38]
    record = bytearray(rbytes(rng, 0x20))
    record[3], record[1] = c3, c1
    record[2], record[0] = rng.randrange(1, 200), rng.randrange(1, 200)
    mem = {DS * 16 + 0xD7C2: far(S1, 0x100), S1 * 16 + 0x100: bytes(clubs), DS * 16 + 0xDCBC: far(S2, 0x40), S2 * 16 + 0x40: bytes(record),
           DS * 16 + 0xD7D5: bytes(listing[:0x100]), DS * 16 + 0xD7E6: bytes([rng.choice([c1, c3, club()]), c7])}
    # every club of the list past index 18 is below the value in some cases: the search always finds one before the end of the list
    clubs2 = bytearray(mem[S1 * 16 + 0x100])
    clubs2[62 * (listing[199] - 1) + 0x38] = 11
    for k in range(18, 40):
        if rng.random() < 0.6:
            clubs2[62 * (listing[k] - 1) + 0x38] = rng.randrange(0, 9)
    for k in range(40, 60):
        clubs2[62 * (listing[k] - 1) + 0x38] = 11
    mem[S1 * 16 + 0x100] = bytes(clubs2)
    return base('1B55:74AF', mem=mem, model=MODEL.qualify)


def sort_case(rng, routine, fn):
    n = rng.choice([1, 2, 3, 11, 11, 11, 20])
    lo, hi = 1, max(1, n)
    if rng.random() < 0.3 and n > 3:
        lo = rng.randrange(1, n // 2 + 1)
    players = bytearray(rbytes(rng, 0x4000))
    spread = rng.choice([2, 4, 40, 256])
    words = []
    for _ in range(20):
        p = rng.randrange(1, 0x400)
        players[p * 8 + 6] = rng.randrange(spread)
        words.append(p)
    mem = {DS * 16 + 0xD7BA: far(S1, 0x20), S1 * 16 + 0x20: bytes(players), S2 * 16 + 0x60: b''.join(W16(w) for w in words),
           SS * 16 + FRAME + 8: far(S2, 0x60), SS * 16 + FRAME - 12: rbytes(rng, 20)}
    return base(routine, [lo, hi, FRAME], mem, near=True, model=lambda st: fn(st, FRAME, lo, hi))


def quick_case(rng):
    return sort_case(rng, '1B55:7541', MODEL.quicksort)


def bubble_case(rng):
    return sort_case(rng, '1B55:7688', MODEL.bubble)


def tick_case(rng):
    off = rng.randrange(0, 0x1000)
    value = rng.choice([0, 1, 2, 0x10000, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, rng.randrange(1 << 32), rng.randrange(1, 100)])
    flags = rng.randrange(0x10000) & 0x0CD5
    regs = {r: rng.randrange(0x10000) for r in ('ax', 'bx', 'cx', 'dx')}
    mem = {DS * 16 + 0xD088: W16(rng.choice([0, 1, 2, rng.randrange(0x10000)])), DS * 16 + 0x0D5A: W16(rng.choice([1, 63, 64, 64, 65, rng.randrange(0x10000)])),
           DS * 16 + 0xDE26: far(S3, off), S3 * 16 + off: value.to_bytes(4, 'little')}
    return base('1998:0000', [flags], mem, model=MODEL.tick, regs=regs)


def card_case(rng):
    player = rng.randrange(0, 0x400)
    table = rbytes(rng, 0x4000)
    mem = {DS * 16 + 0xD7BE: far(S1, 0x30), S1 * 16 + 0x30: table}
    return base('1998:12BE', [player], mem, model=lambda st: MODEL.cards(st, player))


def empty_case(rng):
    return base('2316:0000', model=MODEL.empty)


def alloc_case(rng):
    return base('2317:0000', model=MODEL.allocate)


KINDS = {'qualify': qualify_case, 'quick': quick_case, 'bubble': bubble_case, 'tick': tick_case, 'card': card_case, 'empty': empty_case, 'alloc': alloc_case}
FN = {'1B55:74AF': 'qualify', '1B55:7541': 'quicksort', '1B55:7688': 'bubble', '1998:0000': 'tick', '1998:12BE': 'cards', '2316:0000': 'empty', '2317:0000': 'allocate'}


def cases_of(kind, count, seed=0):
    return [KINDS[kind](random.Random(seed * 100003 + n)) for n in range(count)]


def run_machine(case):
    seg, off = (int(x, 16) for x in case['routine'].split(':'))
    return ORACLE.call(seg=seg, off=off, near=case['near'], args=case['args'], regs=case['regs'], mem=case['mem'])


def initial_mem(case):
    mem = {DS: bytearray(ORACLE.data()), S1: bytearray(0x10000), S2: bytearray(0x10000), S3: bytearray(0x10000), SS: bytearray(0x10000)}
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
    fn = getattr(model, FN[r])
    if r in ('1B55:7541', '1B55:7688'):
        fn(st, a[2], a[0], a[1])
    elif r == '1998:12BE':
        fn(st, a[0])
    else:
        fn(st)
    return st, None


WINDOW = (FRAME - 16, FRAME + 16)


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
    want_sp = 0xF000 - (0)
    if out['sp'] != want_sp:
        problems.append(f'{label}: SP ends at {out["sp"]:04X}, not {want_sp:04X}')
    for reg, v in case['regs'].items():
        if out[reg] != v:
            problems.append(f'{label}: {reg} is {out[reg]:04X} after the interrupt, not {v:04X}')
    got = [out['ds_bytes']] + out['seg_bytes']
    for name, mine, have in zip(('DS', 'S1', 'S2', 'S3'), (st.mem[DS], st.mem[S1], st.mem[S2], st.mem[S3]), got):
        if have != bytes(mine):
            a = next(i for i in range(0x10000) if have[i] != mine[i])
            problems.append(f'{label}: {name} byte {a:04X} is {have[a]:02x}, the model says {mine[a]:02x}')
    lo, hi = WINDOW
    if out['ss_bytes'][lo:hi] != bytes(st.mem[SS][lo:hi]):
        problems.append(f'{label}: the parent frame differs: {out["ss_bytes"][lo:hi].hex()} and {bytes(st.mem[SS][lo:hi]).hex()}')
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
    """the mutation probe's comparison: 40 cases a kind"""
    return all_problems(model, count=40, first=True)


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

    # 74AF: the three branches
    clubs = bytearray(62 * 256)
    listing = bytearray(range(0, 256))
    record = bytes([20, 10, 30, 40])
    for c in range(1, 200):
        clubs[62 * (c - 1) + 0x38] = 12
    clubs[62 * 39 + 0x38] = 6          # club 40 (the record's byte 3) is level 6: club 30 (byte 2) is capped at 7
    clubs[62 * 9 + 0x38] = 9           # club 10 (byte 1) is level 9: no second step
    clubs[62 * 19 + 0x38] = 2
    mem = {DS * 16 + 0xD7C2: far(S1, 0), S1 * 16: bytes(clubs), DS * 16 + 0xDCBC: far(S2, 0), S2 * 16: record, DS * 16 + 0xD7D5: bytes(listing), DS * 16 + 0xD7E6: bytes([0, 40])}
    out = run(base('1B55:74AF', mem=mem, model=model.qualify), 'qualify')
    got = out.get('seg_bytes', [bytes(0x10000)])[0]
    lv = lambda c: got[62 * (c - 1) + 0x38]
    need((lv(30), lv(20), lv(10), lv(40), lv(19)) == (7, 2, 9, 6, 8), f'74AF gives levels {(lv(30), lv(20), lv(10), lv(40), lv(19))}')      # index 18 of the list is DS:D7E7 itself: club 40, then club 19
    # the second branch: club 10 below 8 caps club 20 at 8
    clubs2 = bytearray(clubs)
    clubs2[62 * 39 + 0x38], clubs2[62 * 9 + 0x38], clubs2[62 * 19 + 0x38] = 5, 7, 11
    clubs2[62 * (40 - 1) + 0x38] = 9
    mem[S1 * 16] = bytes(clubs2)
    mem[DS * 16 + 0xD7E6] = bytes([0, 50])
    clubs2[62 * 49 + 0x38] = 9          # club 50 is D7E7: above 8, no third step
    mem[S1 * 16] = bytes(clubs2)
    out = run(base('1B55:74AF', mem=mem, model=model.qualify), 'qualify second')
    got = out.get('seg_bytes', [bytes(0x10000)])[0]
    need((got[62 * 19 + 0x38], got[62 * 29 + 0x38], got[62 * 17 + 0x38]) == (8, 12, 12), 'the second branch does not cap club 20 at 8 or does another step')
    # the sorts: descending keys 1..11 come out ascending, saved bytes follow
    players = bytearray(0x1000)
    for k in range(1, 12):
        players[k * 8 + 6] = 12 - k
    for routine, fn in (('1B55:7541', model.quicksort), ('1B55:7688', model.bubble)):
        mem = {DS * 16 + 0xD7BA: far(S1, 0), S1 * 16: bytes(players), S2 * 16: b''.join(W16(k) for k in range(1, 12)), SS * 16 + FRAME + 8: far(S2, 0), SS * 16 + FRAME - 12: bytes(range(1, 12))}
        out = run(base(routine, [1, 11, FRAME], mem, near=True, model=lambda st, fn=fn: fn(st, FRAME, 1, 11)), routine)
        got = out.get('seg_bytes', [bytes(0x10000)] * 2)[1]
        need([got[2 * i] for i in range(11)] == list(range(11, 0, -1)) and out.get('ss_bytes', bytes(0x10000))[FRAME - 12:FRAME - 1] == bytes(range(11, 0, -1)), f'{routine} does not sort ascending with the saved bytes')
    # the bubble sort is stable: equal keys keep their order
    players = bytearray(0x1000)
    for k, v in zip(range(1, 5), (5, 3, 5, 3)):
        players[k * 8 + 6] = v
    mem = {DS * 16 + 0xD7BA: far(S1, 0), S1 * 16: bytes(players), S2 * 16: b''.join(W16(k) for k in range(1, 5)), SS * 16 + FRAME + 8: far(S2, 0)}
    out = run(base('1B55:7688', [1, 4, FRAME], mem, near=True, model=lambda st: model.bubble(st, FRAME, 1, 4)), 'stable')
    got = out.get('seg_bytes', [bytes(0x10000)] * 2)[1]
    need([got[2 * i] for i in range(4)] == [2, 4, 1, 3], 'the bubble sort is not stable')
    # the timer: 64 ticks count the dword down 63 times
    st = model.State(initial_mem(base('1998:0000', [2], {DS * 16 + 0xDE26: far(S3, 0), S3 * 16: (100).to_bytes(4, 'little'), DS * 16 + 0x0D5A: W16(1), DS * 16 + 0xD088: W16(5)})))
    for _ in range(64):
        model.tick(st)
    need((st.rd16(S3, 0), st.rd16(DS, 0x0D5A), st.rd16(DS, 0xD088)) == (100 - 63, 1, 0), '64 ticks do not count the dword down 63 times')
    # the cards
    for flags, want in ((0xFF, 0xC5), (0x10, 0x08), (0x18, 0x80), (0x20, 0x80), (0x82, 0x00)):
        mem = {DS * 16 + 0xD7BE: far(S1, 0), S1 * 16 + 15 + 11: bytes([flags])}
        out = run(base('1998:12BE', [1], mem, model=lambda st: model.cards(st, 1)), f'cards {flags:02X}')
        got = out.get('seg_bytes', [bytes(0x10000)])[0][26]
        need(got == want, f'the card step turns flags {flags:02X} into {got:02X}, not {want:02X}')
    out = run(base('2317:0000', model=model.allocate), 'alloc')
    need(len(out.get('events', [])) == 22 and sum(e[1][0] for e in out.get('events', [])) == sum(s for _a, s in model.ALLOCATIONS), '2317:0000 does not make 22 allocations')
    return problems


def record_now():
    return {'schema': 'startup-sort-routines/1', 'routines': ROUTINES, 'pins': pins_now(), 'cited': cited_now(), 'call_sites': call_sites(),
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
    print(f'T486: {len(problems)} problem(s)')
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    main()
