#!/usr/bin/env python3
"""T335: the human's "Sell" action `1B55:66EE(pid)`, the seventh writer of the sale mark `p15[0xD] := 2`: the listing it is run from, the rule the finding states (`model.py`) and the routine's own machine code run by Unicorn (`sell_oracle.py`).

    python3 runs/T335/check.py --check       the listing (digests, every cited instruction, the two call sites), the rule against the machine code on named cases and seeded random states, the record
    python3 runs/T335/check.py --record      write sell-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't335_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('sell_oracle')
MODEL = _load('model')
RECORD = HERE / 'sell-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '66EE'): ('seg_1B55_10.asm', '35b6139654f6bd604f707693ee4d7de3be2165a8da39ae17211e7e9b75a3313e', 63),
    ('232A', '0098'): ('seg_232A_01.asm', '7ede5d1774ea0c58b162ddf15def4034dc1f85f0c2398edc0c597331e35ab642', 30),
}
CITED = [   # (file, address, the listing's text): every instruction of 66EE, and its two callers' conditions (the menu's item 3 and the Players screen's key S)
    ('seg_1B55_10.asm', '66EE', 'enter 0x200, 0'),
    ('seg_1B55_10.asm', '66F2', 'cmp word ptr [bp + 6], 0'),
    ('seg_1B55_10.asm', '66F6', 'je 0x6759'),
    ('seg_1B55_10.asm', '66F8', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1B55_10.asm', '66FC', 'les di, ptr [0xd7be]'),
    ('seg_1B55_10.asm', '6700', 'add di, ax'),
    ('seg_1B55_10.asm', '6702', 'cmp byte ptr es:[di + 0xd], 2'),
    ('seg_1B55_10.asm', '6707', 'je 0x6759'),
    ('seg_1B55_10.asm', '6709', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '670C', 'shl ax, 3'),
    ('seg_1B55_10.asm', '670F', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_10.asm', '6713', 'add di, ax'),
    ('seg_1B55_10.asm', '6715', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_1B55_10.asm', '671A', 'mov al, 0'),
    ('seg_1B55_10.asm', '671C', 'jae 0x671f'),
    ('seg_1B55_10.asm', '671E', 'inc ax'),
    ('seg_1B55_10.asm', '671F', 'push ax'),
    ('seg_1B55_10.asm', '6720', 'mov di, 0x66a3'),
    ('seg_1B55_10.asm', '6723', 'push cs'),
    ('seg_1B55_10.asm', '6724', 'push di'),
    ('seg_1B55_10.asm', '6725', 'call far 232A:0098'),
    ('seg_1B55_10.asm', '672A', 'or al, al'),
    ('seg_1B55_10.asm', '672C', 'jne 0x6759'),
    ('seg_1B55_10.asm', '672E', 'lea di, [bp - 0x200]'),
    ('seg_1B55_10.asm', '6732', 'push ss'),
    ('seg_1B55_10.asm', '6733', 'push di'),
    ('seg_1B55_10.asm', '6734', 'mov di, 0x66c0'),
    ('seg_1B55_10.asm', '6737', 'push cs'),
    ('seg_1B55_10.asm', '6738', 'push di'),
    ('seg_1B55_10.asm', '6739', 'call far 26C9:0B53'),
    ('seg_1B55_10.asm', '673E', 'lea di, [bp - 0x100]'),
    ('seg_1B55_10.asm', '6742', 'push ss'),
    ('seg_1B55_10.asm', '6743', 'push di'),
    ('seg_1B55_10.asm', '6744', 'push word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6747', 'push cs'),
    ('seg_1B55_10.asm', '6748', 'call 0x44dc'),
    ('seg_1B55_10.asm', '674B', 'call far 26C9:0BD2'),
    ('seg_1B55_10.asm', '6750', 'call far 232A:06E5'),
    ('seg_1B55_10.asm', '6755', 'or al, al'),
    ('seg_1B55_10.asm', '6757', 'jne 0x675b'),
    ('seg_1B55_10.asm', '6759', 'jmp 0x6786'),
    ('seg_1B55_10.asm', '675B', 'lea di, [bp - 0x100]'),
    ('seg_1B55_10.asm', '675F', 'push ss'),
    ('seg_1B55_10.asm', '6760', 'push di'),
    ('seg_1B55_10.asm', '6761', 'push word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6764', 'push cs'),
    ('seg_1B55_10.asm', '6765', 'call 0x44dc'),
    ('seg_1B55_10.asm', '6768', 'mov di, 0x66c6'),
    ('seg_1B55_10.asm', '676B', 'push cs'),
    ('seg_1B55_10.asm', '676C', 'push di'),
    ('seg_1B55_10.asm', '676D', 'call far 26C9:0BD2'),
    ('seg_1B55_10.asm', '6772', 'call far 24BC:0702'),
    ('seg_1B55_10.asm', '6777', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1B55_10.asm', '677B', 'les di, ptr [0xd7be]'),
    ('seg_1B55_10.asm', '677F', 'add di, ax'),
    ('seg_1B55_10.asm', '6781', 'mov byte ptr es:[di + 0xd], 2'),
    ('seg_1B55_10.asm', '6786', 'leave'),
    ('seg_1B55_10.asm', '6787', 'retf 2'),
    ('seg_0AB9_19.asm', 'C50C', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_19.asm', 'C50F', 'shl ax, 3'),
    ('seg_0AB9_19.asm', 'C512', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_19.asm', 'C516', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C518', 'cmp byte ptr es:[di + 7], 0'),
    ('seg_0AB9_19.asm', 'C51D', 'jne 0xc523'),
    ('seg_0AB9_19.asm', 'C51F', 'mov byte ptr [bp - 0xa], 0'),
    ('seg_0AB9_19.asm', 'C523', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_0AB9_19.asm', 'C527', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_19.asm', 'C52B', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C52D', 'cmp byte ptr es:[di + 0xd], 2'),
    ('seg_0AB9_19.asm', 'C532', 'jne 0xc53a'),
    ('seg_0AB9_19.asm', 'C534', 'mov byte ptr [bp - 8], 0'),
    ('seg_0AB9_19.asm', 'C538', 'jmp 0xc53e'),
    ('seg_0AB9_19.asm', 'C53A', 'mov byte ptr [bp - 7], 0'),
    ('seg_0AB9_19.asm', 'C53E', 'mov word ptr [bp - 0xc], 2'),
    ('seg_0AB9_19.asm', 'C543', 'jmp 0xc548'),
    ('seg_0AB9_19.asm', 'C545', 'inc word ptr [bp - 0xc]'),
    ('seg_0AB9_19.asm', 'C548', 'cmp word ptr [bp - 0xc], 5'),
    ('seg_0AB9_19.asm', 'C54C', 'je 0xc568'),
    ('seg_0AB9_19.asm', 'C54E', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_19.asm', 'C551', 'shl ax, 3'),
    ('seg_0AB9_19.asm', 'C554', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_19.asm', 'C558', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C55A', 'cmp byte ptr es:[di + 1], 0x12'),
    ('seg_0AB9_19.asm', 'C55F', 'jae 0xc568'),
    ('seg_0AB9_19.asm', 'C561', 'mov di, word ptr [bp - 0xc]'),
    ('seg_0AB9_19.asm', 'C564', 'mov byte ptr [bp + di - 0xb], 0'),
    ('seg_0AB9_19.asm', 'C568', 'cmp word ptr [bp - 0xc], 6'),
    ('seg_0AB9_19.asm', 'C56C', 'jne 0xc545'),
    ('seg_0AB9_19.asm', 'C56E', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_0AB9_19.asm', 'C572', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_19.asm', 'C576', 'add di, ax'),
    ('seg_0AB9_19.asm', 'C578', 'cmp byte ptr es:[di + 0xd], 3'),
    ('seg_0AB9_19.asm', 'C57D', 'jne 0xc583'),
    ('seg_0AB9_19.asm', 'C57F', 'mov byte ptr [bp - 4], 0'),
    ('seg_0AB9_19.asm', 'C583', 'mov di, 0x6322'),
    ('seg_0AB9_19.asm', 'C717', 'mov al, byte ptr [0xcd4]'),
    ('seg_0AB9_19.asm', 'C71A', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'C71C', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'C71E', 'cmp byte ptr [bp + di - 0xb], 0'),
    ('seg_0AB9_19.asm', 'C722', 'jne 0xc727'),
    ('seg_0AB9_19.asm', 'C724', 'jmp 0xc7b9'),
    ('seg_0AB9_19.asm', 'C727', 'mov al, byte ptr [0xcd4]'),
    ('seg_0AB9_19.asm', 'C72A', 'cmp al, 1'),
    ('seg_0AB9_19.asm', 'C72C', 'jne 0xc741'),
    ('seg_0AB9_19.asm', 'C72E', 'push word ptr [bp + 6]'),
    ('seg_0AB9_19.asm', 'C731', 'cmp byte ptr [0xde8a], 0x72'),
    ('seg_0AB9_19.asm', 'C736', 'mov al, 0'),
    ('seg_0AB9_19.asm', 'C738', 'jne 0xc73b'),
    ('seg_0AB9_19.asm', 'C73A', 'inc ax'),
    ('seg_0AB9_19.asm', 'C73B', 'push ax'),
    ('seg_0AB9_19.asm', 'C73C', 'call 0xabd9'),
    ('seg_0AB9_19.asm', 'C73F', 'jmp 0xc7b9'),
    ('seg_0AB9_19.asm', 'C741', 'cmp al, 2'),
    ('seg_0AB9_19.asm', 'C743', 'jne 0xc74d'),
    ('seg_0AB9_19.asm', 'C745', 'push word ptr [bp + 6]'),
    ('seg_0AB9_19.asm', 'C748', 'call 0xac52'),
    ('seg_0AB9_19.asm', 'C74B', 'jmp 0xc7b9'),
    ('seg_0AB9_19.asm', 'C74D', 'cmp al, 3'),
    ('seg_0AB9_19.asm', 'C74F', 'jne 0xc75b'),
    ('seg_0AB9_19.asm', 'C751', 'push word ptr [bp + 6]'),
    ('seg_0AB9_19.asm', 'C754', 'call far 1B55:66EE'),
    ('seg_0AB9_19.asm', 'C759', 'jmp 0xc7b9'),
    ('seg_0AB9_19.asm', 'D070', 'cmp al, 0x53'),
    ('seg_0AB9_19.asm', 'D072', 'jne 0xd098'),
    ('seg_0AB9_19.asm', 'D074', 'mov al, byte ptr [0x37e]'),
    ('seg_0AB9_19.asm', 'D077', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'D079', 'shl ax, 1'),
    ('seg_0AB9_19.asm', 'D07B', 'mov dx, ax'),
    ('seg_0AB9_19.asm', 'D07D', 'mov al, byte ptr [bp - 9]'),
    ('seg_0AB9_19.asm', 'D080', 'xor ah, ah'),
    ('seg_0AB9_19.asm', 'D082', 'mov di, ax'),
    ('seg_0AB9_19.asm', 'D084', 'shl di, 2'),
    ('seg_0AB9_19.asm', 'D087', 'les di, ptr [bp + di - 0xc]'),
    ('seg_0AB9_19.asm', 'D08A', 'add di, dx'),
    ('seg_0AB9_19.asm', 'D08C', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_19.asm', 'D090', 'call far 1B55:66EE'),
    ('seg_0AB9_19.asm', 'D095', 'jmp 0xd11f'),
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


CALL_SITES = [('seg_0AB9_19.asm', 'C754'), ('seg_0AB9_19.asm', 'D090')]       # the menu's item 3 and the Players screen's key S
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names `1B55:66EE` (a far call, a jump, a pointer): exactly the two the finding names."""
    found = []
    for path in sorted(CODE.glob('seg_*.asm')):
        for line in path.read_text().splitlines():
            m = OPERAND.match(line)
            if m and re.search(r'1B55:66EE\b', m.group(2)):
                found.append((path.name, m.group(1)))
    expected = CALL_SITES if sites is None else sites
    return [] if sorted(found) == sorted(expected) else [f'66EE is called at {found}, the finding says {expected}']


