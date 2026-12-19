#!/usr/bin/env python3
"""T297: the scout screen `01EF:0EA4` with `01EF:0E7D`, and the notice `1B55:6EDF`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T297/check.py --check       the listing (digests of the three routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T297/check.py --record      write screen-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't297_{name}', HERE / f'{name}.py')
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
FUZZ = [(1, 200), (2, 200), (3, 200)]       # (seed, calls of each routine)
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
        d = [(i, b[i]) for i in range(len(b)) if a[i] != b[i]]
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
    return {'value': got['ax'] & 0xFFFF if name in WORD_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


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

REGION_SEG = {k: v[0] for k, v in ORACLE.REGIONS.items()}
KEYS = [2, 2, 7, 8, 0, 0x1B, 0x0D, 1, 0x10, 0xFF, 3, 6, 9]


def screen_ds(rng):
    ds = {}
    for at in (0xDD58, 0xDD5A, 0xDD5C, 0xDD5E):
        put_word(ds, at, rng.choice([rng.randrange(0x10000), 0, 0xFFFF, 0xFFF0]))
    return ds


def scout_screen(rng, club=None, mgr=None):
    """A manager with a club (or none), its level, the list in the data segment and its count."""
    club = rng.choice([0, 1, 2, 3, 5, 0xFF]) if club is None else club
    mgr = rng.choice([0, 1, 2]) if mgr is None else mgr
    ds = screen_ds(rng)
    ds[0xDCB9 + mgr] = club
    put_word(ds, 0xD686, rng.choice([0, 1, 2, 5, 0x190]))
    for i in range(0, 12):
        put_word(ds, 0xD1DA + 2 * i, rng.choice([0, 1, 2, 3, 5, 6, 7, 0xFFFF]))
    teams = {off('teams') + club * 0x3E - 7: rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 0xFF])}
    p8 = {(off('p8') + (w << 3 & 0xFFFF)) & 0xFFFF: rng.choice([club, club, 0, 1, 2, 0xFF]) for w in (0, 1, 2, 3, 5, 6, 7, 0xFFFF)}
    return ds, dict(table={off('table') + 4: mgr}, teams=teams, p8=p8)


def random_script(rng):
    n = rng.choice([0, 1, 2, 3, 5])
    keys = [(rng.choice(KEYS), 0) for _ in range(n)] + [(rng.choice(KEYS), 1)]
    if rng.random() < 0.25 and n:
        keys[rng.randrange(n)] = (rng.choice(KEYS), 1)                    # the loop ends early: the answers after it are not used
    if rng.random() < 0.15:
        keys[-1] = (keys[-1][0], rng.choice([2, 0x100, 0xFF, 0x80]))        # the done byte: only the low byte, any non-zero value ends it
    moves = [(rng.choice([1, 2, 5, 0x14, 0xFF, rng.randrange(256)]), rng.choice([0, 1, 2, 0x14, 0x7FFF, 0xFFFF, rng.randrange(0x10000)])) for _ in range(rng.choice([0, 1, 2, 3, 6]))]
    return {'0DB2': keys, '0FD7': moves}


def random_case(rng, name):
    ax = rng.choice([0xBEEF, 0, 0x1234])
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    if name == '0E7D':
        frame[-6] = rng.choice([0, 1, 2, 0x80])
        return call(name, (), ds=screen_ds(rng), frame=frame, ax=ax)
    if name == '0EA4':
        ds, regions = scout_screen(rng)
        return call(name, (), ds=ds, frame=frame, ax=ax, script=random_script(rng), **regions)
    ds = screen_ds(rng)
    word = rng.choice([0, 1, 2, 3, 0xFFFF, rng.randrange(0x10000)])
    frame.update(fword(8, word))
    length = rng.choice([0, 1, 5, 0x4F, 0x50, 0x51, 0xFF, rng.randrange(256)])
    letters = [rng.randrange(256) for _ in range(0x60)]
    if rng.random() < 0.7:
        at = rng.randrange(0, 0x900)
        text = {at + i: v for i, v in enumerate([length] + letters)}
        return call(name, ((REGION_SEG['text'], at),), ds=ds, frame=frame, ax=ax, text=text)
    at = rng.choice([0x4EDA, 0x2B70, 0x1000, 0xFFA0, 0xFFF0, rng.randrange(0x10000)])
    ds.update({(at + i) & 0xFFFF: v for i, v in enumerate([length] + letters)})
    return call(name, ((DS_SEG, at),), ds=ds, frame=frame, ax=ax)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def world(club=3, mgr=1, level=2, count=2, ids=(5, 6), club_of=None):
    ds = {0xDCB9 + mgr: club}
    put_word(ds, 0xD686, count)
    for i, w in enumerate(ids, start=1):
        put_word(ds, 0xD1DA + 2 * i, w)
    p8 = {off('p8') + (w << 3): (club_of or {}).get(w, 0xEE) for w in ids}
    return dict(ds=ds, table={off('table') + 4: mgr}, teams={off('teams') + club * 0x3E - 7: level}, p8=p8)


named('0EA4: a manager without a club: nothing is done', *call('0EA4', ()))
named('0EA4: the set-up 0E7D with the kind 1 (the club\'s level in 1 ... 4), then 0DB2; the done byte ends the loop', *call('0EA4', (), script={'0DB2': [(0, 1)]}, **world(level=2)))
named('0EA4: the kind is 0 for the level 5', *call('0EA4', (), script={'0DB2': [(0, 1)]}, **world(level=5)))
named('0EA4: the key 2 with a listed player of the manager\'s own club: 0D49(the id at the cursor) and the set-up again', *call('0EA4', (), script={'0DB2': [(2, 1)]}, **world(club_of={5: 3})))
named('0EA4: the key 2 with a player of another club: 0D49 only', *call('0EA4', (), script={'0DB2': [(2, 1)]}, **world(club_of={5: 4})))
named('0EA4: the key 2 with an empty list: nothing', *call('0EA4', (), script={'0DB2': [(2, 1)]}, **world(count=0)))
named('0EA4: the keys 7 and 8 flip the kind and run the set-up again', *call('0EA4', (), script={'0DB2': [(7, 0), (8, 1)]}, **world(level=2)))
named('0EA4: any other key goes to the navigator 0FD7(the count, 0x14, ...) which moves the two locals', *call('0EA4', (), script={'0DB2': [(0x1B, 0), (2, 1)], '0FD7': [(3, 4)]}, **world(club_of={5: 3, 6: 3, 7: 3})))
named('0E7D: the screen 0085 and 0572(the byte at bp - 6); the word at bp - 2 and the byte at bp - 5 are 1', *call('0E7D', (), frame={-6: 1}))
named('6EDF: the string is copied (at most 0x50 letters), the screens 2B70 and 4EDA, the club\'s colour 0EE3(DS:DCB9[the word at bp + 8], 1, 1), the line at row 23', *call(
    '6EDF', ((REGION_SEG['text'], 0x10),), ds={0xDCB9 + 2: 9}, frame=fword(8, 2), text={0x10: 5, 0x11: 65, 0x12: 66, 0x13: 67, 0x14: 68, 0x15: 69}))
named('6EDF: a length above 0x50 is cut to 0x50', *call('6EDF', ((REGION_SEG['text'], 0x10),), text={0x10: 0x60, **{0x11 + i: 65 + i % 26 for i in range(0x60)}}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(250)]
    for level in range(0, 9):                                            # the kind: the level band 1 ... 4
        for club in (0, 1):
            cases.append(call('0EA4', (), script={'0DB2': [(0, 1)]}, **world(club=club, level=level)))
    for key in range(0, 12):
        for count in (0, 1):
            for own in (3, 4):
                cases.append(call('0EA4', (), script={'0DB2': [(key, 1)], '0FD7': [(2, 3)]}, **world(count=count, club_of={5: own})))
    for length in (0, 1, 0x4F, 0x50, 0x51, 0x52, 0xFF):                    # `6EDF`: the cut length
        cases.append(call('6EDF', ((REGION_SEG['text'], 0),), text={0: length, **{1 + i: 1 + i % 250 for i in range(0x60)}}))
    for done in range(0, 4):
        cases.append(call('0EA4', (), script={'0DB2': [(0, done), (0, 1)]}, **world()))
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
    return {'task': 'T297', 'what': 'the calls to the stubs and the bytes written by the routines 01EF:0EA4, 0E7D and 1B55:6EDF run as machine code from the listing bytes', 'cases': out}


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
    print(f'T297 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
