#!/usr/bin/env python3
"""T388: the match set-up's screen routine `1998:045C`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T388/check.py --check       the listing (digests of the routine, every instruction of it), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T388/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'screen-r0001.json'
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


def screen_case(rng, name='045C', end=None, head=None, flags=None, ids=None, quantities=None, answers=None, clubs=None, lineup=None):
    """A call of the screen routine: the flags, the pointers, the two sides' 11 lines (a player id and a quantity), the tables."""
    end = rng.choice([0, 1, 0x100, 0xFF01]) if end is None else end
    head = rng.choice([0, 1, 0x100, 0xFF01]) if head is None else head
    ds = {}
    ds[0xD18] = rng.choice([0, 1, 7]) if flags is None else flags[0]
    ds[0xD075] = rng.choice([0, 0, 1, 5]) if flags is None else flags[1]
    setw(ds, 0xD142, rng.choice([0, 0, 3, 0x105, 0x1FF, 0x100]) if lineup is None else lineup)
    clubs = [rng.choice([1, 2, 3, 5]), rng.choice([1, 2, 3, 5])] if clubs is None else clubs
    setw(ds, 0xD6E4, clubs[0])
    setw(ds, 0xD6E6, clubs[1])
    for at in (0xD096, 0xD092, 0xD08E, 0xDD58, 0xDD5C):
        setw(ds, at, rng.randrange(0x10000))
        setw(ds, at + 2, rng.randrange(0x10000))
    for k in range(9):
        ds[0xD66 + k] = rng.randrange(256)
    for k in range(2):
        ds[0xD64 + k] = rng.randrange(256)
        ds[0xD62 + k] = rng.randrange(256)
        ds[0xD60 + k] = rng.randrange(256)
        ds[0xD0C8 + k] = rng.randrange(256)
    for k in range(20):
        ds[0xD0D2 + k] = rng.randrange(256)
    for k in range(13):
        ds[0x8708 + k] = rng.randrange(256)
    ds[0xDD64] = rng.randrange(256)
    ds[0xDD65] = rng.randrange(256)
    ds[0xDE88] = rng.randrange(1, 256)
    pool = [1, 2, 3, 5, 9, 0x100, 0x1FF, 0x105]
    players, plist, game = {}, {}, {0x14: rng.randrange(256)}
    used = set()
    for k in range(2):
        for m in range(1, 12):
            line = 0xD0E3 + 33 * k + 3 * m
            idx = rng.choice([0, 0, 1, 1, 1, 1, 1] + [1] * 3)
            player = rng.choice(pool) if idx else 0
            setw(ds, line, player)
            ds[line + 2] = rng.choice([0, 5, 0x7F, 0x80, 0x81, 0x90, 0xFF, 0xFE])
            used.add(player)
    used.add(lineup if lineup is not None else 0)
    used |= {3, 0x105, 0x1FF, 0x100}
    for i in sorted(used):
        players[0x20 + 8 * i + 6] = rng.choice([0, 1, 2, 5, 12, 7])
        plist[0x10 + i] = rng.randrange(256)
    script = {'0273': [rng.choice([0, 1, 0x100, 0xFF])], '724A': [rng.randrange(0x10000)], '5C6E': [rng.choice([0, 1, 0xFFFF, 0x100]) for _ in range(30)]} if answers is None else answers
    return call(name, (end, head), ds=ds, script=script, players=players, plist=plist, game=game)


def random_case(rng, name):
    return screen_case(rng)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def named_case(claim, **kw):
    rng = random.Random(len(claim))
    named(claim, *screen_case(rng, **kw))


named_case('045C: the first copy: DS:D18 not 0 copies 0xFA0 bytes from the far pointer DS:D096 to DS:D08E (26C9:0A12), else from DS:D092', end=0, head=1, flags=(1, 0), lineup=0, clubs=[1, 2])
named_case('045C: the heading text: the first argument byte not 0 takes the text at 66B4, else 4EDA; 35AC and the 02DF call follow', end=0, head=0, flags=(0, 0), lineup=0, clubs=[1, 2])
named_case('045C: DS:D075 not 0 skips the header (0338, 0273, 039A, the first player and the numbers) and writes the text at 6188', end=0, head=1, flags=(0, 1), lineup=0, clubs=[2, 3])
named_case('045C: the header: 0338, 0273(DS:D6E6, the game record\'s first byte), 039A when it answers not 0; the player DS:D142 (724A, 0C6F, 041B, 44DC, 039D); the 2 x 9 numbers (07C9, 030C); 03DB twice', end=0, head=1, flags=(0, 0), lineup=3, clubs=[1, 2], answers={'0273': [1], '724A': [0x1234], '5C6E': [1] * 30})
named_case('045C: the second argument byte not 0 ends with 232A:099B; DS:DE88 := 0 and DS:DD64 := 4 are its only writes', end=1, head=1, flags=(1, 1), lineup=0, clubs=[3, 5])


def boundary_cases():
    """Structured calls: every flag combination, the quantities around 0x80, the answers."""
    cases = []
    rng = random.Random(99)
    for _ in range(300):
        cases.append(screen_case(rng))
    for end in (0, 1, 0x100, 0xFF00, 0xFFFF):
        for head in (0, 1, 0x100, 0xFF00, 0xFFFF):
            cases.append(screen_case(random.Random(end + head), end=end, head=head))
    for f in ((0, 0), (1, 0), (0, 1), (1, 1), (0xFF, 0xFF)):
        for lineup in (0, 1, 0x1FF):
            cases.append(screen_case(random.Random(sum(f) + lineup), flags=f, lineup=lineup))
    for answer in (0, 1, 0xFF, 0x100, 0xFFFF):
        cases.append(screen_case(random.Random(answer), answers={'0273': [answer], '724A': [answer], '5C6E': [answer] * 30}, lineup=5))
    for club in (1, 2, 3, 5):
        cases.append(screen_case(random.Random(club), clubs=[club, club]))
    for lineup in (0, 0x105, 3):
        cases.append(screen_case(random.Random(lineup), answers={}, lineup=lineup, flags=(0, 0)))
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
    return {'task': 'T388', 'what': 'the interrupts (with their registers), the calls through a file record\'s pointer and the bytes written by 26C9:0232, 021F, 0218, 0602 and 26B8:00A7, 00B2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T388 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
