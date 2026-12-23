#!/usr/bin/env python3
"""T282: the routines `1B55:2ACF`, `1EF4`, `3714`, `680B`, `0006:0112` and `0AB9:9702`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T282/check.py --check       the listing (digests of the six routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T282/check.py --record      write routines-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't282_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'routines-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
BYTE_VALUE = ()                                       # no routine returns a value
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
DS_PTRS = (0xD7BA, 0xD7BE, 0xD7C2, 0xD7D2, 0xDCD4)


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


def call(name, args=(), ds=None, frame=None, ax=0xBEEF, **regions):
    """A call: `ds` {address: byte} (whole addresses), `frame` {k: byte} (the byte at bp + k of the caller's frame), regions by name {index: byte}, `ax` the value of AX at the entry."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'ax': ax}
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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], None, st['frame'], st['ax'])
    if got.get('error') == 'did not return':
        return {'value': 'loops', 'calls': None, 'balanced': None, 'diff': None}
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'frame': got['frame']}
    return {'value': None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, {})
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

REGION_SEG = {k: v[0] for k, v in ORACLE.REGIONS.items()}
WORDS = [0, 0, 1, 2, 3, 5, 7, 15, 100, 255, 0x1111, 0x4444, 0xFFFF, 0x1112, 0x1FEF]       # the player numbers a list holds (0 is an empty slot; the large ones wrap the 16-bit products)
AGES = [0x10, 0x11, 0x12, 0x13, 0, 0xFF]
SEGS = [0x1234, 0x5800, 0, 0xFFFF]


def screen_ds(rng):
    """The screen pointers, the names pointer's segment (never the stack's), and the byte the flip reads."""
    ds = {}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E, 0xDCCC):
        put_word(ds, at, rng.choice([rng.randrange(0x10000), 0, 0xFFFF, 0xFFF0, 0xF800]))
    put_word(ds, 0xDCCE, rng.choice([rng.randrange(0x9000), DS_SEG, 0x1234, 0x9000, 0x9001]))
    for at in range(0xDD60, 0xDD69):                                      # the colour word `DD64` the window writes and its neighbours
        ds[at] = rng.randrange(256)
    ds[0xDCE0] = rng.choice([0, 1, 2, 3, 3, 2, 4, 255])
    return ds


