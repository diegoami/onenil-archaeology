#!/usr/bin/env python3
"""T483: the domestic cups' draw helpers `06E8:0C68`, `0CD0`, `0DCC` and the European cups' draws `120B` and `1384`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
The callees other than `24BC:0203` and `0222` are stubbed and their answers and effects scripted."""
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
    spec = importlib.util.spec_from_file_location(f't459_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('draws_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'draws-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'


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
    problems = []
    for (seg, address), (name, sha, count) in (PINS if pins is None else pins).items():
        body = routine_lines(read(name), address)
        if body is None:
            problems.append(f'{seg}:{address} is not in {name}')
        elif len(body) != count or hashlib.sha256('\n'.join(body).encode()).hexdigest() != sha:
            problems.append(f'{seg}:{address} in {name} changed')
    for name, address, text in (CITED if cited is None else cited):
        found = [re.sub(r'^[0-9A-F]{4}  (?:[0-9A-F]{2} )+\s*', '', line).strip() for line in read(name).splitlines() if line.startswith(address + '  ')]
        if found != [text]:
            problems.append(f'{name} {address}: {found} is not {text!r}')
    return problems


CALL_SITES = {      # the pattern of the operand, the call sites
    '0C68': ('call 0x(?:c68|1c68|ffffc68)\\b', [('seg_06E8_02.asm', '0DD8')]),
    '0CD0': ('call 0x(?:cd0|1cd0|ffffcd0)\\b', [('seg_06E8_02.asm', '0DF2'), ('seg_06E8_02.asm', '0E02')]),
    '0DCC': ('call 0x(?:dcc|1dcc|ffffdcc)\\b', [('seg_06E8_02.asm', '0F88'), ('seg_06E8_02.asm', '0FCA'), ('seg_06E8_02.asm', '1029')]),
    '120B': ('call 0x(?:120b|1120b|ffff120b)\\b', [('seg_06E8_02.asm', '1491')]),
    '1384': ('call far 06E8:1384\\b', [('seg_01EF_07.asm', '4A9D'), ('seg_01EF_07.asm', '4AA7'), ('seg_01EF_07.asm', '4AB1'), ('seg_01EF_07.asm', '4E0A')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems


FUZZ = [(1, 300)]
KINDS = ('collect', 'pick', 'domestic', 'groups', 'european')
ENTRY = {'collect': 0x0C68, 'pick': 0x0CD0, 'domestic': 0x0DCC, 'groups': 0x120B, 'european': 0x1384}
OUTER, MIDDLE, FRAME = ORACLE.OUTER, ORACLE.MIDDLE, ORACLE.FRAME
BASES = {k: v[2] for k, v in ORACLE.LAYOUT.items()}
BYTE_WORDS = {'draw': (1,), 'pair': (1, 3, 4), 'screen': (1,), 'f34b1': (0,)}          # the kind and club words: the high byte is what AX held (`mov al, [bp + 6]; push ax`)


def case(kind, rng):
    nc = ORACLE.NC
    game = bytearray(rng.randrange(256) for _ in range(0x100))
    game[3] = rng.choice([0, 1, 2, 3])
    cal = bytearray(rng.choice([0, 0, 3, 6, 7, 8, rng.randrange(256)]) for _ in range(174 * nc))
    recs = bytearray(62 * nc)
    for c in range(1, nc):
        recs[62 * (c - 1) + 0x38] = rng.choice([0, 1, 2, 3, 4])
    tab = bytes(rng.randrange(1, 0x40) for _ in range(0x100))
    lst = bytes(rng.choice([0, rng.randrange(1, nc), rng.randrange(1, nc)]) for _ in range(0xB0))
    ds = {0xD7D6: lst, 0xD4FB: bytes(rng.randrange(0, nc) for _ in range(0x120)), 0x2D6: bytes([0]), 0xDCA5: bytes(rng.randrange(1, nc) for _ in range(0x18)),
          0x328: bytes(rng.choice([0, 0, 0, rng.randrange(1, 12)]) for _ in range(0x20)), 0xA25B: bytes(rng.randrange(1, 60) for _ in range(0x20))}
    counting = rng.random() < 0.5                        # whether `0C23` raises the entrants' count (else the draws go on to the end)
    dens = rng.choice([0.0, 0.01, 0.03, 0.05, 0.08])        # the share of the clubs `1ADA` accepts (the group draw keeps eight)
    state = {'game': bytes(game), 'calendar': bytes(cal), 'recs': bytes(recs), 'tab': tab, 'ds': ds, 'fill': rng.choice([0, 0, 1]), 'bases': BASES}
    frame = {OUTER - 6: rng.choice([0, 3, 0x1F, 0x20, 0x21, rng.randrange(0x30)] if counting else [0, 0, 3, 0x10]).to_bytes(2, 'little'), OUTER - 8: bytes(2), MIDDLE + 4: OUTER.to_bytes(2, 'little'),
             OUTER - 0xB9: bytes(rng.choice([0, 0, 1]) for _ in range(0xB0)), OUTER - 0x139: bytes(rng.randrange(0, 0x30) for _ in range(0x80))}
    state['frame'] = frame
    values = {'random': [rng.randrange(0, 0x61) for _ in range(400)], 'allowed': [{'ax': rng.choice([0, 0, 1, 0x100])} for _ in range(400)],
              'add': [{'ss': ({OUTER - 6: rng.randrange(0, 0x24)} if counting else {}) | {OUTER + rng.randrange(1, nc) - 0xB9: rng.choice([0, 1]), OUTER + rng.randrange(1, 0x40) - 0x139: rng.choice([0x1F, 0x20, 0x21, 5, 0])}} for _ in range(400)],
              'f1ada': [{'ax': rng.choice([1, 0x100]) if rng.random() < dens else 0} for _ in range(300)], 'second': [{'ax': rng.randrange(0, 60)} for _ in range(300)]}
    values['random'] = [{'ax': v} for v in values['random']]
    args = ()
    if kind == 'collect':
        args = (rng.randrange(0, 5),)
    elif kind == 'pick':
        args = (rng.choice([0, 5, 0x10, 0x20, 0x30]),)
        ds[0xD4FB] = bytes(rng.randrange(0, nc) for _ in range(0x100))
    elif kind == 'domestic':
        args = (rng.randrange(0, 5), rng.choice([0x10, 0x20, 0x28]))        # (kind, level)
    elif kind == 'groups':
        for c in range(1, nc):
            at = 174 * c + 3 * 0x14 - 177
            if rng.random() < 0.8:
                cal[at:at + 2] = bytes([6 if rng.random() < 0.8 else 7, rng.randrange(1, nc)])
        state['calendar'] = bytes(cal)
        values['random'] = [{'ax': rng.randrange(0, 9)} for _ in range(40)]
    else:
        week = rng.choice([0x14, 0x1B, 0x27, 0x30, 0x14, 0x1B, 0x27, 0x30, 5, 0x31])
        k = rng.choice([6, 7, 8, 6, 7, 8])
        args = (week, k)
        n = rng.choice([0, 1, 2, 5, 8])
        values['survivors'] = [{'ss': {0xFFE4: n & 255, 0xFFE5: n >> 8}}] * 4
        for c in range(1, nc):
            at = 174 * c + 3 * week - 177
            if rng.random() < 0.6:
                cal[at + 1:at + 3] = bytes([rng.randrange(1, nc), rng.choice([0x10, 0x00, 0x01, 0x11, 0x20])])
        state['calendar'] = bytes(cal)
    return kind, state, values, args


def run_machine(kind, state, values, args):
    if kind == 'collect':
        a, near = [args[0], OUTER], True
    elif kind == 'pick':
        a, near = [args[0], MIDDLE], True
    elif kind == 'domestic':
        a, near = [args[0], args[1], OUTER], True
    elif kind == 'groups':
        a, near = [FRAME], True
    else:
        a, near = [args[0], args[1]], False
    drop = ('group_draw',) if kind == 'groups' else ()
    return ORACLE.call((0x06E8, ENTRY[kind]), a, state, values, near=near, drop=drop)


def run_model(kind, state, values, args, model=MODEL):
    r = model.Run(state, values)
    if kind == 'collect':
        model.collect(r, OUTER, args[0])
    elif kind == 'pick':
        model.pick(r, OUTER, args[0])
    elif kind == 'domestic':
        model.domestic(r, OUTER, args[1], args[0])
    elif kind == 'groups':
        model.groups(r, FRAME)
    else:
        model.european(r, args[0], args[1])
    return r


def norm(events):
    out = []
    for n, w in events:
        w = tuple(w)
        for i in BYTE_WORDS.get(n, ()):
            if len(w) > i:
                w = w[:i] + (w[i] & 0xFF,) + w[i + 1:]
        out.append((n, w))
    return out


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        r = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got, mine = norm(out['events']), norm(r.events)
    if got != mine:
        k = next((i for i, (a, b) in enumerate(zip(got, mine)) if a != b), min(len(got), len(mine)))
        problems.append(f'{label}: events differ at {k}: {got[k:k + 2]} != model {mine[k:k + 2]}')
    for a, b in r.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    if out['game'] != bytes(r.arr['game']):
        problems.append(f'{label}: the game record differs')
    if kind in ('pick', 'domestic'):
        for at, b in r.stack.items():
            if OUTER - 0x139 <= at < OUTER + 0x10 and out['mem'][at] != b:
                problems.append(f'{label}: the stack byte {at:#x} is {out["mem"][at]:02x}, the model says {b:02x}')
                break
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 5 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values, args) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values, args)
        problems += problems_of(kind, state, values, args, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def names(out):
    return [e[0] for e in out['events']]


def named(kind, **kw):
    _, state, values, args = case(kind, random.Random(kw.pop('seed', 4)))
    return kind, state, values, args


def claim_problems(model=MODEL):
    problems = []
    # the European cups: week 0x1B of kind 6 is the group draw, any other week of kind 6 but 0x14 the final; kind 6 does not collect survivors there
    for week, kindc, want in ((0x1B, 6, ['group_draw', 'screen']), (0x39, 6, ['final', 'screen']), (0x14, 6, ['survivors', 'draw'])):
        kind, state, values, args = case('european', random.Random(3))
        state['game'] = bytes(state['game'][:3]) + bytes([0]) + bytes(state['game'][4:])
        out = run_machine(kind, state, values, (week, kindc))
        if names(out)[:len(want)] != want:
            problems.append(f'week {week:#x} of kind {kindc}: {names(out)[:4]}, the claim is {want}')
        problems += problems_of(kind, state, values, (week, kindc), model, f'week {week:#x} kind {kindc}', out)
    # a group draw makes 2 x (number of non-zero fixtures) pair calls and pays the eight clubs
    kind, state, values, args = case('groups', random.Random(5))
    out = run_machine(kind, state, values, args)
    fixtures = sum(1 for a in range(1, 5) for b in range(1, 5) if out['ds'][0x327 + 4 * a + b])
    if names(out).count('pair') != 2 * fixtures or names(out).count('f4b1c') != 8:
        problems.append(f'the group draw: {names(out).count("pair")} pair calls for {fixtures} fixtures, {names(out).count("f4b1c")} payments')
    # the domestic draw: after the picks, `08A3(0, kind, 10, 0x20)` then the second legs (week 12) of the clubs whose week-10 venue nibble is 0
    kind, state, values, args = case('domestic', random.Random(6))
    out = run_machine(kind, state, values, args)
    if ('draw', (0, args[0] & 0xFF, 0xA, 0x20)) not in norm(out['events']):
        problems.append('the domestic draw does not call the draw with (0, kind, 10, 0x20)')
    problems += problems_of(kind, state, values, args, model, 'the domestic draw', out)
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 5 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'adds': 0, 'picks that allowed': 0, 'pair calls': 0, 'european weeks': {}}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        r = run_model(kind, state, values, args)
        names_ = [e[0] for e in r.events]
        hist['adds'] += names_.count('add')
        hist['picks that allowed'] += names_.count('allowed')
        hist['pair calls'] += names_.count('pair')
        if kind == 'european':
            key = f'{args[0]:#x}:{args[1]}'
            hist['european weeks'][key] = hist['european weeks'].get(key, 0) + 1
    hist['european weeks'] = dict(sorted(hist['european weeks'].items()))
    return {'schema': 'draws/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T483 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T483 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), 5 groups of named claims')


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
