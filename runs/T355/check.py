#!/usr/bin/env python3
"""T355: the European Cup's final draw and group payments `06E8:117C` and the payment `1B55:4B1C` it calls: the listing they are run from, the rule the finding states (`model.py`) and the routines' own machine code
run by Unicorn (`final_oracle.py`) with the pairing writer and the staff raise stubbed; `weeks.py` is the run of the original (when it fires).

    python3 runs/T355/check.py --check       the listing (digests, every cited instruction, the call site), the rule against the machine code on named cases and seeded random states, the records
    python3 runs/T355/check.py --record      write final-draw-r0001.json (append-only: refuses to overwrite)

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


ORACLE = _load('final_oracle')
MODEL = _load('model')
RECORD = HERE / 'final-draw-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('06E8', '117C'): ('seg_06E8_02.asm', '564bc268facef4fb9d3bcd6bde1d415db50d6e26a2fc682fffaae46d494824ec', 56),
    ('1B55', '4B1C'): ('seg_1B55_07.asm', '41ba422be9f99b1a74537020f1c749c64a610a3d48acb72fef44d9ce7cd6339d', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of 117C and 4B1C, and the routing of 1384 (1388-1394, 148A-1497)
    ('seg_06E8_02.asm', '117C', 'enter 2, 0'),
    ('seg_06E8_02.asm', '1180', 'mov al, byte ptr [0xdcae]'),
    ('seg_06E8_02.asm', '1183', 'xor ah, ah'),
    ('seg_06E8_02.asm', '1185', 'mov di, ax'),
    ('seg_06E8_02.asm', '1187', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_02.asm', '118B', 'mov byte ptr [0xd4fc], al'),
    ('seg_06E8_02.asm', '118E', 'mov al, byte ptr [0xdcb2]'),
    ('seg_06E8_02.asm', '1191', 'xor ah, ah'),
    ('seg_06E8_02.asm', '1193', 'mov di, ax'),
    ('seg_06E8_02.asm', '1195', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_02.asm', '1199', 'mov byte ptr [0xd4fd], al'),
    ('seg_06E8_02.asm', '119C', 'mov al, byte ptr [0xd4fc]'),
    ('seg_06E8_02.asm', '119F', 'push ax'),
    ('seg_06E8_02.asm', '11A0', 'mov al, byte ptr [0xd4fd]'),
    ('seg_06E8_02.asm', '11A3', 'push ax'),
    ('seg_06E8_02.asm', '11A4', 'push 0x39'),
    ('seg_06E8_02.asm', '11A6', 'push 6'),
    ('seg_06E8_02.asm', '11A8', 'push 1'),
    ('seg_06E8_02.asm', '11AA', 'call far 1B55:3B99'),
    ('seg_06E8_02.asm', '11AF', 'mov di, 0xd4fc'),
    ('seg_06E8_02.asm', '11B2', 'push ds'),
    ('seg_06E8_02.asm', '11B3', 'push di'),
    ('seg_06E8_02.asm', '11B4', 'les di, ptr [0xd7d2]'),
    ('seg_06E8_02.asm', '11B8', 'add di, 9'),
    ('seg_06E8_02.asm', '11BC', 'push es'),
    ('seg_06E8_02.asm', '11BD', 'push di'),
    ('seg_06E8_02.asm', '11BE', 'push 2'),
    ('seg_06E8_02.asm', '11C0', 'call far 24BC:01C2'),
    ('seg_06E8_02.asm', '11C5', 'mov word ptr [bp - 2], 1'),
    ('seg_06E8_02.asm', '11CA', 'jmp 0x11cf'),
    ('seg_06E8_02.asm', '11CC', 'inc word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '11CF', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '11D2', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_06E8_02.asm', '11D6', 'xor ah, ah'),
    ('seg_06E8_02.asm', '11D8', 'mov di, ax'),
    ('seg_06E8_02.asm', '11DA', 'mov al, byte ptr [di - 0x235b]'),
    ('seg_06E8_02.asm', '11DE', 'xor ah, ah'),
    ('seg_06E8_02.asm', '11E0', 'push ax'),
    ('seg_06E8_02.asm', '11E1', 'mov di, word ptr [bp - 2]'),
    ('seg_06E8_02.asm', '11E4', 'mov al, byte ptr [di - 0x2353]'),
    ('seg_06E8_02.asm', '11E8', 'xor ah, ah'),
    ('seg_06E8_02.asm', '11EA', 'imul ax, ax, 0xc'),
    ('seg_06E8_02.asm', '11ED', 'les di, ptr [0xdcb6]'),
    ('seg_06E8_02.asm', '11F1', 'add di, ax'),
    ('seg_06E8_02.asm', '11F3', 'mov al, byte ptr es:[di - 0xb]'),
    ('seg_06E8_02.asm', '11F7', 'xor ah, ah'),
    ('seg_06E8_02.asm', '11F9', 'shl ax, 1'),
    ('seg_06E8_02.asm', '11FB', 'push ax'),
    ('seg_06E8_02.asm', '11FC', 'call far 1B55:4B1C'),
    ('seg_06E8_02.asm', '1201', 'cmp word ptr [bp - 2], 8'),
    ('seg_06E8_02.asm', '1205', 'jne 0x11cc'),
    ('seg_06E8_02.asm', '1207', 'leave'),
    ('seg_06E8_02.asm', '1208', 'ret 2'),
    ('seg_1B55_07.asm', '4B1C', 'enter 4, 0'),
    ('seg_1B55_07.asm', '4B20', 'imul ax, word ptr [bp + 8], 0x3e'),
    ('seg_1B55_07.asm', '4B24', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_07.asm', '4B28', 'add di, ax'),
    ('seg_1B55_07.asm', '4B2A', 'add di, 0xffc2'),
    ('seg_1B55_07.asm', '4B2E', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4B31', 'add byte ptr es:[di + 0x35], al'),
    ('seg_1B55_07.asm', '4B35', 'mov al, byte ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4B38', 'add byte ptr es:[di + 0x34], al'),
    ('seg_1B55_07.asm', '4B3C', 'push word ptr [bp + 8]'),
    ('seg_1B55_07.asm', '4B3F', 'push word ptr [bp + 6]'),
    ('seg_1B55_07.asm', '4B42', 'push cs'),
    ('seg_1B55_07.asm', '4B43', 'call 0x4a8f'),
    ('seg_1B55_07.asm', '4B46', 'leave'),
    ('seg_1B55_07.asm', '4B47', 'retf 4'),
    ('seg_06E8_02.asm', '1388', 'cmp byte ptr [bp + 6], 6'),
    ('seg_06E8_02.asm', '138C', 'jne 0x1397'),
    ('seg_06E8_02.asm', '138E', 'cmp word ptr [bp + 8], 0x14'),
    ('seg_06E8_02.asm', '1392', 'je 0x1397'),
    ('seg_06E8_02.asm', '1394', 'jmp 0x148a'),
    ('seg_06E8_02.asm', '148A', 'cmp word ptr [bp + 8], 0x1b'),
    ('seg_06E8_02.asm', '148E', 'jne 0x1496'),
    ('seg_06E8_02.asm', '1490', 'push bp'),
    ('seg_06E8_02.asm', '1491', 'call 0x120b'),
    ('seg_06E8_02.asm', '1494', 'jmp 0x149a'),
    ('seg_06E8_02.asm', '1496', 'push bp'),
    ('seg_06E8_02.asm', '1497', 'call 0x117c'),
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


CALL_SITES = {'117C': (r'call 0x(?:ffff)?117c\b', [('seg_06E8_02.asm', '1497')]), '1384': (r'call 0x(?:ffff)?1384\b', [])}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names `117C`: exactly the one call the finding states (inside `1384`)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        if name == '1384':
            continue
        found = []
        for path in sorted(CODE.glob('seg_06E8_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems


FUZZ = [(1, 300)]
DATA = ORACLE.data()
CLUBS = list(range(11, 19))


def image(state):
    mem = bytearray(DATA)
    for addr, raw in state.get('ds', {}).items():
        mem[addr:addr + len(raw)] = bytes(raw)
    return bytes(mem)


def case(rng):
    order = list(range(1, 9))
    rng.shuffle(order)
    if rng.random() < 0.3:
        order = [rng.randrange(1, 9) for _ in range(8)]               # a table the sort could not make: the routine reads it as it is
    clubs = rng.sample(CLUBS, 8) if rng.random() < 0.8 else [rng.choice(CLUBS) for _ in range(8)]
    rows = {k: bytes([rng.randrange(256), rng.choice([0, 1, 5, 63, 64, 127, 128, 200, 255])] + [rng.randrange(256) for _ in range(10)]) for k in range(1, 9)}
    ds = {0xDCA6: bytes(clubs), 0xDCAE: bytes(order), 0xD4FC: bytes([7, 7])}
    return {'game': bytes(rng.randrange(256) for _ in range(0x40)), 'rows': rows, 'clubs': {c: bytes(rng.randrange(256) for _ in range(62)) for c in CLUBS}, 'ds': ds}


def machine_events(events):
    return [(name, tuple(w)) for name, w in events]


def final_problems(model=MODEL, cases=None):
    problems = []
    for n, state in enumerate(cases if cases is not None else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]):
        out = ORACLE.final(state)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, clubs, game, a, b = model.final(state, image(state))
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if machine_events(out['events']) != events:
            problems.append(f'case {n}: events {machine_events(out["events"])} != model {events}')
        for club, rec in clubs.items():
            if out['clubs'][62 * (club - 1):62 * club] != rec:
                problems.append(f'case {n}: club {club} record differs: {out["clubs"][62 * (club - 1):62 * club].hex()} != {rec.hex()}')
                break
        if out['game'][:0x40] != game:
            problems.append(f'case {n}: the game record differs')
        if (out['ds'][0xD4FC], out['ds'][0xD4FD]) != (a, b):
            problems.append(f'case {n}: DS:D4FC, D4FD are {out["ds"][0xD4FC]}, {out["ds"][0xD4FD]}, the model says {a}, {b}')
    return problems


def all_problems(model=MODEL):
    return final_problems(model)


def named(order=(1, 2, 3, 4, 5, 6, 7, 8), points=(10, 9, 8, 7, 6, 5, 4, 3), clubs=tuple(range(11, 19))):
    rows = {k: bytes([0, points[k - 1]] + [0] * 10) for k in range(1, 9)}
    ds = {0xDCA6: bytes(clubs), 0xDCAE: bytes(order)}
    return {'game': bytes(0x40), 'rows': rows, 'clubs': {c: bytes(62) for c in CLUBS}, 'ds': ds}


CLAIMS = [      # (name, the state's arguments, the first event, the payments)
    ('the finalists are the first of each group: places 1 and 5 of the order; kind 6, week 57, status 1', dict(), ('pair', (1, 6, 0x39, 15, 11)), [(20, 11), (18, 12), (16, 13), (14, 14), (12, 15), (10, 16), (8, 17), (6, 18)]),
    ('the order is read as it stands: another first place makes another finalist', dict(order=(3, 1, 2, 4, 7, 5, 6, 8)), ('pair', (1, 6, 0x39, 17, 13)), [(16, 13), (20, 11), (18, 12), (14, 14), (8, 17), (12, 15), (10, 16), (6, 18)]),
    ('a payment is twice the places\' points, as a word (200 points: 400)', dict(points=(200, 9, 8, 7, 6, 5, 4, 3)), ('pair', (1, 6, 0x39, 15, 11)), [(400, 11), (18, 12), (16, 13), (14, 14), (12, 15), (10, 16), (8, 17), (6, 18)]),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kw, first, pays in CLAIMS:
        state = named(**kw)
        out = ORACLE.final(state)
        events = machine_events(out['events'])
        if events[0] != first or events[1:] != [('raise', p) for p in pays]:
            problems.append(f'{name}: the machine code gives {events}')
        got, clubs, game, _, _ = model.final(state, image(state))
        if got != events:
            problems.append(f'{name}: the model gives {got}')
        problems += [f'{name}: {p}' for p in final_problems(model, [state])]
    state = named(points=(200, 100, 8, 7, 6, 5, 4, 3))
    out = ORACLE.final(state)
    record = out['clubs'][10 * 62:11 * 62]
    if (record[0x34], record[0x35]) != (400 & 0xFF, 400 & 0xFF):
        problems.append(f'the byte +0x34 and +0x35 of club 11 after a payment of 400: {record[0x34]}, {record[0x35]}')
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    wraps = 0
    for state in cases:
        events, clubs, _, _, _ = MODEL.final(state, image(state))
        wraps += any(e[1][0] > 255 for e in events[1:])
    return {'schema': 'final-draw-rule/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases), 'cases_with_a_payment_above_255': wraps,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def weeks_problems():
    spec = importlib.util.spec_from_file_location('t355_weeks', HERE / 'weeks.py')
    weeks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(weeks)
    return weeks, weeks.problems(json.loads(weeks.RECORD.read_text()))


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    weeks, bad = weeks_problems()
    problems += bad
    if problems:
        raise SystemExit('T355 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T355 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call site as stated, {rec["cases"]} random cases against the machine code '
          f'({rec["cases_with_a_payment_above_255"]} with a payment above 255), {len(CLAIMS) + 1} named claims, the record')
    weeks.check()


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
