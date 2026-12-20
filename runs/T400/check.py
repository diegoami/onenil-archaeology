#!/usr/bin/env python3
"""T400: the match event step `0AB9:6849` and `0AB9:6CCE`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T400/check.py --check       the listing (digests of the routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T400/check.py --record      write event-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't352_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'event-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ()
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


def call(name, args=(), ds=None, frame=None, ax=0xBEEF, script=None, reg=None, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp + k of the caller's frame), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'ax': ax, 'reg': dict(reg or {}), 'script': {k: list(v) for k, v in (script or {}).items()}}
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
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(frame), 'ax': spec['ax'], 'regs': {k.lower(): v for k, v in spec['reg'].items()}}      # the harness writes the far pointers last


def diff_state(old, new):
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('frame', old['frame'], new['frame'])] + [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
        if len(a) != len(b):
            out[key] = ['length', len(b)]
            continue
        x = (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little')
        d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', x)]
        if d:
            out[key] = d
    return out


HELPERS = []
CACHE = {}


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'}; the value is 'loops' when it does not return."""
    key = repr((name, args, sorted(spec.items(), key=repr)))
    if key in CACHE:
        return CACHE[key]
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['frame'], st['ax'])
    if got.get('error') == 'did not return':
        CACHE[key] = {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    elif 'error' in got:
        CACHE[key] = got
    else:
        new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
        CACHE[key] = {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}
    return CACHE[key]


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

DS_SEG = ORACLE.DS_SEG


def setw(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8 & 0xFF


def event_case(rng, answers=None, number=None, strikes=None):
    off = rng.choice([0x10, 0x20, 0x40])
    number = rng.choice([1, 2, 3, 4, 0x101]) if number is None else number
    rec = {off + 7: rng.choice([0, 1, 2, 0x80, 0xFF]), off + 8: rng.randrange(1, 256)}
    setw(rec, off + 0xE, number)
    players = {}
    for i in (1, 2, 3, 4, 0x101):
        players[0x20 + 8 * i + 0] = rng.choice([1, 2, 3, 5])
        players[0x20 + 8 * i + 6] = rng.choice([0, 0, 1, 7])
    ds = {}
    for k in range(0, 0x60):
        ds[0xD0DB - 0x30 + k] = rng.randrange(256)
    setw(ds, 0xD0B4, rng.choice([0, 3, 4, 5, 6, 0x100]) if strikes is None else strikes)
    for k in range(-0x80, 0x100):
        ds[0xD6E0 + k] = rng.choice([0, 0, 1, 5])
    ds[0xD6E2] = rng.choice([0, 7])
    script = {name: [rng.choice([0, 0, 1, 2, 0x80, 0xFF, 0x100, 0x1FF]) for _ in range(12)] for name in ('1CA1', '1CBB', '6489', '0E7A')} if answers is None else answers
    return call('6849', ((0x5800, off),), ds=ds, players=players, rec=rec, script=script)


def step_case(rng, number=None, answers=None):
    number = rng.choice([0, 1, 5, 0xB, 0xC, 0xD, 0x15, 0x100 + 3]) if number is None else number
    ds = {}
    base = 0xCCEF + 0x19 * (number & 0xFF)
    setw(ds, base, rng.randrange(0x10000))
    setw(ds, 0xCCFD + 0x19 * (number & 0xFF), rng.choice([1, 2, 3, 0x101]))
    setw(ds, 0xCF46, rng.randrange(0x10000))
    for k in range(2):
        ds[0xD0D8 + 10 * k] = rng.choice([0, 1, 0x7F, 0x80, 0xFF])
    players = {0x20 + 8 * i: rng.choice([1, 2, 3]) for i in (1, 2, 3, 0x101)}
    script = {name: [rng.choice([0, 0, 1, 0x100, 0xFF]) for _ in range(12)] for name in ('20F5', '0D3F', '0E7A')} if answers is None else answers
    return call('6CCE', (number,), ds=ds, players=players, script=script)


def random_case(rng, name):
    return event_case(rng) if name == '6849' else step_case(rng)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def named_event(claim, seed, **kw):
    named(claim, *event_case(random.Random(seed), **kw))


def named_step(claim, seed, **kw):
    named(claim, *step_case(random.Random(seed), **kw))


named_event('6849: 1CA1(record) answering not 0 ends the step at once', 1, answers={'1CA1': [1]})
named_event('6849: 1CA1 0, 6489(1CBB(record)) 0: ends', 2, answers={'1CA1': [0], '1CBB': [3], '6489': [0]})
named_event('6849: the event: 1E28(0x34, record), 1394(player), 6305(side byte), 67D0(-2, 1, record); DS:D0B4 counted to 5; DS:D0DB + 10 side incremented; a computer club gets A94B(club record, side byte, 1CBB, 1)', 3, strikes=2, answers={'1CA1': [0], '1CBB': [1, 1, 1, 2], '6489': [1], '0E7A': [0]})
named_event('6849: a human club whose player\'s kind byte is 0 sets DS:D6E2 := 1', 4, strikes=5, answers={'1CA1': [0], '1CBB': [1, 1], '6489': [1], '0E7A': [1]}, number=1)
named_step('6CCE: DS:D0A0 := n; 20F5(event word, record) not 0 and 0D3F not 0: nothing else', 1, number=2, answers={'20F5': [1], '0D3F': [1]})
named_step('6CCE: the step: 1DB7(0x37), 1DE2(0x35), 6935(1), the tally DS:D0D8 + 10 (n below 12), 20F5 again, 69B8; a done event: a computer club\'s player gets 53C6, then 5A56', 2, number=2, answers={'20F5': [0, 1], '0E7A': [0]})
named_step('6CCE: an event not done: 5B21', 3, number=7, answers={'20F5': [0, 0]})


def boundary_cases():
    """Structured calls: every answer combination."""
    cases = []
    rng = random.Random(99)
    for _ in range(150):
        cases.append(event_case(rng))
        cases.append(step_case(rng))
    for a in (0, 1):
        for b in (0, 1, 0x100):
            for c in (0, 1):
                for d in (0, 1):
                    cases.append(event_case(random.Random(a * 8 + b * 4 + c * 2 + d), answers={'1CA1': [a], '1CBB': [b, b, b, b], '6489': [c], '0E7A': [d]}))
    for number in (0, 0xB, 0xC, 0xD, 0xFF, 0x100):
        for answers in ({'20F5': [0, 0]}, {'20F5': [1, 1], '0D3F': [0]}, {'20F5': [1, 0], '0D3F': [1]}, {'20F5': [0, 1], '0E7A': [1]}):
            cases.append(step_case(random.Random(number), number=number, answers=answers))
    cases.append(event_case(random.Random(7), answers={}))
    cases.append(step_case(random.Random(8), answers={}))
    for side in (0x7F, 0x80, 0xFE, 0xFF, 1):
        cases.append(event_case(random.Random(side), answers={'1CA1': [0], '1CBB': [side, side, side], '6489': [1], '0E7A': [0]}))
        cases.append(event_case(random.Random(side + 1), answers={'1CA1': [0], '1CBB': [side, side, side], '6489': [1], '0E7A': [1]}, number=2))
    return cases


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
    return {'task': 'T400', 'what': 'the interrupts (with their registers), the calls through a file record\'s pointer and the bytes written by 26C9:0232, 021F, 0218, 0602 and 26B8:00A7, 00B2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T400 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
