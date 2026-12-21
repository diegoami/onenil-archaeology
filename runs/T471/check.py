#!/usr/bin/env python3
"""T471: the new game's main menu loop `0006:1B52`, the page-keys screen `0006:0F7B` and the upper-caser `26C9:1986`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn.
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
RECORD = HERE / 'menu-r0001.json'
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
    '1B52': ('call far 0006:1B52\\b', [('seg_0000_01.asm', '0048')]),
    '0F7B': ('call 0x(?:f7b|1f7b|fffff7b)\\b', [('seg_0006_02.asm', '166E'), ('seg_0006_03.asm', '1E51')]),
    '1986': ('call far 26C9:1986\\b', [('seg_0006_01.asm', '00CC'), ('seg_0006_01.asm', '090C'), ('seg_0006_03.asm', '1CC0'), ('seg_01EF_05.asm', '3A3F'), ('seg_01EF_05.asm', '3A50'), ('seg_01EF_07.asm', '496F'), ('seg_06E8_05.asm', '309A'), ('seg_06E8_05.asm', '3870'), ('seg_0AB9_13.asm', '793A'), ('seg_0AB9_18.asm', 'BA09'), ('seg_0AB9_19.asm', 'C67C'), ('seg_0AB9_19.asm', 'CEBE'), ('seg_0AB9_20.asm', 'D846'), ('seg_0AB9_21.asm', 'E1C8'), ('seg_1B55_03.asm', '1E6D'), ('seg_232A_01.asm', '074D'), ('seg_232A_02.asm', '0A76'), ('seg_232A_02.asm', '0CDF'), ('seg_232A_02.asm', '0D0C'), ('seg_24BC_01.asm', '07E8')]),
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


FUZZ = [(1, 600)]
KINDS = ('menu', 'pages', 'upper')
MENU_KEYS = [2, 2, 2, 2, 0x20, 0xD2, 0xCF, 0xD, 0x54, 0x74, 0x41, 0x1B]
PAGE_KEYS = [0xB, 0xC, 9, 0xA, 2, 0x41, 0x50, 0x1B]
SEGS = {'game': ORACLE.LAYOUT['game'][1], 'ds': ORACLE.DS_SEG, 'ss': ORACLE.SS_SEG, 'table': ORACLE.LAYOUT['table'][1]}
BASES = {'game': ORACLE.LAYOUT['game'][2], 'table': ORACLE.LAYOUT['table'][2]}
ENTRY = {'menu': (0x0006, 0x1B52), 'pages': (0x0006, 0x0F7B), 'upper': (0x26C9, 0x1986)}


def case(kind, rng, **kw):
    game = bytearray(rng.randrange(256) for _ in range(0x100))
    game[3] = rng.choice([0, 1])
    game[4] = rng.choice([0, 1, 2, 2, 3]) if kind == 'menu' else rng.randrange(0, ORACLE.NMGR)
    game[0xF4] = rng.choice([0, 1])
    game[0] = rng.randrange(0, 60)
    table = bytearray(ORACLE.SPAN * ORACLE.NMGR + 0x400)
    if kind == 'pages':
        for _ in range(rng.choice([0, 0, 1, 2, rng.randrange(0, 40)])):
            at = rng.randrange(0, len(table) - 2)
            table[at:at + 2] = rng.randrange(1, 65536).to_bytes(2, 'little')
        for _ in range(rng.randrange(0, 3)):                # a row at the ends of the scan (the rows 1 ... 0x1F4)
            at = game[4] * ORACLE.SPAN + rng.choice([1, 2, 3, 0x1F2, 0x1F3, 0x1F4, 0x1F5, rng.randrange(1, 0x1F4)]) * 0x12 - 0x232B
            if 0 <= at < len(table) - 2:
                table[at:at + 2] = rng.randrange(1, 65536).to_bytes(2, 'little')
    ds = {0xDCB9: bytes(rng.choice([0, 0, rng.randrange(1, 20)]) for _ in range(256 if kind == 'menu' else 4)), 0xE0: bytes([rng.randrange(1, 0x13)]), 0xDE88: bytes([0]), 0xDD58: bytes(rng.randrange(256) for _ in range(8))}
    state = {'game': bytes(game), 'table': bytes(table), 'ds': ds, 'fill': rng.choice([0, 1, 7, 0x55]), 'segs': SEGS, 'bases': BASES}
    if kind == 'menu':
        steps = [{'ds': {0xE0: rng.randrange(1, 0x13), 0xDE88: rng.choice(MENU_KEYS)}} for _ in range(rng.randrange(1, 6))]
        steps[-1] = dict(steps[-1], halt=True)
        values = {'menu': steps, 'cost': [{'ax': rng.randrange(0, 5000)} for _ in range(20)], 'ask': [{'ax': rng.choice([0, 1, 0x100])} for _ in range(20)]}
        return kind, state, values, ()
    if kind == 'pages':
        keys = [rng.choice([0xB, 0xB, 0xC, 0xC, 0x41, 9, 0xA, 2, 0x50]) for _ in range(rng.randrange(0, 12))] + [1]
        biggest = max([i for i in range(1, 0x1F5) if int.from_bytes(table[game[4] * ORACLE.SPAN + i * 0x12 - 0x232B:game[4] * ORACLE.SPAN + i * 0x12 - 0x232B + 2], 'little') and game[4] * ORACLE.SPAN + i * 0x12 - 0x232B >= 0] or [0])
        last = biggest - 6
        near = [last - 7, last - 8, last - 6, last, 6, 7, 8, 8, 9, 14, 15, 1]
        values = {'getkey': [{'ds': {0xDE88: k}} for k in keys],
                  'row': [{'ax': rng.choice([rng.randrange(0, 70), rng.choice(near) & 0xFFFF, rng.choice(near) & 0xFFFF, rng.choice(near) & 0xFFFF, 300, 0x7FFF, 0x8000, 0xFFFA])} for _ in range(40)],
                  'cursor': [rng.choice([{}, {'ptr': rng.randrange(1, 256)}, {'ptr': rng.choice([6, 7, 8, 9, 14, 15])}]) for _ in range(40)]}
        return kind, state, values, ()
    return kind, state, {}, (kw.get('key', rng.randrange(256)),)


def run_machine(kind, state, values, args):
    return ORACLE.call(ENTRY[kind], list(args), state, values, near=kind == 'pages', drop=('row14',) if kind == 'pages' else ())


def run_model(kind, state, values, args, model=MODEL):
    if kind == 'menu':
        return model.menu(state, values)
    if kind == 'pages':
        return model.pages(state, values)
    return model.upper(args[0])


def problems_of(kind, state, values, args, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values, args) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        r = run_model(kind, state, values, args, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    if kind == 'upper':
        return [] if out['ax'] & 0xFF == r else [f'{label}: the machine says {out["ax"] & 0xFF:#x}, the model {r:#x}']
    problems = []
    got = [(n, tuple(w)) for n, w in out['events']]
    if got != r.events:
        k = next((i for i, (a, b) in enumerate(zip(got, r.events)) if a != b), min(len(got), len(r.events)))
        problems.append(f'{label}: events differ at {k}: {got[k:k + 2]} != model {r.events[k:k + 2]}')
    for a, b in r.ds.items():
        if out['ds'][a] != b:
            problems.append(f'{label}: DS:{a:04X} is {out["ds"][a]:02x}, the model says {b:02x}')
            break
    if kind == 'pages':
        want = r.frame_word(-2), r.frame_word(-4)
        got_ = tuple(int.from_bytes(out['stack'][0xFFEC - 0xFFC0 + rel:0xFFEC - 0xFFC0 + rel + 2], 'little') for rel in (-2, -4))
        if got_ != want:
            problems.append(f'{label}: the last row and the cursor are {got_}, the model says {want}')
    if out['game'] != bytes(r.game):
        problems.append(f'{label}: the game record differs')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values, args) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values, args)
        problems += problems_of(kind, state, values, args, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named_menu(row, key=2, **kw):
    """A hand-made menu: the selection `row`, the key `key`, the manager `mgr` of the club `club`, then the run halts at the second menu call."""
    kind, state, values, args = case('menu', random.Random(5))
    game = bytearray(state['game'])
    game[3], game[4], game[0xF4], game[0] = kw.get('g3', 0), kw.get('mgr', 1), kw.get('g244', 0), kw.get('g0', 7)
    state['game'] = bytes(game)
    ds = dict(state['ds'])
    club = bytearray(ds[0xDCB9])
    club[kw.get('mgr', 1)] = kw.get('club', 9)
    ds[0xDCB9] = bytes(club)
    state['ds'] = ds
    values['menu'] = [{'ds': {0xE0: row, 0xDE88: key}}, {'ds': {0xE0: row, 0xDE88: 0x1B}, 'halt': True}]
    values['ask'] = [{'ax': kw.get('ask', 0)}] * 20
    values['cost'] = [{'ax': 123}] * 20
    return kind, state, values, ()


def names(out):
    return [e[0] for e in out['events']]


CLAIMS = [      # (name, kind, builder arguments, check on the machine's output: (callable(out) -> bool, what it says))
    ('Return on row 1 for a manager who is not the last one (the game record\'s byte 4 below 2) moves to the next manager: byte 4 + 1 and no week is played', 'menu', dict(row=1, mgr=1, g3=0),
     (lambda o: names(o).count('week') == 0 and o['game'][4] == 2, 'byte 4 = 2, no week')),
    ('Return on row 1 for the last manager (byte 4 = 2) plays the week (`01EF:4D08`)', 'menu', dict(row=1, mgr=2, g3=0), (lambda o: names(o).count('week') == 1 and o['game'][4] == 2, 'the week played')),
    ('Return on row 1 when the game record\'s byte 3 is 1 plays the week whoever the manager is', 'menu', dict(row=1, mgr=0, g3=1), (lambda o: names(o).count('week') == 1, 'the week played')),
    ('Return on row 2 (reached only for the last manager, byte 4 = 2: `1C72-1C7C` hands row 2 of any other manager to `232A:0783`) goes back one manager: byte 4 - 1', 'menu', dict(row=2, mgr=2), (lambda o: o['game'][4] == 1, 'byte 4 = 1')),
    ('the space key is Return on row 3: the Players screen opens for a manager with a club', 'menu', dict(row=1, key=0x20, mgr=1, club=9), (lambda o: names(o).count('players') == 1, 'the Players screen once')),
    ('row 3 does nothing for a manager without a club', 'menu', dict(row=3, mgr=1, club=0), (lambda o: names(o).count('players') == 0, 'no Players screen')),
    ('the key T (0x54 or 0x74) shows the fines for a manager with a club', 'menu', dict(row=5, key=0x74, mgr=1, club=9), (lambda o: names(o).count('fines') == 1, 'the fines once')),
    ('row 14 runs the page-keys screen', 'menu', dict(row=0xE, mgr=1), (lambda o: names(o).count('row14') == 1, 'row14 once')),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, (test, what) in CLAIMS:
        kind, state, values, args = named_menu(**kw)
        out = run_machine(kind, state, values, args)
        if 'error' in out:
            problems.append(f'{name}: the machine stopped: {out["error"]}')
            continue
        if not test(out):
            problems.append(f'{name}: the machine code does not give {what}')
        problems += problems_of(kind, state, values, args, model, name, out)
    for key in range(256):
        kind, state, values, args = case('upper', random.Random(1), key=key)
        problems += problems_of(kind, state, values, args, model, f'key {key}')
    return problems


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    hist = {'cases': {k: 0 for k in KINDS}, 'menu rows reached': {}, 'page keys reached': {}}
    for kind, state, values, args in cases:
        hist['cases'][kind] += 1
        if kind == 'upper':
            continue
        r = run_model(kind, state, values, args)
        if kind == 'menu':
            for n in {e[0] for e in r.events}:
                hist['menu rows reached'][n] = hist['menu rows reached'].get(n, 0) + 1
        else:
            for a in values['getkey']:
                k = a['ds'][0xDE88]
                hist['page keys reached'][str(k)] = hist['page keys reached'].get(str(k), 0) + 1
    hist['menu rows reached'] = dict(sorted(hist['menu rows reached'].items()))
    hist['page keys reached'] = dict(sorted(hist['page keys reached'].items()))
    return {'schema': 'menu/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'routines': [f'{seg}:{addr}' for seg, addr in PINS],
            'fuzz': [list(f) for f in FUZZ], 'reached': hist, 'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems()
    if problems:
        raise SystemExit('T471 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T471 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code (reached {rec["reached"]}), {len(CLAIMS) + 1} named claims')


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
