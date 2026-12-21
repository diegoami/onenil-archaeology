#!/usr/bin/env python3
"""T392: the yes/no prompt `06E8:3082` and the club pairing `1B55:3D6D`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T392/check.py --check       the listing (digests of the routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T392/check.py --record      write pairing-r0001.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'pairing-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ('3082',)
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


def prompt_case(rng, keys=None, ptrs=None, number=None):
    keys = [rng.choice([0x6E, 0x4E, 0x79, 0x59, 0x41, 0x7A, 0x20, 0x00, 0xFF, 0x31]) for _ in range(rng.choice([0, 1, 2, 4]))] if keys is None else keys
    ptrs = [(rng.randrange(0x10000), rng.randrange(0x10000)) for _ in range(2)] if ptrs is None else ptrs
    number = rng.randrange(0x10000) if number is None else number
    ds = {0xDE88: rng.randrange(256)}
    return call('3082', (ptrs[0], ptrs[1], number), ds=ds, script={'keys': keys})


def pairing_case(rng, week=None, draw=None, ids=None, answers=None):
    week = rng.choice([0, 1, 5, 0x10, 0x23, 0x105]) if week is None else week
    draw = rng.choice([1, 2, 3, 5, 0x100, 0x101]) if draw is None else draw
    ids = [rng.randrange(0, 21) for _ in range(0xB0)] if ids is None else ids
    ds = {0xD7D6 + k: v for k, v in enumerate(ids + [rng.randrange(1, 21) for _ in range(4)])}
    clubs, cal = {}, {}
    for club in range(0, 24):
        base = 0x40 + 0x3E * club - 0x3E
        if base < 0:
            continue
        clubs[(base + 0x33) & 0x7FF] = rng.randrange(1, 0xB1)
        clubs[(base + 0x37) & 0x7FF] = rng.choice([0, 3, 4, 5, 6, 9, 0xFB, 0xFF, 0x40, 0x7F, 0x80, 0x81])
        cal[(0x180 + 0xAE * club + 3 * week - 0xB0) & 0x1FFF] = rng.choice([0, 0, 0, 1, 7])
    for i in range(1, 17):
        for j in range(1, 17):
            ds[0x1153 + 16 * i + j] = rng.choice([0, draw & 0xFF, draw & 0xFF, 7])
    for t in range(1, 12):
        ds[0x1263 + t] = rng.randrange(0, 16)
    answers = {'0E7A': [rng.choice([0, 0, 0, 1, 0x100, 0x200]) for _ in range(400)], '3CE5': [rng.choice([0, 1, 0x100, 0x101, 0x2FF]) for _ in range(400)], '076D': [draw]} if answers is None else answers
    return call('3D6D', (week,), ds=ds, script=answers, clubs=clubs, cal=cal)


def random_case(rng, name):
    return prompt_case(rng) if name == '3082' else pairing_case(rng)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


nm('3082: the prompt screen 2FB1 is called with the two pointers and the word, then a key: a key of the accepted set ends the loop; \'y\' is read as \'Y\' and the answer is 1', '3082', ((0x1111, 0x2222), (0x3333, 0x4444), 0x5555), script={'keys': [0x79]})
nm('3082: any other accepted key (\'N\') answers 0', '3082', ((1, 2), (3, 4), 5), script={'keys': [0x6E]})
nm('3082: a key outside the set asks again (2FB1 is called again): 0x31 is refused, then \'N\'', '3082', ((1, 2), (3, 4), 5), script={'keys': [0x31, 0x6E]})


def named_pairing(claim, seed, **kw):
    named(claim, *pairing_case(random.Random(seed), **kw))


named_pairing('3D6D: with no human club among the pairs the pairing goes to 3B99(a, c, week, 2, 0); 3CE5 is asked only when a club is human', 1, week=3, draw=1, answers={'0E7A': [0] * 400, '3CE5': [], '076D': [1]})
named_pairing('3D6D: a human club asks 3CE5(a, c, week); its AL not 0 pairs them', 2, week=3, draw=2, answers={'0E7A': [1] * 400, '3CE5': [1] * 400, '076D': [2]})
named_pairing('3D6D: 3CE5 answering 0 refuses the pairing', 3, week=3, draw=2, answers={'0E7A': [1] * 400, '3CE5': [0] * 400, '076D': [2]})


def boundary_cases():
    """Structured calls: the draw, the weeks, the answers' high bytes."""
    cases = []
    rng = random.Random(99)
    for _ in range(120):
        cases.append(prompt_case(rng))
    for _ in range(40):
        cases.append(pairing_case(rng))
    for keys in ([0x59], [0x4E], [0x79], [0x6E], [0x61, 0x59], [0x7A, 0x7B, 0x59], [], [0x5A, 0x40, 0x4E], [0x2F, 0x30, 0x59]):
        cases.append(prompt_case(random.Random(len(keys)), keys=keys))
    for week in (0, 1, 2, 0x10, 0x55):
        cases.append(pairing_case(random.Random(week), week=week))
    for draw in (1, 2, 5, 0x100, 0x1FF):
        cases.append(pairing_case(random.Random(draw), draw=draw))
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
    return {'task': 'T392', 'what': 'the interrupts (with their registers), the calls through a file record\'s pointer and the bytes written by 26C9:0232, 021F, 0218, 0602 and 26B8:00A7, 00B2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T392 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
