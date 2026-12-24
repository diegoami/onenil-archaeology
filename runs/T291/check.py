#!/usr/bin/env python3
"""T291: the scout's list routines `01EF:03BD`, `04A4`, `0572`, `0E7D` and `1B55:453D`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T291/check.py --check       the listing (digests of the five routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T291/check.py --record      write scout-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't291_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS_MODULE = _load('pins')
PINS, CITED = PINS_MODULE.PINS, PINS_MODULE.CITED
RECORD = HERE / 'scout-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 80), (2, 80), (3, 80)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ()
BYTE_VALUE = ()                                       # `28E1` returns a word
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
LIST_AT = 0xD1DA                                     # the id list in the data segment: the word i at `D1DA + 2 i`
POOL = list(range(1, 25))                            # the player numbers a squad holds
AGES = [0x10, 0x11, 0x12, 0x13, 0x14, 0xFF]
CLUBS = [1, 2, 3, 4]


def put_words(at, words):
    return {at + 2 * i + j: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


def ds_words(at, words):
    return {(at + 2 * i + j) & 0xFFFF: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


def players_state(rng, ids, clubs=CLUBS):
    """The 8-byte (club, age, key) and 15-byte (`+0xC`, `+0xD`) records of the players `ids`."""
    p8, players = {}, {}
    for w in ids:
        base = off('p8') + (w << 3 & 0xFFFF)
        p8[base] = rng.choice(clubs + [0, 0xFF])
        p8[base + 1] = rng.choice(AGES)
        p8[base + 7] = rng.choice([0, 1, 2, 3, 3, 5, 0xFF, rng.randrange(256)])
        rec = off('players') + (w * 15 & 0xFFFF)
        players[rec + 0xC] = rng.choice([0, 1, 255])
        players[rec + 0xD] = rng.choice([0, 1, 2, 2, 3])
    return {'p8': p8, 'players': players}


def squad_list(rng):
    return [rng.choice(POOL) if rng.random() < 0.75 else 0 for _ in range(20)]


def squad_at(club):
    return off('teams') + club * 0x3E - 0x3E


def merge(*parts):
    out = {}
    for part in parts:
        for key, v in part.items():
            out.setdefault(key, {}).update(v)
    return out


def scout_state(rng, manager_club, other_club):
    """A whole scout world: 176 places with clubs, their levels and squads, the two managers' clubs and lists; the list in the data segment holds stale entries."""
    ds, parts = {}, []
    for i in range(1, 0xB1):
        ds[0xD7D5 + i] = rng.choice(CLUBS + [0])
    m = rng.choice([1, 2])
    ds[0xDCB9 + m] = manager_club
    ds[0xDCBA], ds[0xDCBB] = rng.choice([manager_club, 0, other_club, 1]), rng.choice([other_club, 2, 0, manager_club])
    teams = {}
    ids = set()
    for c in CLUBS + [0]:
        squad = squad_list(rng)
        ids.update(squad)
        teams.update(put_words(squad_at(c), squad))
        teams[off('teams') + c * 0x3E - 7] = rng.choice([0, 1, 2, 3, 4, 5, 6, 7, 5, 3])
    table = {off('table') + 4: m}
    for at in (0x58, 0x80):
        lst = squad_list(rng)
        ids.update(lst)
        table.update(put_words(off('table') + at, lst))
    put_word(ds, 0xD686, rng.choice([0, 0, 5, 0x18F, 0x190]))
    ds.update(ds_words(LIST_AT + 2, [rng.choice(POOL) for _ in range(8)]))
    return dict(ds=ds, teams=teams, table=table, **players_state(rng, sorted(ids), CLUBS + [manager_club, other_club]))