def put_words(at, words):
    return {at + 2 * i + j: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


def list_words(rng):
    return [rng.choice(WORDS) if rng.random() < 0.8 else rng.randrange(0x1000) for _ in range(20)]


def player_bytes(rng, words):
    """The age (`+1` of the 8-byte record) of each word's player and the bytes `+0xC` and `+0xD` of its 15-byte record."""
    p8, players = {}, {}
    for w in words:
        p8[(off('p8') + (w << 3 & 0xFFFF) + 1) & 0xFFFF] = rng.choice(AGES)
        base = off('players') + (w * 15 & 0xFFFF)
        players[(base + 0xC) & 0xFFFF] = rng.choice([0, 1, 2, 255])
        players[(base + 0xD) & 0xFFFF] = rng.choice([0, 1, 2, 2, 3])
    return {'p8': p8, 'players': players}


def kinds_bytes(rng, ids):
    return {(off('kinds') + w) & 0xFFFF: rng.randrange(256) for w in ids}


def random_case(rng, name):
    ds = screen_ds(rng)
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    ax = rng.choice([0xBEEF, 0, 0x1234, 0xFF00, 0x00FF])
    if name == '2ACF':
        w = rng.choice([0, 1, 2, 3, 7, 0x20, 0x100, 0x1FEF, rng.randrange(0x1FF0)])
        key = rng.choice([0, 1, 2, 0x0105, 0x7FFF, 0xFFFF, rng.randrange(0x10000)])
        frame.update(fword(6, w))
        seg = rng.choice([DS_SEG, DS_SEG, DS_SEG + 1, 0x5800, 0x9000, 0x9001])
        return call(name, ((seg, rng.choice([0x4F20, 0x10, rng.randrange(0x10000)])),), ds=ds, frame=frame, ax=ax, table=put_words(off('table') + 2 * w + 3, [key]), kinds=kinds_bytes(rng, [key]))
    if name == '1EF4':
        w = rng.choice([0, 1, 2, 0x0105, 0x7FFF, 0x8000, 0xFFFF, 0x1234, rng.randrange(0x10000)])
        return call(name, (w, rng.choice([0x19, 0, 0xFF, 0x1234, rng.randrange(0x10000)]), rng.choice([1, 4, 0xFFFE, 0xFFFF, rng.randrange(0x10000)])), ds=ds, frame=frame, ax=ax, kinds=kinds_bytes(rng, [w]))
    if name == '3714':
        words = list_words(rng)
        key = rng.choice(['teams', 'table', 'players', 'p8'])
        size = ORACLE.REGIONS[key][1]
        at = rng.randrange(0, size - 0x28)
        regions = player_bytes(rng, words)
        regions[key] = {**regions.get(key, {}), **put_words(at, words)}
        return call(name, ((REGION_SEG[key], at),), ds=ds, frame=frame, ax=ax, **regions)
    if name == '680B':
        v = rng.choice([0, 1, 2, 5, 0x40, 0xFF, 0x100, rng.randrange(0x101)])
        frame.update(fword(-2, v))
        return call(name, (rng.randrange(0x10000), rng.randrange(0x10000)), ds=ds, frame=frame, ax=ax, teams={off('teams') + v * 0x3E - 0xC: rng.choice([0, 1, 254, 255, rng.randrange(256)])})
    if name == '0112':
        return call(name, (), ds=ds, frame=frame, ax=ax)
    return call(name, (rng.choice([0, 1, 2, 0x100, 0x1111, 0xFFFF, rng.randrange(0x10000)]), rng.choice([0, 1, 0x100, 0x0100, 0xFF, rng.randrange(0x10000)])), ds=ds, frame=frame, ax=ax)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


TEAM_AT = off('teams') + 0x3E * 4


def marked(w, age=0x12, c=1, d=0):
    """The state of the player `w`: his age, the byte `+0xC` and `+0xD` of his record."""
    base = off('players') + (w * 15 & 0xFFFF)
    return {'p8': {(off('p8') + (w << 3 & 0xFFFF) + 1) & 0xFFFF: age}, 'players': {(base + 0xC) & 0xFFFF: c, (base + 0xD) & 0xFFFF: d}}


def merged(*parts):
    out = {}
    for part in parts:
        for key, v in part.items():
            out.setdefault(key, {}).update(v)
    return out


named('1EF4: the kind byte of the id goes to 0C6F with the id\'s high byte (AH is not cleared): 0C6F(0x0105 & 0xFF00 | the byte), then two 039D calls: (the stack string, 0x19, 4, the buffer), (the name pointer + 11 w, the byte 0x19 with the high byte of 11 w in AH, 6, the buffer)',
      *call('1EF4', (0x0105, 0x19, 4), ds={0xDCCC: 0x40, 0xDCCD: 0x01, 0xDCCE: 0x34, 0xDCCF: 0x12}, kinds={off('kinds') + 0x105: 0x77}))
named('1EF4: the first call passes both bytes with the stub\'s AH (0), the second passes the first with the high byte of 11 w and adds 2 to the second word', *call('1EF4', (3, 0x1234, 0xFFFF)))
named('2ACF: the stored screen p goes to the buffer, the word DS:DD64 is 0xF, 1EF4(the table word at 2 w + 3, 0x19, 1) runs with w the word at bp + 6 of the frame, the buffer is copied (0xFA0 bytes)',
      *call('2ACF', ((DS_SEG, 0x4F20),), frame=fword(6, 2), table=put_words(off('table') + 2 * 2 + 3, [0x21]), kinds={off('kinds') + 0x21: 9}))
named('3714: a player is marked 2 (byte +0xD) and counted (the word at bp - 2) when his age is above 17, his byte +0xC is not 0 and his byte +0xD is not 2', *call('3714', ((REGION_SEG['teams'], TEAM_AT),), frame=fword(-2, 5), teams=put_words(TEAM_AT, [5]), **marked(5)))
named('3714: an age of 17, a byte +0xC of 0 and a mark already 2 leave the player alone', *call('3714', ((REGION_SEG['teams'], TEAM_AT),), frame=fword(-2, 5), teams=put_words(TEAM_AT, [5, 6, 7]),
      **merged(marked(5, age=0x11), marked(6, c=0), marked(7, d=2))))
named('3714: an entry of 0 is skipped and the list goes on to the twentieth entry', *call('3714', ((REGION_SEG['teams'], TEAM_AT),), teams=put_words(TEAM_AT, [0, 0, 5] + [0] * 16 + [6]), **merged(marked(5), marked(6), marked(0))))
named('3714: a player listed twice is marked and counted once', *call('3714', ((REGION_SEG['teams'], TEAM_AT),), frame=fword(-2, 0xFFFF), teams=put_words(TEAM_AT, [5, 5]), **marked(5)))
named('680B: 6170(the word at bp - 2, the two arguments in the order pushed) and the byte at the team record - 0xC (the record of the word at bp - 2) is increased', *call('680B', (0x1111, 0x2222), frame=fword(-2, 3), teams={off('teams') + 3 * 0x3E - 0xC: 9}))
named('680B: the byte wraps from 255 to 0', *call('680B', (1, 2), frame=fword(-2, 1), teams={off('teams') + 0x3E - 0xC: 255}))
named('0006:0112: 3 becomes 2', *call('0112', (), ds={0xDCE0: 3}))
named('0006:0112: 2 becomes 3, and so does any other value', *call('0112', (), ds={0xDCE0: 2}))
named('0AB9:9702: a byte other than 0: 052F(the buffer, DS:4F20) first, then 345A(w, the byte with AH 0), then 9FD0(the team record of w)', *call('9702', (4, 0x0107), ax=0xBEEF))
named('0AB9:9702: a byte of 0 skips 052F and pushes AX as it was at the entry (its high byte is passed on)', *call('9702', (4, 0x0100), ax=0x1200))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(300)]
    for value in range(256):
        cases.append(call('0112', (), ds={0xDCE0: value}))
        cases.append(call('9702', (value, value), ax=0x5500 | value))
        cases.append(call('9702', (1, value << 8 | (value ^ 0x80)), ax=0xFF00))
    for age in (0x10, 0x11, 0x12, 0x13, 0x80, 0xFF):                      # `3714`: each test, one at a time
        for c in (0, 1, 255):
            for d in (0, 1, 2, 3):
                cases.append(call('3714', ((REGION_SEG['teams'], TEAM_AT),), frame=fword(-2, 0xFFFF), teams=put_words(TEAM_AT, [5, 0x1112, 0xFFFF]), **merged(marked(5, age, c, d), marked(0x1112, age, c, d), marked(0xFFFF, age, c, d))))
    for place in range(1, 22):                                            # the place of the one marked player: the twentieth is read, a twenty-first is not
        words = [0] * 21
        words[place - 1] = 9
        cases.append(call('3714', ((REGION_SEG['teams'], TEAM_AT),), teams=put_words(TEAM_AT, words), **marked(9)))
    for b in (0, 1, 254, 255):
        for v in (0, 1, 0x100):
            cases.append(call('680B', (7, 8), frame=fword(-2, v), teams={off('teams') + v * 0x3E - 0xC: b}))
    for w in (0, 1, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF, 0x1234):        # `1EF4`: the id's high byte and the 16-bit products
        for a6 in (0, 1, 0xFFFE, 0xFFFF):
            cases.append(call('1EF4', (w, 0x19, a6), ds={0xDCCC: 0xF0, 0xDCCD: 0xFF}, kinds=kinds_bytes(rng, [w])))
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
    return {'task': 'T282', 'what': 'the calls to the stubs and the bytes written by the routines 1B55:2ACF, 1EF4, 3714, 680B, 0006:0112 and 0AB9:9702 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T282 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
