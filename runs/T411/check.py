#!/usr/bin/env python3
"""T411: the goal-chance contest `0AB9:D983` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and its machine code run by Unicorn (`chance_oracle.py`) with the random number
stubbed.""" 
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
    spec = importlib.util.spec_from_file_location(f't411_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('chance_oracle')
MODEL = _load('model')
RECORD = HERE / 'chance-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'D983'): ('seg_0AB9_20.asm', 'afb261bdb7e17583bed4729bd0eeadc7c46779e652901f639672a3872d51bc31', 78),
}
CITED = [   # (file, address, the listing's text): every instruction of D983
    ('seg_0AB9_20.asm', 'D983', 'enter 8, 0'),
    ('seg_0AB9_20.asm', 'D987', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_20.asm', 'D98A', 'mov word ptr [bp - 8], ax'),
    ('seg_0AB9_20.asm', 'D98D', 'mov ax, 1'),
    ('seg_0AB9_20.asm', 'D990', 'cmp ax, word ptr [bp - 8]'),
    ('seg_0AB9_20.asm', 'D993', 'jbe 0xd998'),
    ('seg_0AB9_20.asm', 'D995', 'jmp 0xda3d'),
    ('seg_0AB9_20.asm', 'D998', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_20.asm', 'D99B', 'jmp 0xd9a0'),
    ('seg_0AB9_20.asm', 'D99D', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'D9A0', 'xor ax, ax'),
    ('seg_0AB9_20.asm', 'D9A2', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_20.asm', 'D9A5', 'jmp 0xd9aa'),
    ('seg_0AB9_20.asm', 'D9A7', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D9AA', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D9AD', 'xor ax, 1'),
    ('seg_0AB9_20.asm', 'D9B0', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D9B2', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D9B4', 'push word ptr [di - 0x2984]'),
    ('seg_0AB9_20.asm', 'D9B8', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9BD', 'push ax'),
    ('seg_0AB9_20.asm', 'D9BE', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D9C1', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D9C3', 'push word ptr [di - 0x2984]'),
    ('seg_0AB9_20.asm', 'D9C7', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9CC', 'pop dx'),
    ('seg_0AB9_20.asm', 'D9CD', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'D9CF', 'jle 0xda29'),
    ('seg_0AB9_20.asm', 'D9D1', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D9D4', 'xor ax, 1'),
    ('seg_0AB9_20.asm', 'D9D7', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'D9D9', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D9DB', 'push word ptr [di - 0x2988]'),
    ('seg_0AB9_20.asm', 'D9DF', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9E4', 'push ax'),
    ('seg_0AB9_20.asm', 'D9E5', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D9E8', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'D9EA', 'push word ptr [di - 0x2980]'),
    ('seg_0AB9_20.asm', 'D9EE', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'D9F3', 'pop dx'),
    ('seg_0AB9_20.asm', 'D9F4', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'D9F6', 'jle 0xda29'),
    ('seg_0AB9_20.asm', 'D9F8', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'D9FB', 'xor ax, 1'),
    ('seg_0AB9_20.asm', 'D9FE', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DA00', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DA02', 'push word ptr [di - 0x298c]'),
    ('seg_0AB9_20.asm', 'DA06', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'DA0B', 'push ax'),
    ('seg_0AB9_20.asm', 'DA0C', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'DA0F', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DA11', 'push word ptr [di - 0x2980]'),
    ('seg_0AB9_20.asm', 'DA15', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'DA1A', 'pop dx'),
    ('seg_0AB9_20.asm', 'DA1B', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'DA1D', 'jle 0xda29'),
    ('seg_0AB9_20.asm', 'DA1F', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_20.asm', 'DA22', 'inc ax'),
    ('seg_0AB9_20.asm', 'DA23', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DA25', 'inc byte ptr [di - 0x2f7b]'),
    ('seg_0AB9_20.asm', 'DA29', 'cmp word ptr [bp - 2], 1'),
    ('seg_0AB9_20.asm', 'DA2D', 'je 0xda32'),
    ('seg_0AB9_20.asm', 'DA2F', 'jmp 0xd9a7'),
    ('seg_0AB9_20.asm', 'DA32', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'DA35', 'cmp ax, word ptr [bp - 8]'),
    ('seg_0AB9_20.asm', 'DA38', 'je 0xda3d'),
    ('seg_0AB9_20.asm', 'DA3A', 'jmp 0xd99d'),
    ('seg_0AB9_20.asm', 'DA3D', 'leave'),
    ('seg_0AB9_20.asm', 'DA3E', 'ret 2'),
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
    'D983': ('call 0x(?:d983|1d983|ffffd983)\\b', [('seg_0AB9_21.asm', 'DD79'), ('seg_0AB9_22.asm', 'E961'), ('seg_0AB9_22.asm', 'EA12')]),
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



FUZZ = [(1, 500)]
DATA = ORACLE.data()


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    ds = {0xD674: bytes(rng.randrange(256) for _ in range(0x10)), 0xD085: bytes(rng.randrange(256) for _ in range(4))}
    state = {'p8': {}, 'p15': {}, 'clubs': {}, 'game': bytes(0x40), 'ds': ds}
    args = {'n': rng.choice([0, 1, 1, 2, 3, 5, 8])}
    values = {'random': [rng.choice([0, 1, 2, 3, 5, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(65536)]) for _ in range(120)]}
    return state, args, values


def run_machine(state, args, values):
    return ORACLE.chances(args['n'], state, {k: list(x) for k, x in values.items()})


def run_model(state, args, values, model=MODEL):
    return model.chances(image(state), args['n'], {k: list(x) for k, x in values.items()})


def problems_of(state, args, values, model=MODEL, label='', out=None):
    out = run_machine(state, args, values) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, mem = run_model(state, args, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    if [(n, tuple(w)) for n, w in out['events']] != events:
        problems.append(f'{label}: draws {out["events"][:4]}... != model {events[:4]}...')
    bad = [at for at in range(0x10000) if not 0xD7BA <= at < 0xD7D6 and out['ds'][at] != mem[at]]
    if bad:
        problems.append(f'{label}: DS bytes differ at {[hex(x) for x in bad[:6]]}')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, args, values) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(state, args, values)
        problems += problems_of(state, args, values, model, f'case {n}', None if given else _MACHINE[n])
    return problems


def named(**kw):
    """A hand-made state: every random answer `kw['answers']` in turn."""
    state, args, values = case(random.Random(1))
    args['n'] = kw.get('n', 1)
    values['random'] = list(kw.get('answers', [0, 1] * 30))
    return state, args, values


CLAIMS = [      # (name, the arguments of `named`, the number of draws, the bytes DS:D086 and D087)
    ('no round, no draw', {'n': 0}, 0, (None, None)),
    ('a side whose first draw does not beat the other stops after two draws (4 for the two sides)', {'n': 1, 'answers': [5, 5] * 30}, 4, (None, None)),
    ('a side that beats the other three times draws six numbers and gets a chance', {'n': 1, 'answers': [0, 1] * 30}, 12, (1, 1)),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, draws, bytes_ in CLAIMS:
        state, args, values = named(**kw)
        before = image(state)
        out = run_machine(state, args, values)
        if len(out['events']) != draws:
            problems.append(f'{name}: the machine code makes {len(out["events"])} draws, the claim is {draws}')
        for k, want in enumerate(bytes_):
            if want is not None and (out['ds'][0xD086 + k] - before[0xD086 + k]) & 0xFF != want:
                problems.append(f'{name}: DS:D{86 + k} rose by {(out["ds"][0xD086 + k] - before[0xD086 + k]) & 0xFF}, the claim is {want}')
        problems += problems_of(state, args, values, model, name)
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    hist = {'draws': 0, 'chances': 0}
    for state, args, values in cases:
        events, mem = run_model(state, args, values)
        hist['draws'] += len(events)
        hist['chances'] += (mem[0xD086] - image(state)[0xD086]) % 256 + (mem[0xD087] - image(state)[0xD087]) % 256
    return {'schema': 'chance/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'reached': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T411 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T411 ok: {len(PINS)} routine pinned, {len(CITED)} instructions cited, the call sites as stated, {rec["cases"]} random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS)} named claims, the record')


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