def random_case(rng, name):
    if name == '03BD':
        n = rng.choice([1, 2, 3, 5, 8, 13, 30])
        ids = [rng.choice(POOL) for _ in range(n)]
        lo = min(rng.choice([1, 1, 1, 2, rng.randrange(1, n + 1)]), n)
        hi = rng.choice([n, n, max(lo, n - 1), rng.randrange(lo, n + 1)])
        ds = ds_words(LIST_AT + 2, ids)
        return call(name, (lo, hi), ds=ds, **players_state(rng, POOL))
    if name == '453D':
        ds = {}
        put_word(ds, 0xD686, rng.choice([0, 1, 0x18E, 0x18F, 0x190, 0x191, rng.randrange(0x200)]))
        return call(name, (rng.choice([0, 1, 7, 0xFFFF, rng.randrange(0x10000)]),), ds=ds)
    if name == '04A4':
        ids = squad_list(rng)
        m = rng.choice([0, 1, 2])
        ds = {0xDCB9 + m: rng.choice(CLUBS + [0, 0xFF])}
        put_word(ds, 0xD686, rng.choice([0, 3, 0x18F, 0x190, rng.randrange(0x200)]))
        key = rng.choice(['teams', 'table'])
        at = rng.choice([off('teams') + 0x3E * 9, 0x3000, rng.randrange(0x3F00)]) if key == 'teams' else rng.randrange(0x3F00)
        regions = merge(players_state(rng, POOL), {key: put_words(at, ids)}, {'table': {off('table') + 4: m}} if key != 'table' else {})
        return call(name, ((REGION_SEG[key], at),), ds=ds, frame={k: rng.randrange(256) for k in range(-0x20, 0x20)}, **regions)
    club, other = rng.choice(CLUBS), rng.choice(CLUBS)
    world = scout_state(rng, club, other)
    if name == '0572':
        return call(name, (rng.choice([0, 1, 0x101, 2, 0xFF]),), **world)
    frame = {k: rng.randrange(256) for k in range(-0x20, 0x20)}
    frame[-6] = rng.choice([0, 1, 1, 2, 0x80])
    return call(name, (), frame=frame, **world)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def keyed(keys, ids):
    """The key byte (+7 of the 8-byte record) of each id: `keys` {id: key}."""
    return {'p8': {off('p8') + (w << 3) + 7: keys[w] for w in ids}}


named('03BD: a list sorted ascending by the key byte (+7 of the 8-byte record) of each id: 5 ids with the keys 9 1 7 3 5', *call('03BD', (1, 5), ds=ds_words(LIST_AT + 2, [10, 11, 12, 13, 14]), **keyed({10: 9, 11: 1, 12: 7, 13: 3, 14: 5}, [10, 11, 12, 13, 14])))
named('03BD: a list already sorted is not changed (equal keys are not an order)', *call('03BD', (1, 4), ds=ds_words(LIST_AT + 2, [10, 11, 12, 13]), **keyed({10: 1, 11: 1, 12: 2, 13: 2}, [10, 11, 12, 13])))
named('03BD: a range of one place does nothing; a range inside the list sorts only that range', *call('03BD', (2, 4), ds=ds_words(LIST_AT + 2, [10, 11, 12, 13, 14]), **keyed({10: 9, 11: 5, 12: 4, 13: 3, 14: 1}, [10, 11, 12, 13, 14])))
named('453D: an id is appended at the count + 1 and the count rises, up to 400', *call('453D', (77,), ds={0xD686: 2}))
named('453D: at 400 nothing is appended', *call('453D', (77,), ds={0xD686: 0x90, 0xD687: 0x01}))
named('04A4: a player of another club, aged 18 or more, with the byte +0xD at 2 or the byte +0xC at 0 is offered (appended)', *call(
    '04A4', ((REGION_SEG['teams'], off('teams') + 0x3E * 9),), ds={0xDCB9 + 1: 1}, table={off('table') + 4: 1}, teams=put_words(off('teams') + 0x3E * 9, [5, 6, 7, 8, 9, 0, 10]),
    p8={off('p8') + 8 * 5: 2, off('p8') + 8 * 5 + 1: 0x12, off('p8') + 8 * 6: 1, off('p8') + 8 * 6 + 1: 0x14, off('p8') + 8 * 7: 2, off('p8') + 8 * 7 + 1: 0x11, off('p8') + 8 * 8: 2, off('p8') + 8 * 8 + 1: 0x13,
        off('p8') + 8 * 9: 3, off('p8') + 8 * 9 + 1: 0x13, off('p8') + 8 * 10: 3, off('p8') + 8 * 10 + 1: 0x13},
    players={off('players') + 15 * 5 + 0xD: 2, off('players') + 15 * 5 + 0xC: 1, off('players') + 15 * 8 + 0xC: 1, off('players') + 15 * 9 + 0xC: 0, off('players') + 15 * 10 + 0xD: 1, off('players') + 15 * 10 + 0xC: 1}))
