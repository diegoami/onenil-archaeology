#!/usr/bin/env python3
"""T379: the best-of-role search `0AB9:1455` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`best_oracle.py`) with what
is another routine's stubbed.""" 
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
    spec = importlib.util.spec_from_file_location(f't379_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('best_oracle')
MODEL = _load('model')
RECORD = HERE / 'best-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1455'): ('seg_0AB9_02.asm', 'ec90f74bd790423731d57540c8bcace30cd7614238167413dcc0bb414a790e9c', 100),
}
CITED = [   # (file, address, the listing's text): every instruction of 1455
    ('seg_0AB9_02.asm', '1455', 'enter 8, 0'),
    ('seg_0AB9_02.asm', '1459', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '145C', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '145E', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '1460', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '1463', 'cwde'),
    ('seg_0AB9_02.asm', '1464', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '1467', 'add di, dx'),
    ('seg_0AB9_02.asm', '1469', 'xor ax, ax'),
    ('seg_0AB9_02.asm', '146B', 'mov word ptr [di - 0x30a4], ax'),
    ('seg_0AB9_02.asm', '146F', 'cmp word ptr [bp + 4], 5'),
    ('seg_0AB9_02.asm', '1473', 'mov al, 0'),
    ('seg_0AB9_02.asm', '1475', 'jne 0x1478'),
    ('seg_0AB9_02.asm', '1477', 'inc ax'),
    ('seg_0AB9_02.asm', '1478', 'cwde'),
    ('seg_0AB9_02.asm', '1479', 'mov di, ax'),
    ('seg_0AB9_02.asm', '147B', 'mov al, byte ptr [di + 0x9f6]'),
    ('seg_0AB9_02.asm', '147F', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1481', 'inc ax'),
    ('seg_0AB9_02.asm', '1482', 'cmp ax, 0xb'),
    ('seg_0AB9_02.asm', '1485', 'jbe 0x148a'),
    ('seg_0AB9_02.asm', '1487', 'jmp 0x1535'),
    ('seg_0AB9_02.asm', '148A', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_02.asm', '148D', 'jmp 0x1492'),
    ('seg_0AB9_02.asm', '148F', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1492', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '1495', 'cwde'),
    ('seg_0AB9_02.asm', '1496', 'mov di, ax'),
    ('seg_0AB9_02.asm', '1498', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_02.asm', '149C', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '149E', 'add ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '14A1', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_02.asm', '14A4', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_02.asm', '14A8', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '14AC', 'push ds'),
    ('seg_0AB9_02.asm', '14AD', 'pop es'),
    ('seg_0AB9_02.asm', '14AE', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_02.asm', '14B1', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_02.asm', '14B4', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_02.asm', '14B8', 'call far 1B55:4F89'),
    ('seg_0AB9_02.asm', '14BD', 'or al, al'),
    ('seg_0AB9_02.asm', '14BF', 'jne 0x152c'),
    ('seg_0AB9_02.asm', '14C1', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '14C4', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '14C6', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '14C8', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '14CB', 'cwde'),
    ('seg_0AB9_02.asm', '14CC', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '14CF', 'add di, dx'),
    ('seg_0AB9_02.asm', '14D1', 'cmp word ptr [di - 0x30a4], 0'),
    ('seg_0AB9_02.asm', '14D6', 'je 0x1511'),
    ('seg_0AB9_02.asm', '14D8', 'push word ptr [bp + 6]'),
    ('seg_0AB9_02.asm', '14DB', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '14DE', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '14E0', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '14E2', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '14E5', 'cwde'),
    ('seg_0AB9_02.asm', '14E6', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '14E9', 'add di, dx'),
    ('seg_0AB9_02.asm', '14EB', 'push word ptr [di - 0x30a4]'),
    ('seg_0AB9_02.asm', '14EF', 'call 0x8973'),
    ('seg_0AB9_02.asm', '14F2', 'imul di, ax, 0x19'),
    ('seg_0AB9_02.asm', '14F5', 'add di, 0xccef'),
    ('seg_0AB9_02.asm', '14F9', 'push ds'),
    ('seg_0AB9_02.asm', '14FA', 'push di'),
    ('seg_0AB9_02.asm', '14FB', 'push cs'),
    ('seg_0AB9_02.asm', '14FC', 'call 0x1ae2'),
    ('seg_0AB9_02.asm', '14FF', 'push ax'),
    ('seg_0AB9_02.asm', '1500', 'push word ptr [bp + 6]'),
    ('seg_0AB9_02.asm', '1503', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '1506', 'push es'),
    ('seg_0AB9_02.asm', '1507', 'push di'),
    ('seg_0AB9_02.asm', '1508', 'push cs'),
    ('seg_0AB9_02.asm', '1509', 'call 0x1ae2'),
    ('seg_0AB9_02.asm', '150C', 'pop dx'),
    ('seg_0AB9_02.asm', '150D', 'cmp ax, dx'),
    ('seg_0AB9_02.asm', '150F', 'jbe 0x152c'),
    ('seg_0AB9_02.asm', '1511', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '1514', 'mov cx, word ptr es:[di + 0xe]'),
    ('seg_0AB9_02.asm', '1518', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '151B', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '151D', 'mov dx, ax'),
    ('seg_0AB9_02.asm', '151F', 'mov al, byte ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '1522', 'cwde'),
    ('seg_0AB9_02.asm', '1523', 'imul di, ax, 0xa'),
    ('seg_0AB9_02.asm', '1526', 'add di, dx'),
    ('seg_0AB9_02.asm', '1528', 'mov word ptr [di - 0x30a4], cx'),
    ('seg_0AB9_02.asm', '152C', 'cmp word ptr [bp - 2], 0xb'),
    ('seg_0AB9_02.asm', '1530', 'je 0x1535'),
    ('seg_0AB9_02.asm', '1532', 'jmp 0x148f'),
    ('seg_0AB9_02.asm', '1535', 'leave'),
    ('seg_0AB9_02.asm', '1536', 'ret 6'),
]


def read_listing(name):
    return (CODE / name).read_text()


def routine_lines(text, address):
    lines = text.splitlines()
    heads = [i for i, line in enumerate(lines) if line.startswith('; ---- routine')]
    for k, i in enumerate(heads):
        if re.match(rf'; ---- routine \w+:{address}\b', lines[i]):
            end = heads[k + 1] if k + 1 < len(heads) else len(lines)
            return [line for line in lines[i + 1:end] if line.strip()]
    return None


def listing_problems(pins=None, cited=None, read=read_listing):
    """The listing's problems: a routine whose lines changed, a cited instruction whose text changed."""
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip()
                 for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


CALL_SITES = {
    '1455': ('call 0x(?:1455|11455|ffff1455)\\b', [('seg_0AB9_02.asm', '15B3'), ('seg_0AB9_09.asm', '594F'), ('seg_0AB9_18.asm', 'B71E'), ('seg_0AB9_18.asm', 'B7F7'), ('seg_0AB9_18.asm', 'BA46')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_0AB9_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems



FUZZ = [(1, 600)]
DATA = ORACLE.data()
MASK = (0xD7BA, 0xD7D6)            # the segment's record pointers, which the oracle writes
ENTRY = 0xCCEF


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    ds = {0xD56: bytes([rng.choice([0, 0, 3]), rng.choice([11, 8, 0])]), 0x9F6: bytes([rng.choice([0, 3, 10, 11, 12, 20]), rng.choice([0, 5, 10, 11, 12])]),
          0xCF5C: bytes(rng.randrange(256) for _ in range(40))}
    for k in range(1, 40):
        entry = bytearray(rng.randrange(256) for _ in range(0x19))
        entry[0xE:0x10] = (rng.randrange(1, 60) | rng.choice([0, 0, 0x100])).to_bytes(2, 'little')
        ds[ENTRY + 0x19 * k] = bytes(entry)
    state = {'p8': {}, 'p15': {}, 'clubs': {}, 'game': bytes(0x40), 'ds': ds}
    args = {'role': rng.choice([0, 1, 2, 3, 4, 5, 6]), 'number': rng.randrange(0, 40), 'side': rng.randrange(2)}
    values = {'avail': [rng.choice([0, 0, 0, 1, 0x100]) for _ in range(12)], 'entry': [rng.choice([1, 5, 12, 22, 40]) for _ in range(12)],
              'rate': [rng.choice([0, 1, 5, 100, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(24)]}
    return state, args, values


def run_machine(state, args, values):
    return ORACLE.best_of_role(args['role'], args['number'], args['side'], state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, model=MODEL):
    return model.best_of_role(image(state), args['role'], args['number'], args['side'], {k: list(x) for k, x in values.items()})


def machine_events(events):
    out = []
    for name, w in events:
        if name == 'rate':
            out.append((name, (w[2], w[0])))              # 1AE2(number, far entry): the number is the first word pushed
        else:
            out.append((name, (w[0],)))
    return out


def problems_of(state, args, values, model=MODEL, label=''):
    out = run_machine(state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem = run_model(state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    if machine_events(out['events']) != events:
        problems.append(f'{label}: events {machine_events(out["events"])} != model {events}')
    lo, hi = MASK
    bad = [at for at in range(0x10000) if not lo <= at < hi and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        problems += problems_of(state, args, values, model, f'case {n}')
    return problems


def named(**kw):
    """A hand-made state: the side 0 entries `1 .. 11` hold the players 1 .. 11; the start is `DS:09F6[role == 5] + 1` = 1."""
    state, args, values = case(random.Random(1))
    ds = state['ds']
    ds[0xD56] = bytes([0, 11])
    ds[0x9F6] = bytes([0, 0])
    ds[0xCF5C] = bytes([9] * 40)
    for k in range(1, 40):
        ds[ENTRY + 0x19 * k] = bytes(0xE) + k.to_bytes(2, 'little') + bytes(9)
    args.update(role=kw.get('role', 2), number=7, side=0)
    values['avail'] = [kw.get('avail', 0)] * 12
    values['entry'] = [1] * 12
    values['rate'] = kw.get('rate', [1, 2] * 12)
    return state, args, values


CLAIMS = [      # (name, the arguments of `named`, the events' names)
    ('the first available player is cached without asking a rating', {'avail': 0, 'rate': [1, 2] * 12}, ['avail'] + ['avail', 'entry', 'rate', 'rate'] * 10),
    ('no available player leaves the cache empty', {'avail': 1}, ['avail'] * 11),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, names in CLAIMS:
        state, args, values = named(**kw)
        out = run_machine(state, args, values)
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events = run_model(state, args, values, model)[0]
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += problems_of(state, args, values, model, name)
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    hist = {'nothing to do': 0, 'cached': 0, 'empty': 0}
    for state, args, values in cases:
        events, mem = run_model(state, args, values)
        cell = 0xCF5C + 10 * args['side'] + 2 * args['role']
        key = 'nothing to do' if not events else 'cached' if mem[cell:cell + 2] != bytes(2) else 'empty'
        hist[key] += 1
    return {'schema': 'best/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'outcomes': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T379 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T379 ok: {len(PINS)} routine pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code (outcomes {rec["outcomes"]}), {len(CLAIMS)} named claims, the record')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    a = p.parse_args()
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
