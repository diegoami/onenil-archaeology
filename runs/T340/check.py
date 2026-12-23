#!/usr/bin/env python3
"""T340: the new game's order: the entry `0000:0000`, the builder `01EF:3CDA` and the manager loop `0006:0B57`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T340/check.py --check       the listing (digests of the three routines and the runtime's fill and move, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T340/check.py --record      write small-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code, data/), as rule 14 allows (the loader is T256's).
"""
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
    spec = importlib.util.spec_from_file_location(f't340_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'small-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 200), (2, 200), (3, 200)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ('1B99',)
DS_SEG = ORACLE.DS_SEG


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


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data and from zero)

REGION_KEYS = list(ORACLE.REGIONS)
BASE = []
FRAME = ORACLE.FRAME_SIZE


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def off(key):
    return ORACLE.REGIONS[key][2]


def put_word(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8


def fword(k, value):
    """The two bytes of the word at bp + k of the caller's frame."""
    return {k: value & 0xFF, k + 1: (value >> 8) & 0xFF}


def call(name, args=(), ds=None, frame=None, ax=0xBEEF, script=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp + k of the caller's frame), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'ax': ax, 'script': {k: list(v) for k, v in (script or {}).items()}}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def build_state(spec):
    ds = base_ds()
    for at, v in spec['ds'].items():
        ds[at] = v
    regions = {}
    for key in REGION_KEYS:
        b = bytearray(ORACLE.REGIONS[key][1])
        for i, v in spec.get(key, {}).items():
            b[i] = v
        regions[key] = bytes(b)
    frame = bytearray(FRAME)
    for k, v in spec['frame'].items():
        frame[32 + k] = v
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(frame), 'ax': spec['ax']}      # the harness writes the far pointers last


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('frame', old['frame'], new['frame'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
        if len(a) != len(b):
            out[key] = ['length', len(b)]
            continue
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little'))]      # the bytes that differ (the xor is zero elsewhere)
        if d:
            out[key] = d
    return out


HELPERS = []


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is 'loops' when it does not return."""
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['frame'], st['ax'])
    if got.get('error') == 'did not return':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'frame': bytes(out['frame'])}
    return {'value': value, 'calls': calls, 'balanced': True, 'diff': diff_state(st, new)}


def compare(name, args, spec, model=MODEL):
    """The problem the rule has on a call, or None."""
    want = machine(name, args, spec)
    try:
        got = rule(name, args, spec, model)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if got != want:
        return f'{name}{args}: the routine gives {want["value"]} calls {want["calls"]} changed {want["diff"]}, the rule {got["value"]} calls {got["calls"]} changed {got["diff"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng, name) for name in NAMES for _ in range(count)]
        cases += [n[1:4] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

CLUBS = [1, 2, 3, 4]
LISTS = ORACLE.REGIONS['lists'][0]


def base_world(rng):
    """The switches and tables the small routines read."""
    ds = {0xA2EC: rng.choice([0, 0, 1]), 0xD074: rng.choice([0, 1]), 0xD32: rng.choice([rng.randrange(0, 0x100), 0x7F, 0x80, 0x81, 0xFF, 0]), 0xD33: rng.randrange(256), 0x37E: rng.randrange(1, 6), 0xD91: rng.choice([0, 1]),
          0xDCBA: rng.choice(CLUBS), 0xDCBB: rng.choice(CLUBS), 0xDCB9 + 1: rng.choice(CLUBS), 0xDCB9 + 2: rng.choice(CLUBS)}
    table = {off('table') + 2: rng.choice([0, 1, 5]), off('table') + 4: rng.choice([1, 2])}
    return ds, table


def random_case(rng, name):
    ds, table = base_world(rng)
    w = dict(ds=ds, table=table)
    ax = rng.choice([0xBEEF, 0, 0x1234])
    if name == '0100':
        return call(name, (rng.choice([1, 2, 3, 0x100, 0x1234, 0xFFFF, 0x7FFF, 0x8000, 440, 880, 0x1234DD & 0xFFFF]),), ax=ax, **w)
    if name == '0134':
        return call(name, (rng.choice([1, 2, 0x100, 0x1234, 440, 0xFFFF, 3]), rng.randrange(256)), ax=ax, **w)
    if name == '093F':
        row = (ds[0xD32] - 256 * (ds[0xD32] > 127)) * 0xA0 + 0x90E
        bufs = {'bufA': {(off('bufA') + row + k) & 0xFFFF: rng.randrange(256) for k in range(2)}, 'bufB': {(off('bufB') + row + k) & 0xFFFF: rng.randrange(256) for k in range(2)}}
        return call(name, ((LISTS, off('lists') + rng.randrange(0, 8)),), ax=ax, **w, **bufs)
    if name == '1394':
        idx = rng.randrange(0, 30)
        return call(name, (idx,), ax=ax, script=rng.choice([{}, {'1B55:4E0C': [rng.choice([0, 1, 5, 0x14, 0x15, 0xFF, 0x105])], '232A:076D': [rng.choice([0, 3, 0x13, 0x1FF])]}]),
                    extra={off('extra') + 0xF * idx + k: rng.randrange(256) for k in range(0xF)}, **w)
    if name == '1B99':
        teams = {off('teams') + c * 0x3E - 0x3E + 0x3A: rng.choice([0, 0, 1, 0x80]) for c in CLUBS}
        return call(name, (rng.choice(CLUBS), rng.choice(CLUBS)), ax=ax, teams=teams, **w)
    if name == 'C3C6':
        return c3c6(rng, ax, w)
    return call(name, (), ax=ax, frame=fword(-4, rng.choice(CLUBS)) , **w)


def c3c6(rng, ax, w):
    frame = {-0xC: rng.choice([1, 2, 3]), -0xB: rng.choice([1, 2]), -0xA: rng.choice([0, 1]), -9: rng.choice([1, 2])}
    for k, base in ((-8, 0), (-4, 0x40)):                                           # the two lists' far pointers in the frame
        frame.update(fword(k, off('lists') + base))
        frame.update(fword(k + 2, LISTS))
    lists = {off('lists') + i: rng.choice([0, 1, 2, 7, 0x100 >> 8, rng.randrange(256)]) for i in range(0, 0x60)}
    teams = {off('teams') + c * 0x3E - 0x3E + k: rng.randrange(256) for c in CLUBS for k in range(2)}
    return call('C3C6', (), ax=ax, frame=frame, lists=lists, teams=teams, **w)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


nm('0100: the speaker\'s divisor 0x1234DD / 440 goes to the timer port 0x42, low byte then high byte (232A:0240 first); silent when DS:A2EC is set', '0100', (440,), ds={0xA2EC: 0})
nm('0100: DS:A2EC set: nothing', '0100', (440,), ds={0xA2EC: 1})
nm('0134: with the byte +2 of the game record set: the pitch (0100), then 00D6, then 232A:022E', '0134', (7, 880), table={off('table') + 2: 1}, ds={0xA2EC: 0})
nm('0134: with the byte +2 zero: nothing', '0134', (7, 880), table={off('table') + 2: 0})
nm('093F: the word DS:0D32 is stored at the pointer; unless DS:D074 is set 087B is called and the word of the row DS:0D32 of the first buffer is copied to the second', '093F', ((LISTS, off('lists') + 4),),
   ds={0xD32: 3, 0xD33: 0, 0xD074: 0}, bufA={off('bufA') + 3 * 0xA0 + 0x90E: 0x12, off('bufA') + 3 * 0xA0 + 0x90F: 0x34})
nm('1394: the second record\'s byte +8 is 0 and +0xE is the random of 0x14 minus 4E0C', '1394', (5,), script={'1B55:4E0C': [4], '232A:076D': [9]}, extra={off('extra') + 5 * 0xF + 8: 7, off('extra') + 5 * 0xF + 0xE: 7})
nm('1B99: a human club (the byte +0x3A) among the two', '1B99', (2, 3), teams={off('teams') + 2 * 0x3E - 0x3E + 0x3A: 1})
nm('1B99: neither', '1B99', (2, 3))
nm('D1DD: the first human club: the manager 1 and CBF0(1)', 'D1DD', (), frame=fword(-4, 2), ds={0xDCBA: 2, 0xDCBB: 3})
nm('D1DD: the second human club: the manager 2', 'D1DD', (), frame=fword(-4, 3), ds={0xDCBA: 2, 0xDCBB: 3})
nm('D1DD: a computer club: AD43 of its record', 'D1DD', (), frame=fword(-4, 1), ds={0xDCBA: 2, 0xDCBB: 3})
nm('C3C6: a selection (the flag set): the two entries are swapped and the manager\'s squad sorted (7777)', 'C3C6', (), ds={0x37E: 2, 0xD91: 0, 0xDCB9 + 1: 2}, table={off('table') + 4: 1},
   frame={-0xC: 1, -0xB: 2, -0xA: 1, -9: 1, **fword(-8, off('lists')), **fword(-6, LISTS), **fword(-4, off('lists') + 0x40), **fword(-2, LISTS)}, lists={off('lists') + 2: 5, off('lists') + 0x40: 9})
nm('C3C6: no selection yet (the flag clear): the entry is taken when its word is not 0', 'C3C6', (), ds={0x37E: 2}, frame={-0xC: 1, -0xB: 2, -0xA: 0, -9: 1, **fword(-8, off('lists')), **fword(-6, LISTS), **fword(-4, off('lists') + 0x40), **fword(-2, LISTS)},
   lists={off('lists') + 2: 5})


def boundary_cases():
    """Structured calls: each routine on many states, the thresholds of each comparison."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(120)]
    for v in (1, 2, 3, 0xFF, 0x100, 0x101, 0x1234, 0x7FFF, 0x8000, 0xFFFF):
        cases.append(call('0100', (v,), ds={0xA2EC: 0}))
    for club in CLUBS:
        for first in CLUBS:
            for second in CLUBS:
                cases.append(call('D1DD', (), frame=fword(-4, club), ds={0xDCBA: first, 0xDCBB: second}))
    for flag in (0, 1):
        for sel in (1, 2, 3):
            for index in range(1, 6):
                for word in (0, 1):
                    cases.append(c3c6_fixed(flag, sel, index, word))
    return cases


def c3c6_fixed(flag, sel, index, word):
    frame = {-0xC: sel, -0xB: 3 - sel if sel < 3 else 1, -0xA: flag, -9: 1 + (sel % 2)}
    for k, base in ((-8, 0), (-4, 0x40)):
        frame.update(fword(k, off('lists') + base))
        frame.update(fword(k + 2, LISTS))
    return call('C3C6', (), ds={0x37E: index, 0xD91: sel % 2, 0xDCB9 + 1: 2}, table={off('table') + 4: 1}, frame=frame,
                lists={off('lists') + 2 * index - 2 + base: (index + base) if word else 0 for base in (0, 0x40)}, teams={})


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, spec in (NAMED if named_ is None else named_):
        p = compare(routine, args, spec, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def build_record():
    out = []
    for claim, routine, args, spec in NAMED:
        want = machine(routine, args, spec)
        out.append({'claim': claim, 'routine': routine, 'args': [list(a) if isinstance(a, tuple) else a for a in args], 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T340', 'what': 'the calls to the stubs, the ports written and the bytes written by the small routines 1998:0100, 0134, 093F, 1394, 1B99 and 0AB9:C3C6, D1DD run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["changed"]}, the routine gives {new["calls"]} {new["changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T340 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
          f'{len(json.loads(RECORD.read_text())["cases"])} recorded cases')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--record', action='store_true')
    args = ap.parse_args()
    if args.record:
        if RECORD.exists():
            print(f'{RECORD.name} exists: records are never overwritten (rule 13)')
            return 1
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