named('0E7D: the frame\'s word at bp - 2 is 1, the byte at bp - 5 is 1, the stored screen 0085 is drawn and 0572 is run with the byte at bp - 6', *call('0E7D', (), ds={0xD7D5 + 1: 1, 0xDCB9 + 1: 1}, frame={-6: 1}, table={off('table') + 4: 1}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(60 if name in ('0572', '0E7D') else 200)]
    for n in range(1, 26):                                               # `03BD`: every length, keys with runs of equal values and reversed
        for pattern in ('rev', 'same', 'saw', 'rand'):
            ids = list(range(1, n + 1))
            keys = {w: ({'rev': n - w, 'same': 3, 'saw': w % 3, 'rand': rng.randrange(8)})[pattern] for w in ids}
            cases.append(call('03BD', (1, n), ds=ds_words(LIST_AT + 2, ids), **keyed(keys, ids)))
    for count in (0, 1, 2, 0x18E, 0x18F, 0x190, 0x191):                  # `453D` and `04A4` at the cap
        cases.append(call('453D', (5,), ds={0xD686: count & 0xFF, 0xD687: count >> 8}))
    for age in (0x10, 0x11, 0x12, 0x13):
        for c, d in ((0, 0), (1, 0), (0, 2), (1, 2), (1, 1), (0, 1)):
            for club in (1, 2):
                cases.append(call('04A4', ((REGION_SEG['teams'], off('teams') + 0x3E * 9),), ds={0xDCB9 + 1: 2}, table={off('table') + 4: 1}, teams=put_words(off('teams') + 0x3E * 9, [5]),
                                  p8={off('p8') + 40: club, off('p8') + 41: age}, players={off('players') + 75 + 0xC: c, off('players') + 75 + 0xD: d}))
    for level in range(0, 8):                                            # `0572`: the level band 1 ... 5 against the kind byte
        for kind in (0, 1, 0x100, 0x101):
            rng2 = random.Random(level * 7 + kind)
            world = scout_state(rng2, 1, 2)
            world['teams'].update({off('teams') + c * 0x3E - 7: level for c in CLUBS + [0]})
            cases.append(call('0572', (kind,), **world))
    for first, second in ((9, 1), (1, 9), (4, 4)):                       # `0572`: a list of exactly two ids is sorted (the sort runs from a count of 2)
        cases.append(call('0572', (1,), ds={0xD7D5 + 1: 1, 0xDCB9 + 1: 2}, table={off('table') + 4: 1}, teams={**put_words(squad_at(1), [5, 6]), off('teams') + 1 * 0x3E - 7: 3},
                          p8={off('p8') + 8 * 5: 0xEE, off('p8') + 8 * 5 + 1: 0x14, off('p8') + 8 * 5 + 7: first, off('p8') + 8 * 6: 0xEE, off('p8') + 8 * 6 + 1: 0x14, off('p8') + 8 * 6 + 7: second}))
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
    return {'task': 'T291', 'what': 'the calls to the stubs and the bytes written by the routines 01EF:03BD, 04A4, 0572, 0E7D and 1B55:453D run as machine code from the listing bytes', 'cases': out}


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
    print(f'T291 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
