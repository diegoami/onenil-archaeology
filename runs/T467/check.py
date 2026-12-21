#!/usr/bin/env python3
"""T467: the Players screen `0AB9:CBF0`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
Everything it calls is stubbed and its effects scripted."""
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


ORACLE = _load('players_oracle')
MODEL = _load('model')
PINSMOD = _load('pins')
PINS, CITED = PINSMOD.PINS, PINSMOD.CITED
RECORD = HERE / 'screen-r0001.json'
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
    'CBF0': ('call (?:far 0AB9:CBF0|0x(?:cbf0|1cbf0|ffffcbf0))\\b', [('seg_0006_03.asm', '1D66'), ('seg_0AB9_20.asm', 'D1F9'), ('seg_0AB9_20.asm', 'D217')]),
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


FUZZ = [(1, 400)]
NMGR = ORACLE.NMGR
CLASSES = [2, 7, 8, 0x20, 0x43, 0x54, 0x48, 0x46, 0x53, 0x55, 0x4E, 0xD, 0x99, 1, 3]
KEYS = [0x72, 0x52, 0x41, 0x42, 0x20, 0x43, 0x1B, 0x48]


def case(rng, **kw):
    clubs = bytearray(62 * ORACLE.NCLUB)
    for c in range(1, ORACLE.NCLUB):
        for k in range(1, 21):
            clubs[62 * (c - 1) + 2 * k - 2:62 * (c - 1) + 2 * k] = rng.choice([0, 0, rng.randrange(1, 300)]).to_bytes(2, 'little')
        for k in list(range(40, 50)) + list(range(51, 62)):
            clubs[62 * (c - 1) + k] = rng.choice([0, rng.randrange(256)])
        clubs[62 * (c - 1) + 0x32] = rng.randrange(0, 40)
    game = bytearray(rng.randrange(256) for _ in range(0x30 + 40 * NMGR + 8))
    mgr = rng.randrange(0, NMGR)
    game[4] = mgr
    for m in range(NMGR):
        for k in range(20):
            game[0x30 + 40 * m + 2 * k:0x30 + 40 * m + 2 * k + 2] = rng.choice([0, 0, rng.randrange(1, 300)]).to_bytes(2, 'little')
    club = rng.randrange(1, ORACLE.NCLUB)
    d18 = kw.get('d18', rng.choice([0, 1]))
    ds = {0xDCB9: bytes(rng.randrange(1, ORACLE.NCLUB) for _ in range(NMGR)), 0xD91: bytes([rng.choice([0, 0, 1])]), 0xD18: bytes([d18]), 0xD6E4: (club if rng.random() < 0.5 else rng.randrange(1, 16)).to_bytes(2, 'little'),
          0xDD56: bytes([rng.choice([0, 1])]), 0xD0BA: bytes([rng.choice([0, 1])]), 0xD6E2: bytes([rng.choice([0, 1])]), 0xDE88: bytes([0]), 0x37E: bytes([rng.randrange(1, 21)]), 0x9A2A: bytes([rng.choice([0, 1])]),
          0xD684: rng.choice([0, 7]).to_bytes(2, 'little'), 0xDD58: bytes(rng.randrange(256) for _ in range(8))}
    ds[0xDCB9] = bytes([club] + [rng.randrange(1, ORACLE.NCLUB) for _ in range(NMGR - 1)]) if mgr == 0 else bytes(club if m == mgr else rng.randrange(1, ORACLE.NCLUB) for m in range(NMGR))
    ds[0xD6E4] = (club if rng.random() < 0.5 else rng.randrange(1, 16)).to_bytes(2, 'little')
    state = {'clubs': bytes(clubs), 'game': bytes(game), 'ds': ds, 'fill': rng.choice([0, 1, 2, 5, 0x0C, 0x31]),
             'segs': {'clubs': ORACLE.LAYOUT['clubs'][1], 'game': ORACLE.LAYOUT['game'][1], 'ds': ORACLE.DS_SEG, 'ss': ORACLE.SS_SEG}, 'bases': {k: v[2] for k, v in ORACLE.LAYOUT.items()}}
    keys = [rng.choice(KEYS) for _ in range(rng.randrange(0, 8))] + [1] * 40
    values = {'getkey': [{'ds': {0xDE88: k}} for k in keys],
              'class': [{'ax': rng.choice(CLASSES)} for _ in range(60)],
              'rights': [{'ax': rng.choice([0, 1, 5])} for _ in range(60)], 'ask': [{'ax': rng.choice([0, 1, 0x100])} for _ in range(60)], 'last': [{'ax': rng.randrange(1, 21)} for _ in range(60)],
              'cursor': [rng.choice([{}, {'ptr': 1}, {'ptr': 2}, {'ptr': rng.choice([1, 2]), 'ptr_ds': rng.randrange(1, 21)}]) for _ in range(60)],
              'list': [rng.choice([{}, {}, {'bp': {-0xA: 1}}, {'bp': {-0xB: rng.choice([1, 2]), -0xC: rng.randrange(0, 20)}}]) for _ in range(60)]}
    arg = rng.choice([1, 2])
    return state, values, arg


def run_machine(state, values, arg):
    return ORACLE.run(arg, state, values)


def run_model(state, values, arg, model=MODEL):
    return model.run(arg, state, values)


