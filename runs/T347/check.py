#!/usr/bin/env python3
"""T347: the entity's step `0AB9:7423(record)` of the watched engine: the listing it is run from, the rule the finding states (`model.py`) and the routine's own machine code run by Unicorn
(`step_oracle.py`) with everything it calls stubbed.

    python3 runs/T347/check.py --check       the listing (digests, every cited instruction, the call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T347/check.py --record      write step-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings and the data segment's hex (static/1-0-exe), as rule 14 allows (the loader is T256's).
"""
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
    spec = importlib.util.spec_from_file_location(f't343_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('step_oracle')
MODEL = _load('model')
RECORD = HERE / 'step-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '7423'): ('seg_0AB9_12.asm', '49d109934168f060bddfedc8f19539fc45e8182bdca96e6298ded613601e03a6', 164),
}
CITED = [   # (file, address, the listing's text): every instruction of 7423
    ('seg_0AB9_12.asm', '7423', 'enter 4, 0'),
    ('seg_0AB9_12.asm', '7427', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '742A', 'mov ax, word ptr es:[di]'),
    ('seg_0AB9_12.asm', '742D', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_12.asm', '7430', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_12.asm', '7434', 'add byte ptr [bp - 2], al'),
    ('seg_0AB9_12.asm', '7437', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_12.asm', '743B', 'add byte ptr [bp - 1], al'),
    ('seg_0AB9_12.asm', '743E', 'cmp word ptr es:[di + 0xb], 0'),
    ('seg_0AB9_12.asm', '7443', 'jbe 0x7449'),
    ('seg_0AB9_12.asm', '7445', 'dec word ptr es:[di + 0xb]'),
    ('seg_0AB9_12.asm', '7449', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '744C', 'cmp byte ptr es:[di + 0xe], 0'),
    ('seg_0AB9_12.asm', '7451', 'je 0x745f'),
    ('seg_0AB9_12.asm', '7453', 'push es'),
    ('seg_0AB9_12.asm', '7454', 'push di'),
    ('seg_0AB9_12.asm', '7455', 'call far 1998:0B3F'),
    ('seg_0AB9_12.asm', '745A', 'cmp ax, 2'),
    ('seg_0AB9_12.asm', '745D', 'ja 0x7463'),
    ('seg_0AB9_12.asm', '745F', 'mov al, 0'),
    ('seg_0AB9_12.asm', '7461', 'jmp 0x7465'),
    ('seg_0AB9_12.asm', '7463', 'mov al, 1'),
    ('seg_0AB9_12.asm', '7465', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7468', 'mov byte ptr es:[di + 0xe], al'),
    ('seg_0AB9_12.asm', '746C', 'push word ptr [bp - 2]'),
    ('seg_0AB9_12.asm', '746F', 'call far 1998:081B'),
    ('seg_0AB9_12.asm', '7474', 'or al, al'),
    ('seg_0AB9_12.asm', '7476', 'je 0x7481'),
    ('seg_0AB9_12.asm', '7478', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_12.asm', '747B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '747E', 'mov word ptr es:[di], ax'),
    ('seg_0AB9_12.asm', '7481', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7484', 'push es'),
    ('seg_0AB9_12.asm', '7485', 'push di'),
    ('seg_0AB9_12.asm', '7486', 'call far 1998:0A16'),
    ('seg_0AB9_12.asm', '748B', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '748E', 'push word ptr es:[di]'),
    ('seg_0AB9_12.asm', '7491', 'call far 1998:084B'),
    ('seg_0AB9_12.asm', '7496', 'or al, al'),
    ('seg_0AB9_12.asm', '7498', 'je 0x749d'),
    ('seg_0AB9_12.asm', '749A', 'jmp 0x7596'),
    ('seg_0AB9_12.asm', '749D', 'push 2'),
    ('seg_0AB9_12.asm', '749F', 'call far 1998:01E0'),
    ('seg_0AB9_12.asm', '74A4', 'cmp byte ptr [0xd0a1], 0'),
    ('seg_0AB9_12.asm', '74A9', 'jbe 0x74ec'),
    ('seg_0AB9_12.asm', '74AB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '74AE', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '74B1', 'cwde'),
    ('seg_0AB9_12.asm', '74B2', 'cdq'),
    ('seg_0AB9_12.asm', '74B3', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '74B5', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '74B7', 'cmp ax, 1'),
    ('seg_0AB9_12.asm', '74BA', 'jg 0x74df'),
    ('seg_0AB9_12.asm', '74BC', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '74BF', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '74C1', 'imul di, ax, 0x19'),
    ('seg_0AB9_12.asm', '74C4', 'add di, 0xccef'),
    ('seg_0AB9_12.asm', '74C8', 'push ds'),
    ('seg_0AB9_12.asm', '74C9', 'push di'),
    ('seg_0AB9_12.asm', '74CA', 'push cs'),
    ('seg_0AB9_12.asm', '74CB', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '74CE', 'cwde'),
    ('seg_0AB9_12.asm', '74CF', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '74D1', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '74D4', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '74D8', 'cwde'),
    ('seg_0AB9_12.asm', '74D9', 'mul dx'),
    ('seg_0AB9_12.asm', '74DB', 'or ax, ax'),
    ('seg_0AB9_12.asm', '74DD', 'jge 0x74ec'),
    ('seg_0AB9_12.asm', '74DF', 'call 0x6d83'),
    ('seg_0AB9_12.asm', '74E2', 'or al, al'),
    ('seg_0AB9_12.asm', '74E4', 'jne 0x74ec'),
    ('seg_0AB9_12.asm', '74E6', 'call 0x6dc0'),
    ('seg_0AB9_12.asm', '74E9', 'jmp 0x7596'),
    ('seg_0AB9_12.asm', '74EC', 'mov byte ptr [0xd0a0], 0'),
    ('seg_0AB9_12.asm', '74F1', 'mov byte ptr [0xd09e], 0'),
    ('seg_0AB9_12.asm', '74F6', 'mov byte ptr [0xd0b8], 0'),
    ('seg_0AB9_12.asm', '74FB', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '74FE', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_12.asm', '7501', 'cwde'),
    ('seg_0AB9_12.asm', '7502', 'cdq'),
    ('seg_0AB9_12.asm', '7503', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '7505', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '7507', 'cmp ax, 1'),
    ('seg_0AB9_12.asm', '750A', 'jg 0x7539'),
    ('seg_0AB9_12.asm', '750C', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '750F', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '7511', 'imul di, ax, 0x19'),
    ('seg_0AB9_12.asm', '7514', 'add di, 0xccef'),
    ('seg_0AB9_12.asm', '7518', 'push ds'),
    ('seg_0AB9_12.asm', '7519', 'push di'),
    ('seg_0AB9_12.asm', '751A', 'push cs'),
    ('seg_0AB9_12.asm', '751B', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '751E', 'cwde'),
    ('seg_0AB9_12.asm', '751F', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '7521', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7524', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7528', 'cwde'),
    ('seg_0AB9_12.asm', '7529', 'mul dx'),
    ('seg_0AB9_12.asm', '752B', 'or ax, ax'),
    ('seg_0AB9_12.asm', '752D', 'jge 0x7534'),
    ('seg_0AB9_12.asm', '752F', 'call 0x55ef'),
    ('seg_0AB9_12.asm', '7532', 'jmp 0x7537'),
    ('seg_0AB9_12.asm', '7534', 'call 0x54e2'),
    ('seg_0AB9_12.asm', '7537', 'jmp 0x7588'),
    ('seg_0AB9_12.asm', '7539', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '753C', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '7540', 'cwde'),
    ('seg_0AB9_12.asm', '7541', 'cdq'),
    ('seg_0AB9_12.asm', '7542', 'xor ax, dx'),
    ('seg_0AB9_12.asm', '7544', 'sub ax, dx'),
    ('seg_0AB9_12.asm', '7546', 'cmp ax, 0x26'),
    ('seg_0AB9_12.asm', '7549', 'jge 0x7550'),
    ('seg_0AB9_12.asm', '754B', 'call 0x59b7'),
    ('seg_0AB9_12.asm', '754E', 'jmp 0x7588'),
    ('seg_0AB9_12.asm', '7550', 'mov al, byte ptr [0xd09f]'),
    ('seg_0AB9_12.asm', '7553', 'xor ah, ah'),
    ('seg_0AB9_12.asm', '7555', 'imul di, ax, 0x19'),
    ('seg_0AB9_12.asm', '7558', 'add di, 0xccef'),
    ('seg_0AB9_12.asm', '755C', 'push ds'),
    ('seg_0AB9_12.asm', '755D', 'push di'),
    ('seg_0AB9_12.asm', '755E', 'push cs'),
    ('seg_0AB9_12.asm', '755F', 'call 0x1ecc'),
    ('seg_0AB9_12.asm', '7562', 'cwde'),
    ('seg_0AB9_12.asm', '7563', 'mov dx, ax'),
    ('seg_0AB9_12.asm', '7565', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '7568', 'mov al, byte ptr es:[di + 1]'),
    ('seg_0AB9_12.asm', '756C', 'cwde'),
    ('seg_0AB9_12.asm', '756D', 'mul dx'),
    ('seg_0AB9_12.asm', '756F', 'or ax, ax'),
    ('seg_0AB9_12.asm', '7571', 'jge 0x7578'),
    ('seg_0AB9_12.asm', '7573', 'call 0x5a06'),
    ('seg_0AB9_12.asm', '7576', 'jmp 0x7588'),
    ('seg_0AB9_12.asm', '7578', 'call 0x1cd6'),
    ('seg_0AB9_12.asm', '757B', 'or al, al'),
    ('seg_0AB9_12.asm', '757D', 'mov al, 0'),
    ('seg_0AB9_12.asm', '757F', 'jne 0x7582'),
    ('seg_0AB9_12.asm', '7581', 'inc ax'),
    ('seg_0AB9_12.asm', '7582', 'push ax'),
    ('seg_0AB9_12.asm', '7583', 'push 0'),
    ('seg_0AB9_12.asm', '7585', 'call 0x5a81'),
    ('seg_0AB9_12.asm', '7588', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_12.asm', '758B', 'xor ax, ax'),
    ('seg_0AB9_12.asm', '758D', 'mov word ptr es:[di + 0xb], ax'),
    ('seg_0AB9_12.asm', '7591', 'mov byte ptr [0xd0bb], 0'),
    ('seg_0AB9_12.asm', '7596', 'leave'),
    ('seg_0AB9_12.asm', '7597', 'retf 4'),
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


CALL_SITES = {'7423': (r'call 0x(?:ffff)?7423\b', [('seg_0AB9_13.asm', '7A83')])}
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
BYTES = [0, 1, 2, 3, 5, 0x25, 0x26, 0x27, 0x7F, 0x80, 0x81, 0xD9, 0xDA, 0xFE, 0xFF]


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    rec = bytearray(rng.randrange(256) for _ in range(0x30))
    for i in (0, 1, 7, 9):
        rec[i] = rng.choice(BYTES)
    rec[0xB:0xD] = rng.choice([0, 1, 2, 0x100, 0xFFFF]).to_bytes(2, 'little')
    rec[0xE] = rng.choice([0, 1, 2])
    ds = {0xD0A1: bytes([rng.choice([0, 1, 2, 255])]), 0xD09F: bytes([rng.choice([0, 1, 3])]), 0xD0A0: bytes([7]), 0xD09E: bytes([8]), 0xD0B8: bytes([9]), 0xD0BB: bytes([10])}
    values = {'speed': [rng.choice([0, 1, 2, 3, 4000, 65535])], 'inside': [rng.randrange(2)], 'edge': [rng.choice([0, 0, 1])],
              'facing': [rng.choice(BYTES) for _ in range(3)], 'cond': [rng.randrange(2)], 'side': [rng.randrange(2)]}
    return {'scene': bytes(rec), 'ds': ds}, values


def machine_events(events):
    """The stubs' calls as the model states them: a pointer argument (the record, a player's entry) is dropped."""
    return [(name, () if name in ('speed', 'place', 'facing') else w) for name, w in events]


def step_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, values) in enumerate(cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]):
        out = ORACLE.step(state, {k: list(v) for k, v in values.items()})
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        data = image(state)
        try:
            events, rec, ds = model.step(state['scene'], data, {k: list(v) for k, v in values.items()})
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        if out['scene'][:0x30] != rec:
            problems.append(f'case {n}: the record is {out["scene"].hex()}, the model says {rec.hex()}')
        got = {a: out['ds'][a] for a in ds}
        if got != ds:
            problems.append(f'case {n}: DS bytes {got}, the model says {ds}')
    return problems


def all_problems(model=MODEL):
    return step_problems(model)


def named(**kw):
    rec = bytearray(0x30)
    rec[0], rec[1] = kw.get('pos', (2, 3))
    rec[7], rec[9] = kw.get('move', (1, 1))
    rec[0xB:0xD] = kw.get('timer', 5).to_bytes(2, 'little')
    rec[0xE] = kw.get('speed_flag', 0)
    ds = {0xD0A1: bytes([kw.get('d0a1', 0)]), 0xD09F: bytes([0]), 0xD0A0: bytes([7]), 0xD09E: bytes([8]), 0xD0B8: bytes([9]), 0xD0BB: bytes([10])}
    values = {'speed': [kw.get('speed', 0)], 'inside': [kw.get('inside', 1)], 'edge': [kw.get('edge', 0)], 'facing': list(kw.get('facing', [1, 1, 1])), 'cond': [kw.get('cond', 0)], 'side': [kw.get('side', 0)]}
    return {'scene': bytes(rec), 'ds': ds}, values


CLAIMS = [      # (name, the state's arguments, the events' names)
    ('the position moves by bytes +7 and +9 when the grid accepts it', dict(pos=(0, 0), move=(0, 0)), ['inside', 'place', 'edge', 'mark', 'facing', 'a54e2']),
    ('past the edge (084B answers 1) the step ends after the placement', dict(edge=1), ['inside', 'place', 'edge']),
    ('a negative facing product at the origin takes the 55EF branch', dict(pos=(0, 5), move=(0, 0), facing=[0xFF]), ['inside', 'place', 'edge', 'mark', 'facing', 'a55ef']),
    ('a speed above 2 keeps the flag +0xE at 1', dict(speed_flag=1, speed=3, pos=(0, 0), move=(0, 0)), ['speed', 'inside', 'place', 'edge', 'mark', 'facing', 'a54e2']),
    ('away from the origin on a row below 0x26: the 59B7 branch', dict(pos=(5, 5), move=(0, 0)), ['inside', 'place', 'edge', 'mark', 'a59b7']),
    ('at the far rows, a positive product: 5A81 after the side', dict(pos=(5, 0x30), move=(0, 0), facing=[1], side=0), ['inside', 'place', 'edge', 'mark', 'facing', 'side', 'a5a81']),
    ('a recovery: D0A1 above 0, the column beyond 1, 6D83 answers 0: 6DC0 and the step ends', dict(d0a1=1, pos=(5, 5), move=(0, 0), cond=0), ['inside', 'place', 'edge', 'mark', 'cond', 'recover']),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, names in CLAIMS:
        state, values = named(**kw)
        out = ORACLE.step(state, {k: list(v) for k, v in values.items()})
        got = [e[0] for e in out['events']]
        if got != names:
            problems.append(f'{name}: the machine code calls {got}, the claim is {names}')
        events, _, _ = model.step(state['scene'], image(state), {k: list(v) for k, v in values.items()})
        if [e[0] for e in events] != names:
            problems.append(f'{name}: the model calls {[e[0] for e in events]}')
        problems += [f'{name}: {p}' for p in step_problems(model, [(state, values)])]
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    counts = {}
    for state, values in cases:
        events, _, _ = MODEL.step(state['scene'], image(state), {k: list(v) for k, v in values.items()})
        last = events[-1][0]
        counts[last] = counts.get(last, 0) + 1
    return {'schema': 'entity-step/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'last_call': dict(sorted(counts.items())),
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T347 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T347 ok: {len(PINS)} routine pinned, {len(CITED)} instructions cited, the call site as stated, {rec["cases"]} random cases against the machine code (last calls {rec["last_call"]}), {len(CLAIMS)} named claims, the record')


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
