#!/usr/bin/env python3
"""T396: the slot choice `0AB9:9882`, the kind `1B55:4E81` and the match tick `0AB9:7A02`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T396/check.py --check       the listing (digests of the routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T396/check.py --record      write slot-r0001.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'slot-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ('9882',)
BYTE_VALUE = ('4E81',)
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


def slot_case(rng, name, number=None, position=None, found=None, slots=None, answers=None):
    """A call of the slot choice: a player of a position, the group slots, the squad list and the answers."""
    position = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]) if position is None else position
    number = rng.choice([1, 2, 3, 4, 5, 6, 7, 0x101]) if number is None else number
    ds = {}
    table = 0xBF6 + 8 * position
    for k in range(1, 8):
        ds[table + k] = rng.randrange(0, 14)
    ds[table] = rng.choice([0, 1, 3, 5, 7])
    for k in range(14):
        ds[0xD076 + k] = rng.choice([0, 0, 1, 2, 3, 5, 6]) if slots is None else slots[k]
    for k in range(3):
        ds[0x12BA + k] = rng.randrange(0, 4)
    for k in range(14 * 4):
        ds[0x129E + k] = rng.choice([0, 1, 0, 1, 2])
    players, lst = {}, {}
    for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0x101, 0x102, 0x103):
        players[0x20 + 8 * i + 6] = position if i == number else rng.randrange(0, 14)
        players[0x20 + 8 * i + 7] = rng.randrange(0, 14)
    players[0x20 + 8 * number + 6] = position
    for k in range(0, 14):
        setw(lst, 0x10 + 2 * k, rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 0x101, 0x102, 0x103]))
    found = rng.choice([0, 1, 2, 3, 4, 5]) if found is None else found
    answers = {'0BFE': [found]} if answers is None else answers
    if name == '4E81':
        return call(name, (number,), ds=ds, players=players, **{'list': lst}, script={})
    return call(name, (number, (0x5800, 0x10)), ds=ds, players=players, script=answers, **{'list': lst})


def tick_case(rng, flags=None, counting=None, open_gates=False, script=None):
    ds = {}
    ds[0xCF53] = rng.choice([0, 1, 1, 1]) if flags is None else flags[0]
    ds[0xCF54] = rng.choice([0, 1])
    ds[0xD0BB] = rng.choice([0, 1, 2, 4, 5, 9])
    setw(ds, 0xCF51, rng.choice([0, 3, 0x100, 0x100, 0x100, 0xFF]))
    ds[0xCF47] = rng.choice([0, 1, 0x7F, 0x80, 0xFF])
    setw(ds, 0xCF46, rng.choice([rng.randrange(0x10000), rng.randrange(4) | rng.randrange(1, 256) << 8]))
    for k in range(2):
        ds[0xD56 + k] = rng.randrange(0, 4)
        ds[0xA338 + k] = rng.randrange(0, 4)
    for i in range(1, 0x17):
        ds[0xB17 + i] = rng.randrange(0, 5)
    for k in range(2 * 0x16 + 0x16):
        ds[0xB2D + k] = rng.choice([0, 3, 8, 0xFF])
    ds[0xD09F] = rng.randrange(0, 5)
    ds[0xD074] = rng.choice([0, 0, 0, 1])
    setw(ds, 0xD0BE, rng.choice([0, 1, 2, 3, 0x100]))
    for k in range(4):
        setw(ds, 0xD1C4 + 2 * k, rng.choice([0, 1, 0xFF, 0x1FF, 0xFFFF]))
    ds[0xCF46] = ds[0xCF46]
    for a in range(0, 6):
        ds[0xCCEF + 0x19 * a] = rng.randrange(0, 4)
    if counting is not None:
        ds[0xCF47] = counting
    if open_gates:
        ds[0xCF53], ds[0xCF54], ds[0xD0BB], ds[0xD074] = 1, 0, 0, 0
        setw(ds, 0xCF51, 0x100)
        ds[0xA338], ds[0xA339] = 0, 1
        for k in range(2 * 0x16 + 0x16):
            ds[0xB2D + k] = 0
    if script is None:
        script = {name: [rng.choice([0, 0, 1, 0x100, 0xFF]) for _ in range(120)] for name in ('1ECC', '1CD6', '1FB6', '207F', '46D4', '1CA1')}
    return call('7A02', (), ds=ds, script=script)


def random_case(rng, name):
    return tick_case(rng) if name == '7A02' else slot_case(rng, name)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def named_slot(claim, seed, **kw):
    named(claim, *slot_case(random.Random(seed), '9882', **kw))


named_slot('9882: with the substring not found (0BFE answers 0) the result is the last group slot among the position\'s indices that is not 0', 1, position=2, found=0, number=1)
named_slot('9882: found at 1 ... 3: the slots are kept when the kind of the squad player in the slot equals 0 (4E81)', 2, position=3, found=2, number=2)
named_slot('9882: found above 3: the kind must equal 1', 3, position=3, found=5, number=2)


def named_tick(claim, seed):
    named(claim, *tick_case(random.Random(seed)))


named_tick('7A02: the match tick (one pass of each of its 22 steps)', 1)
named_tick('7A02: another state of the same tick', 2)
named('4E81: the kind of a player: DS:129E[14 * DS:12BA[id % 3] + the byte +7]', '4E81', *slot_case(random.Random(5), '4E81', number=4)[1:3])


def boundary_cases():
    """Structured calls: every position, the substring's position around 3, the flags."""
    cases = []
    rng = random.Random(99)
    for _ in range(80):
        cases.append(slot_case(rng, '9882'))
        cases.append(slot_case(rng, '4E81'))
        cases.append(tick_case(rng))
    for counting in (1, 0x7F, 0x80, 0xFF):
        for look in (0, 1):
            cases.append(tick_case(random.Random(counting + look), counting=counting, open_gates=True, script={'1ECC': [look] * 30, '1CD6': [0, 1] * 30, '46D4': [1] * 30}))
    cases.append(tick_case(random.Random(5), script={}))
    cases.append(tick_case(random.Random(6), open_gates=True, script={}))
    cases.append(slot_case(random.Random(7), '9882', answers={}))
    for position in range(14):
        for found in (0, 1, 3, 4):
            cases.append(slot_case(random.Random(position * 7 + found), '9882', position=position, found=found))
    for number in (1, 2, 3, 4, 5, 6, 7, 0x101):
        cases.append(slot_case(random.Random(number), '4E81', number=number))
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
    return {'task': 'T396', 'what': 'the interrupts (with their registers), the calls through a file record\'s pointer and the bytes written by 26C9:0232, 021F, 0218, 0602 and 26B8:00A7, 00B2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T396 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