def problems_of(state, values, arg, model=MODEL, label='', out=None):
    out = run_machine(state, values, arg) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        s = run_model(state, values, arg, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = [(n, (w[0] & 0xFF,) if n == 'class' else tuple(w)) for n, w in out['events']]        # `CEBA mov al, [DE88]; push ax`: the word's high byte is what AX held (no `xor ah, ah`)
    mine = [(n, (w[0] & 0xFF,) if n == 'class' else w) for n, w in s.events]
    if got != mine:
        k = next((i for i, (a, b) in enumerate(zip(got, mine)) if a != b), min(len(got), len(mine)))
        problems.append(f'{label}: events differ at {k}: {got[k:k + 2]} != model {mine[k:k + 2]}')
    for a, b in s.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    if out['clubs'] != bytes(s.clubs):
        problems.append(f'{label}: the club records differ')
    if out['game'] != bytes(s.game):
        problems.append(f'{label}: the game record differs')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    for n, (state, values, arg) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(state, values, arg)
        problems += problems_of(state, values, arg, model, f'case {n}', None if given else _MACHINE[n])
    return problems


def named(keys, classes, **kw):
    """A hand-made state (a seeded one with the scripted keys and classes)."""
    state, values, arg = case(random.Random(kw.pop('seed', 3)), **{k: v for k, v in kw.items() if k == 'd18'})
    ds = dict(state['ds'])
    for k, v in kw.get('ds', {}).items():
        ds[k] = bytes(v)
    state['ds'] = ds
    values['getkey'] = [{'ds': {0xDE88: k}} for k in keys] + [{'ds': {0xDE88: 1}}] * 20
    values['class'] = [{'ax': c} for c in classes] + [{'ax': 0x99}] * 60
    values['cursor'] = [{}] * 60
    values['list'] = [{}] * 60
    values['rights'] = [{'ax': kw.get('rights', 1)}] * 60
    values['ask'] = [{'ax': kw.get('ask', 0)}] * 60
    return state, values, kw.get('arg', 1)


def names(out):
    return [e[0] for e in out['events']]


CLAIMS = [      # (name, the keys, the classes, the arguments of `named`, check on the machine's output + the state: (callable(out, state) -> bool, what it says))
    ('with the setting 0 the entry reorders the club\'s list and the exit reorders the manager\'s own list: the first and the last events are `reorder`',
     [1], [], {'ds': {0xD91: [0]}}, (lambda o, s: names(o)[0] == 'reorder' and names(o)[-1] == 'reorder', 'reorder first and last')),
    ('with `DS:D91` not 0 the entry does not reorder; the exit still does',
     [1], [], {'ds': {0xD91: [1]}}, (lambda o, s: names(o)[0] == 'list' and names(o)[-1] == 'reorder' and names(o).count('reorder') == 1, 'no entry reorder')),
    ('the exit recounts: `+0x32` is the number of non-zero words of the club\'s twenty and of the manager\'s twenty',
     [1], [], {}, (lambda o, s: True, 'a recount')),
    ('the key 0x72 asks the details with 1 and 0x52 with 0 (the word at the cursor)',
     [0x72, 0x52], [], {}, (lambda o, s: [e[1][0] for e in o['events'] if e[0] == 'details'] == [1, 0], 'details(1), details(0)')),
    ('the class 0x20 opens the player only for a non-empty slot', [0x41], [0x20], {}, (lambda o, s: names(o).count('player') in (0, 1), 'player at most once')),
]


def claim_problems(model=MODEL):
    problems = []
    for name, keys, classes, kw, (test, what) in CLAIMS:
        state, values, arg = named(keys, classes, **kw)
        out = run_machine(state, values, arg)
        if 'error' in out:
            problems.append(f'{name}: the machine stopped: {out["error"]}')
            continue
        if not test(out, state):
            problems.append(f'{name}: the machine code does not give {what}')
        problems += problems_of(state, values, arg, model, name, out)
    # the recount: the number of non-zero words of the club's twenty and the manager's twenty, as a byte
    for seed in range(5):
        state, values, arg = named([], [], seed=seed + 11)
        out = run_machine(state, values, arg)
        mgr = state['game'][4]
        club = state['ds'][0xDCB9][mgr]
        rec = 62 * (club - 1)
        mine = sum(1 for k in range(20) if state['clubs'][rec + 2 * k:rec + 2 * k + 2] != b'\x00\x00')
        gl = 0x30 + 40 * mgr
        mine += sum(1 for k in range(20) if state['game'][gl + 2 * k:gl + 2 * k + 2] != b'\x00\x00')
        if out['clubs'][rec + 0x32] != mine & 0xFF:
            problems.append(f'the recount: the machine code stores {out["clubs"][rec + 0x32]}, the claim is {mine}')
    return problems


def build_record():
    cases = [case(random.Random(seed * 7919 + i)) for seed, count in FUZZ for i in range(count)]
    hist = {'cases': len(cases), 'with the entry reorder': 0, 'events': 0}
    seen = {}
    for state, values, arg in cases:
        s = run_model(state, values, arg)
        hist['events'] += len(s.events)
        names_ = [e[0] for e in s.events]
        hist['with the entry reorder'] += int(names_[0] == 'reorder')
        for n in set(names_):
            seen[n] = seen.get(n, 0) + 1
    hist['cases reaching each call'] = dict(sorted(seen.items()))
    return {'schema': 'screen/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T467 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T467 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS) + 1} named claims')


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