FUZZ = [(1, 200)]
IDS = [1, 7, 255, 256, 700]


def random_case(rng):
    pid = rng.choice([0] + IDS)
    p8 = {k: bytes([rng.randrange(256), rng.choice([0, 16, 17, 18, 19, 30, 255]), 0, 0, 0, 0, 0, 0]) for k in IDS}
    p8[0] = bytes(8)
    p15 = {k: bytes([rng.randrange(256)] * 13 + [rng.choice([0, 1, 2, 2, 3, 255]), rng.randrange(256)]) for k in IDS}
    p15[0] = bytes(15)
    return {'p8': p8, 'p15': p15}, pid, [rng.choice([0, 1, 2, 255]) for _ in range(2)]


def sell_problems(model=MODEL, cases=None):
    problems = []
    for n, (state, pid, answers) in enumerate(cases if cases is not None else [random_case(random.Random(seed * 7919 + k)) for seed, count in FUZZ for k in range(count)]):
        out = ORACLE.sell(pid, state, answers)
        if 'error' in out:
            problems.append(f'case {n}: the machine stopped: {out["error"]}')
            continue
        try:
            events, mark = model.sell(state, pid, list(answers))
        except Exception as error:
            problems.append(f'case {n}: the model failed: {error!r}')
            continue
        if out['events'] != events:
            problems.append(f'case {n}: events {out["events"]} != model {events}')
        for k in state['p15']:
            want = state['p15'][k][0xD] if k != pid else mark
            if out['p15'][15 * k + 0xD] != want:
                problems.append(f'case {n}: the mark of {k} is {out["p15"][15 * k + 0xD]}, the model says {want}')
                break
        if pid == 0 and out['p15'][0xD] != 0:
            problems.append(f'case {n}: the machine marked player 0')
    return problems


