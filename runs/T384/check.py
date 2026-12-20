#!/usr/bin/env python3
"""T384: the timer restore `1998:00CD` and the computer clubs' match preparation `1998:0C7A` with `0C23`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T384/check.py --check       the listing (digests of the routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T384/check.py --record      write prep-r0001.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'prep-r0001.json'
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


def world(rng, clubs_wanted=(1, 2), n=None, ids=None):
    """The clubs of a fixture with their squads, the players' and 0xF-byte records."""
    clubs, players, extra = {}, {}, {}
    used = set()
    for club in clubs_wanted:
        base = 0x40 + 0x3E * club - 0x3E
        words = [rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 0x100, 0x123, 0x1FF]) for _ in range(25)] if ids is None else ids
        for k, w in enumerate(words):
            setw(clubs, base + 2 * k, w)
            used.add(w)
        clubs[base + 0x39] = rng.randrange(256)
        setw(clubs, base - 2, rng.choice([0, 7, 0x105]))
        used.add(clubs[base - 2] | clubs[base - 1] << 8)
    used.add(0)
    for i in sorted(used):
        players[0x20 + 8 * i + 6] = rng.randrange(256)
        for k in range(15):
            extra[0x40 + 15 * i + k] = rng.randrange(1, 256)
    return clubs, players, extra


def match_case(rng, name, clubs_wanted=None, humans=None, formations=None):
    clubs_wanted = rng.choice([(1, 2), (2, 3), (1, 1), (5, 3)]) if clubs_wanted is None else clubs_wanted
    clubs, players, extra = world(rng, tuple(sorted(set(clubs_wanted))))
    ds = {}
    for side, club in enumerate(clubs_wanted):
        setw(ds, 0xD6E4 + 2 * side, club)
        ds[0xD885 + club] = rng.choice([1, 2, 3, 5, 8, 13, 14, 0, 255]) if formations is None else formations[side]
    for k in range(20):
        ds[0x93F7 + k] = rng.randrange(256)
    script = {'0E7A': [rng.choice([0, 0, 1, 2, 0x100]) for _ in range(2)] if humans is None else humans}
    return call(name, (), ds=ds, script=script, clubs=clubs, players=players, extra=extra)


def random_case(rng, name):
    if name == '00CD':
        ds = {0xD1D0 + k: rng.randrange(256) for k in range(4)}
        return call(name, (), ds=ds, ax=rng.choice([0xBEEF, 0, 0x1234]))
    if name == '0C23':
        club = rng.choice([1, 2, 3, 5])
        clubs, players, extra = world(rng, (club,))
        return call(name, (club, rng.choice([0, 1, 0x3A, 0xFF, 0x1234])), clubs=clubs, players=players, extra=extra, script={'53FB': []})
    return match_case(rng, name)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


nm('00CD: the timer restore: the mode byte 0x36 on port 0x43, the reload 0xFFFF on port 0x40 (low, high), then the DOS set-vector call for the interrupt 0x1C with the saved vector (DS:D1D2:D1D0)', '00CD', ds={0xD1D0: 0x34, 0xD1D1: 0x12, 0xD1D2: 0x00, 0xD1D3: 0xF0})
nm('00CD: a saved vector of 0:0 is restored as it is', '00CD', ds={0xD1D0: 0, 0xD1D1: 0, 0xD1D2: 0, 0xD1D3: 0})
nm('0C23: the formation byte goes to the club record\'s +0x39 and 53FB is called for each non-empty squad word (slots 1 ... 0x14)', '0C23', (2, 0x7B), clubs={0x40 + 0x3E + 2 * k: v for k, v in enumerate([5, 0, 7, 0, 9])}, script={'53FB': []})
nm('0C23: an empty squad: only the byte', '0C23', (1, 0x11), clubs={})


def named_match(claim, humans, formations=(3, 5), clubs_wanted=(1, 2)):
    rng = random.Random(len(claim))
    named(claim, *match_case(rng, '0C7A', clubs_wanted=clubs_wanted, humans=humans, formations=formations))


named_match('0C7A: both clubs computer-run: for each the 0xF records +0xA of the 20 squad slots are cleared, the formation byte DS:93F7[A] set with 53FB per player, the squad sorted by 7777(club record, club) and the first eleven\'s byte +6 set to the role DS:9404 + 14 A + slot', [0, 0])
named_match('0C7A: a human club (0E7A answers not 0 in AL) is left alone', [1, 0])
named_match('0C7A: both human: only the two questions', [1, 1])


def boundary_cases():
    """Structured calls: the humans' answers, the formation numbers, the saved vectors."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(80):
            cases.append(random_case(rng, name))
    for humans in ([0, 0], [1, 0], [0, 1], [1, 1], [0x100, 0], [0, 0x100], [0x200, 0x300], []):
        cases.append(match_case(random.Random(len(humans)), '0C7A', clubs_wanted=(1, 2), humans=humans, formations=(1, 2)))
    for a in (0, 1, 2, 13, 14, 15, 255):
        cases.append(match_case(random.Random(a), '0C7A', clubs_wanted=(1, 3), humans=[0, 0], formations=(a, 255 - a)))
    for vector in ((0, 0), (0xFFFF, 0xFFFF), (1, 0), (0, 1), (0x8000, 0x7FFF)):
        cases.append(call('00CD', (), ds={0xD1D0 + k: v for k, v in enumerate(vector[0].to_bytes(2, 'little') + vector[1].to_bytes(2, 'little'))}))
    for f in range(0, 256, 51):
        cases.append(call('0C23', (3, f), clubs={0x40 + 0x3E * 2 + 2 * k: (k + 1) for k in range(0x14)}))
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
    return {'task': 'T384', 'what': 'the interrupts (with their registers), the calls through a file record\'s pointer and the bytes written by 26C9:0232, 021F, 0218, 0602 and 26B8:00A7, 00B2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T384 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
