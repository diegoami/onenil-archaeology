#!/usr/bin/env python3
"""T371: three small routines of the watched engine, `0AB9:1E14` (a wrapper of `0F94`), `1000` (the placement of the frame bytes named by a table) and `13B8` (the best available player of a side): the listing
they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn (`small_oracle.py`) with what is another routine's stubbed.""" 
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
    spec = importlib.util.spec_from_file_location(f't371_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('small_oracle')
MODEL = _load('model')
RECORD = HERE / 'small-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '1E14'): ('seg_0AB9_03.asm', '54241ffa7e80dfd3191dbe87cf2652ff439a0bca3e65650feee6839271ad3142', 11),
    ('0AB9', '1000'): ('seg_0AB9_02.asm', 'cca2d7a69575b0a579ef904bc096ed33875802c481bdf82de12aacbdde6fc840', 72),
    ('0AB9', '13B8'): ('seg_0AB9_02.asm', '65d39567b6475c814aa4d668005cbf0de892b18f351f3239bf9afd09918f8bfa', 60),
}
CITED = [   # (file, address, the listing's text): every instruction of 1E14, 1000 and 13B8
    ('seg_0AB9_03.asm', '1E14', 'push bp'),
    ('seg_0AB9_03.asm', '1E15', 'mov bp, sp'),
    ('seg_0AB9_03.asm', '1E17', 'push 1'),
    ('seg_0AB9_03.asm', '1E19', 'push 0'),
    ('seg_0AB9_03.asm', '1E1B', 'push 0'),
    ('seg_0AB9_03.asm', '1E1D', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_03.asm', '1E20', 'push ax'),
    ('seg_0AB9_03.asm', '1E21', 'call 0xf94'),
    ('seg_0AB9_03.asm', '1E24', 'leave'),
    ('seg_0AB9_03.asm', '1E25', 'ret 2'),
    ('seg_0AB9_02.asm', '1000', 'enter 0x106, 0'),
    ('seg_0AB9_02.asm', '1004', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_02.asm', '1009', 'jmp 0x100e'),
    ('seg_0AB9_02.asm', '100B', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '100E', 'mov word ptr [bp - 2], 0xb'),
    ('seg_0AB9_02.asm', '1013', 'jmp 0x1018'),
    ('seg_0AB9_02.asm', '1015', 'dec word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1018', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '101B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '101E', 'add di, ax'),
    ('seg_0AB9_02.asm', '1020', 'mov al, byte ptr ss:[di - 0x1d]'),
    ('seg_0AB9_02.asm', '1024', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1026', 'cmp ax, word ptr [bp + 8]'),
    ('seg_0AB9_02.asm', '1029', 'jb 0x10a3'),
    ('seg_0AB9_02.asm', '102B', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '102E', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '1031', 'add di, ax'),
    ('seg_0AB9_02.asm', '1033', 'mov al, byte ptr ss:[di - 0x1d]'),
    ('seg_0AB9_02.asm', '1037', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1039', 'cmp ax, word ptr [bp + 6]'),
    ('seg_0AB9_02.asm', '103C', 'ja 0x10a3'),
    ('seg_0AB9_02.asm', '103E', 'lea di, [bp - 0x106]'),
    ('seg_0AB9_02.asm', '1042', 'push ss'),
    ('seg_0AB9_02.asm', '1043', 'push di'),
    ('seg_0AB9_02.asm', '1044', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1047', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '104A', 'add di, ax'),
    ('seg_0AB9_02.asm', '104C', 'mov al, byte ptr ss:[di - 0x1d]'),
    ('seg_0AB9_02.asm', '1050', 'xor ah, ah'),
    ('seg_0AB9_02.asm', '1052', 'imul di, word ptr [bp - 4], 0xe'),
    ('seg_0AB9_02.asm', '1056', 'add di, ax'),
    ('seg_0AB9_02.asm', '1058', 'mov al, byte ptr [di + 0x9b0]'),
    ('seg_0AB9_02.asm', '105C', 'push ax'),
    ('seg_0AB9_02.asm', '105D', 'call far 26C9:0C6F'),
    ('seg_0AB9_02.asm', '1062', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '1065', 'add di, 0xfff0'),
    ('seg_0AB9_02.asm', '1069', 'push ss'),
    ('seg_0AB9_02.asm', '106A', 'push di'),
    ('seg_0AB9_02.asm', '106B', 'call far 26C9:0BFE'),
    ('seg_0AB9_02.asm', '1070', 'inc ax'),
    ('seg_0AB9_02.asm', '1071', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_02.asm', '1074', 'cmp word ptr [bp - 6], 1'),
    ('seg_0AB9_02.asm', '1078', 'jbe 0x10a3'),
    ('seg_0AB9_02.asm', '107A', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '107D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '1080', 'add di, ax'),
    ('seg_0AB9_02.asm', '1082', 'mov byte ptr ss:[di - 0x11], 0'),
    ('seg_0AB9_02.asm', '1087', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '108A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '108D', 'add di, ax'),
    ('seg_0AB9_02.asm', '108F', 'mov byte ptr ss:[di - 0x1d], 0'),
    ('seg_0AB9_02.asm', '1094', 'mov dl, byte ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1097', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '109A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '109D', 'add di, ax'),
    ('seg_0AB9_02.asm', '109F', 'mov byte ptr ss:[di - 0x29], dl'),
    ('seg_0AB9_02.asm', '10A3', 'cmp word ptr [bp - 2], 2'),
    ('seg_0AB9_02.asm', '10A7', 'je 0x10ac'),
    ('seg_0AB9_02.asm', '10A9', 'jmp 0x1015'),
    ('seg_0AB9_02.asm', '10AC', 'cmp word ptr [bp - 4], 4'),
    ('seg_0AB9_02.asm', '10B0', 'je 0x10b5'),
    ('seg_0AB9_02.asm', '10B2', 'jmp 0x100b'),
    ('seg_0AB9_02.asm', '10B5', 'leave'),
    ('seg_0AB9_02.asm', '10B6', 'ret 6'),
    ('seg_0AB9_02.asm', '13B8', 'enter 0xc, 0'),
    ('seg_0AB9_02.asm', '13BC', 'mov al, byte ptr [bp + 4]'),
    ('seg_0AB9_02.asm', '13BF', 'cwde'),
    ('seg_0AB9_02.asm', '13C0', 'mov di, ax'),
    ('seg_0AB9_02.asm', '13C2', 'shl di, 1'),
    ('seg_0AB9_02.asm', '13C4', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_02.asm', '13C9', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_02.asm', '13CD', 'add di, ax'),
    ('seg_0AB9_02.asm', '13CF', 'add di, 0xffc2'),
    ('seg_0AB9_02.asm', '13D3', 'mov word ptr [bp - 0xc], di'),
    ('seg_0AB9_02.asm', '13D6', 'mov word ptr [bp - 0xa], es'),
    ('seg_0AB9_02.asm', '13D9', 'mov word ptr [bp - 8], 0xffff'),
    ('seg_0AB9_02.asm', '13DE', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_02.asm', '13E3', 'jmp 0x13e8'),
    ('seg_0AB9_02.asm', '13E5', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '13E8', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '13EB', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '13ED', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_02.asm', '13F0', 'add di, ax'),
    ('seg_0AB9_02.asm', '13F2', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '13F6', 'call far 1B55:4F89'),
    ('seg_0AB9_02.asm', '13FB', 'or al, al'),
    ('seg_0AB9_02.asm', '13FD', 'jne 0x1442'),
    ('seg_0AB9_02.asm', '13FF', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1402', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '1404', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_02.asm', '1407', 'add di, ax'),
    ('seg_0AB9_02.asm', '1409', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '140D', 'call far 1B55:4EBF'),
    ('seg_0AB9_02.asm', '1412', 'xor dx, dx'),
    ('seg_0AB9_02.asm', '1414', 'mov cx, ax'),
    ('seg_0AB9_02.asm', '1416', 'mov bx, dx'),
    ('seg_0AB9_02.asm', '1418', 'mov ax, word ptr [bp - 8]'),
    ('seg_0AB9_02.asm', '141B', 'cdq'),
    ('seg_0AB9_02.asm', '141C', 'cmp dx, bx'),
    ('seg_0AB9_02.asm', '141E', 'jl 0x1426'),
    ('seg_0AB9_02.asm', '1420', 'jg 0x1442'),
    ('seg_0AB9_02.asm', '1422', 'cmp ax, cx'),
    ('seg_0AB9_02.asm', '1424', 'jae 0x1442'),
    ('seg_0AB9_02.asm', '1426', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_02.asm', '1429', 'shl ax, 1'),
    ('seg_0AB9_02.asm', '142B', 'les di, ptr [bp - 0xc]'),
    ('seg_0AB9_02.asm', '142E', 'add di, ax'),
    ('seg_0AB9_02.asm', '1430', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_02.asm', '1434', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_02.asm', '1437', 'push word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '143A', 'call far 1B55:4EBF'),
    ('seg_0AB9_02.asm', '143F', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_02.asm', '1442', 'cmp word ptr [bp - 4], 0xb'),
    ('seg_0AB9_02.asm', '1446', 'jne 0x13e5'),
    ('seg_0AB9_02.asm', '1448', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_02.asm', '144B', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_02.asm', '144E', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_02.asm', '1451', 'leave'),
    ('seg_0AB9_02.asm', '1452', 'ret 2'),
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
    '1E14': ('call 0x(?:1e14|11e14|ffff1e14)\\b', [('seg_0AB9_07.asm', '4407'), ('seg_0AB9_11.asm', '6DAF'), ('seg_0AB9_13.asm', '7C07'), ('seg_0AB9_13.asm', '7C0E'), ('seg_0AB9_13.asm', '7E93'), ('seg_0AB9_14.asm', '846C')]),
    '1000': ('call 0x(?:1000|11000|ffff1000)\\b', [('seg_0AB9_02.asm', '12AD'), ('seg_0AB9_02.asm', '12B5'), ('seg_0AB9_02.asm', '12BD'), ('seg_0AB9_02.asm', '12C5'), ('seg_0AB9_02.asm', '12CD')]),
    '13B8': ('call 0x(?:13b8|113b8|ffff13b8)\\b', [('seg_0AB9_02.asm', '1588'), ('seg_0AB9_18.asm', 'B6F4'), ('seg_0AB9_18.asm', 'B79E'), ('seg_0AB9_18.asm', 'BA1C')]),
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



FUZZ = [(1, 400)]
DATA = ORACLE.data()
KINDS = ('wrapper', 'placer', 'best')
BASE = 0x8000


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(kind, rng):
    clubs = {}
    for c in (3, 5, 9):
        rec = bytearray(62)
        for i in range(20):
            rec[2 * i:2 * i + 2] = (rng.randrange(1, 40) | rng.choice([0, 0, 0x100])).to_bytes(2, 'little')
        clubs[c] = bytes(rec)
    ds = {0xD6E4: bytes([rng.choice([3, 5, 9]), 0, rng.choice([3, 5, 9]), 0])}
    stack = {BASE - 0x1d + j: bytes([rng.randrange(0, 14)]) for j in range(2, 12)}
    stack.update({BASE - 0x29 + j: bytes([rng.randrange(256)]) for j in range(0, 12)})
    stack.update({BASE - 0x11 + j: bytes([rng.randrange(256)]) for j in range(0, 12)})
    state = {'p8': {}, 'p15': {}, 'clubs': clubs, 'game': bytes(0x40), 'ds': ds, 'stack': stack}
    lo = rng.randrange(0, 8)
    args = {'byte': rng.randrange(256), 'side': rng.randrange(2), 'lo': lo, 'hi': lo + rng.randrange(0, 10)}
    values = {'pos': [rng.choice([0, 0, 1, 2, 3, 5, 8, 0xFFFF]) for _ in range(60)], 'avail': [rng.choice([0, 0, 1, 2, 0x100]) for _ in range(12)],
              'value': [rng.choice([0, 1, 5, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(24)]}
    return kind, state, args, values


def run_machine(kind, state, args, values):
    v = {k: list(x) for k, x in values.items()}
    if kind == 'wrapper':
        return ORACLE.wrapper(args['byte'], state, v)
    if kind == 'placer':
        return ORACLE.placer(BASE, args['hi'], args['lo'], state, v)
    return ORACLE.best(args['side'], state, v)


def run_model(kind, state, args, values, model=MODEL):
    v = {k: list(x) for k, x in values.items()}
    data = image(state)
    if kind == 'wrapper':
        return model.wrapper(args['byte'])
    if kind == 'placer':
        return model.placer(data, {k: b[0] for k, b in state['stack'].items()}, BASE, args['hi'], args['lo'], v)
    return model.best(state, data, args['side'], v)


def machine_events(kind, events):
    out = []
    for name, w in events:
        if name == 'f94':
            out.append((name, (w[0] & 0xFF,) + tuple(w[1:])))      # `mov al, [bp + 4]; push ax`: the high byte is what AH held
        elif name == 'pos':
            out.append((name, (w[0],)))              # the string's offset; the result buffer's offset is the routine's frame
        else:
            out.append((name, (w[0],)))
    return out


def problems_of(kind, state, args, values, model=MODEL, label=''):
    out = run_machine(kind, state, args, values)
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, result, wrote = run_model(kind, state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    if machine_events(kind, out['events']) != events:
        problems.append(f'{label}: events {machine_events(kind, out["events"])} != model {events}')
    if kind == 'best' and result is not None and out['ax'] != result:
        problems.append(f'{label}: the answer is {out["ax"]}, the model says {result}')
    if kind == 'placer':
        lo = BASE - 0x30
        for at in range(lo, lo + 0x40):
            if out['stack'][at] != wrote.get(at, 0):
                problems.append(f'{label}: the stack byte {at - BASE:+#x} is {out["stack"][at]}, the model says {wrote.get(at, 0)}')
                break
    return problems


def all_problems(model=MODEL, cases=None):
    problems = []
    cases = cases if cases is not None else [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, args, values) in enumerate(cases):
        problems += problems_of(kind, state, args, values, model, f'case {n} ({kind})')
    return problems


def named(kind, **kw):
    """Hand-made states: the frame bytes `1 .. 10` (offsets -0x1b..-0x14) are `kw['bytes']`; the clubs's players 1..11 as given."""
    rng = random.Random(1)
    _, state, args, values = case(kind, rng)
    state['stack'] = {BASE - 0x1d + j: bytes([kw.get('byte', 3)]) for j in range(2, 12)}
    args.update(lo=kw.get('lo', 0), hi=kw.get('hi', 9), byte=kw.get('byte', 3), side=0)
    values['pos'] = [kw.get('pos', 4)] * 60
    values['avail'] = [kw.get('avail', 0)] * 12
    values['value'] = [kw.get('value', 7)] * 24
    return kind, state, args, values


CLAIMS = [      # (name, kind, the arguments of `named`, the events' names)
    ('the wrapper calls 0F94 with the byte and 0, 0, 1', 'wrapper', {}, ['f94']),
    ('a frame byte in range is looked up in 4 tables', 'placer', {'byte': 3, 'pos': 4}, ['char', 'pos'] * 40),
    ('a frame byte out of range is left alone', 'placer', {'byte': 12, 'lo': 0, 'hi': 9}, []),
    ('a position of 0 moves nothing', 'placer', {'byte': 3, 'pos': 0}, ['char', 'pos'] * 40),
    ('the best of eleven available players asks each and the value again for the kept one', 'best', {'value': 7, 'avail': 0}, ['avail', 'value', 'value'] + ['avail', 'value'] * 10),
    ('unavailable players are skipped', 'best', {'avail': 1}, ['avail'] * 11),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, names in CLAIMS:
        kind, state, args, values = named(kind, **kw)
        out = run_machine(kind, state, args, values)
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events = run_model(kind, state, args, values, model)[0]
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += problems_of(kind, state, args, values, model, name)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    counts = {k: 0 for k in KINDS}
    moved = 0
    for kind, state, args, values in cases:
        counts[kind] += 1
        if kind == 'placer' and run_model(kind, state, args, values)[2] != {k: b[0] for k, b in state['stack'].items()}:
            moved += 1
    return {'schema': 'small/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': counts, 'placements_that_wrote': moved,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T371 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T371 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code {rec["cases"]} ({rec["placements_that_wrote"]} placements wrote), {len(CLAIMS)} named claims, the record')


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