def named(age, mark):
    return {'p8': {0: bytes(8), 7: bytes([5, age, 0, 0, 0, 0, 0, 0])}, 'p15': {0: bytes(15), 7: bytes([0] * 13 + [mark, 0])}}


CLAIMS = [      # (name, age, mark, pid, the answers, the events, the mark afterwards)
    ('an adult not on the market, the question answered yes: the market', 30, 0, 7, [1], ['begin', 'name', 'join', 'ask', 'name', 'join', 'notice'], 2),
    ('the question answered no: nothing changes', 30, 0, 7, [0], ['begin', 'name', 'join', 'ask'], 0),
    ('18 is old enough', 18, 0, 7, [1], ['begin', 'name', 'join', 'ask', 'name', 'join', 'notice'], 2),
    ('17 is a youth: the message "You can\'t sell youth players", nothing asked', 17, 0, 7, [1], ['notice'], 0),
    ('already on the market (2): nothing, not even a question', 30, 2, 7, [1], [], 2),
    ('a mark of 1 or 3 is not the market: the question is asked and 2 is written', 30, 3, 7, [1], ['begin', 'name', 'join', 'ask', 'name', 'join', 'notice'], 2),
    ('player 0: nothing', 30, 0, 0, [1], [], 0),
]


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, age, mark, pid, answers, events, after in (CLAIMS if claims is None else claims):
        state = named(age, mark)
        got, got_mark = model.sell(state, pid, list(answers))
        if [e[0] for e in got] != events or (got_mark != after and pid):
            problems.append(f'{name}: the model gives {[e[0] for e in got]}, {got_mark}; the claim is {events}, {after}')
        out = ORACLE.sell(pid, state, answers)
        if [e[0] for e in out['events']] != events or (pid and out['p15'][15 * 7 + 0xD] != after):
            problems.append(f'{name}: the machine code gives {[e[0] for e in out["events"]]}, {out["p15"][15 * 7 + 0xD]}')
        problems += [f'{name}: {p}' for p in sell_problems(model, [(state, pid, answers)])]
    return problems


def build_record():
    cases = [random_case(random.Random(seed * 7919 + k)) for seed, count in FUZZ for k in range(count)]
    marked = asked = refused = 0
    for state, pid, answers in cases:
        events, mark = MODEL.sell(state, pid, list(answers))
        asked += any(e[0] == 'ask' for e in events)
        refused += events == [('notice',)]
        marked += bool(pid) and mark == 2 and state['p15'][pid][0xD] != 2
    return {'schema': 'sell/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': len(cases),
            'asked': asked, 'refused_youth': refused, 'newly_marked': marked, 'call_sites': [f'{n} {a}' for n, a in CALL_SITES]}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + sell_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T335 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T335 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the two call sites as stated, {rec["cases"]} random cases ({rec["asked"]} asked, {rec["refused_youth"]} youths refused, '
          f'{rec["newly_marked"]} newly marked) against the machine code, {len(CLAIMS)} named claims, the record')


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
