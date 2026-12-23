#!/usr/bin/env python3
"""T273: the match engine's routines `0AB9:A5BE`, `A613`, `A741`, `A7BB`, `AC52`, `B52C`, `C358`, `C4B3`, `E4CA`, `E532`, `0060`, `0020` and `1998:0085`, `0273`: the listing they are run from, the tables they read,
the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T273/check.py --check       the listing (digests of the routines and of the runtime's callees, every instruction of the fourteen), the tables, the rule against the machine code on the named calls,
                                             on seeded random states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions, the list, the fill region, the frames)
    python3 runs/T273/check.py --record      write routines-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't273_{name}', HERE / f'{name}.py')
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
TABLE_RANGES = [(0xC67, 0xC73), (0x8DC, 0x8DC + 80), (0x95A, 0x95A + 16)]      # the roles `A613` counts and their limits, the layout flags `0060` tests, the offsets `0060` adds
TABLES_SHA = 'ec44e54a198b9f599ccbbe7d1db7466061fa6546ec6bbf83a3a88656458fb2ef'
FUZZ = [(1, 60), (2, 60), (3, 60), (4, 60)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
BYTE_VALUE = ('B52C', '1998:0273')                # the routines that return a byte (compared in the low byte of AX: the high byte is stale)
FL, FH = ORACLE.FRAME_LOW, ORACLE.FRAME_HIGH
LIST_SEG, LIST_SIZE, LIST_OFF = ORACLE.LIST
FILL_SEG, FILL_SIZE, FILL_OFF = ORACLE.FILL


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


def tables():
    return b''.join(ORACLE.T256.data_bytes(lo, hi) for lo, hi in TABLE_RANGES)


def table_problems(raw=None, model=MODEL):
    """The data tables the routines index against the model's addresses."""
    raw = tables() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLES_SHA:
        problems.append('the tables at DS:0C67, 08DC and 095A changed')
    if raw[:12] != bytes([4, 2, 5, 6, 7, 8, 0, 1, 0, 0, 0, 0]) or (model.REPLACE_TABLES, model.FILL_TABLE, model.LAYOUT_TABLE) != ((0xC67, 0xC6D), 0x95A, 0x8DC):
        problems.append(f'the model\'s tables differ from the data: {list(raw[:12])}')
    return problems


# ---------------------------------------------------------------- the cases: a call is (routine, the words pushed, a spec of the bytes it changes from the initial data and from zero)

REGION_KEYS = list(ORACLE.REGIONS)
BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put_word(table, at, value):
    table[at], table[at + 1] = value & 0xFF, value >> 8 & 0xFF


def frame_spec(rng=None, list_pointer=True, k=None, team=None, fill=False, attr=None, child=None):
    """A frame window: noise (when `rng`), the far pointer to the list at `bp + 6` (or the word `k` there), the byte `team` at `bp - 1`, the far pointer to the fill region at `bp - 0xA` and the word `attr` at `bp + 4`."""
    f = {i: rng.randrange(256) for i in range(FL + FH)} if rng else {}
    if list_pointer and k is None:
        put_word(f, FL + 6, LIST_OFF)
        put_word(f, FL + 8, LIST_SEG)
    if k is not None:
        put_word(f, FL + 6, k)
    if team is not None:
        f[FL - 1] = team & 0xFF
    if fill:
        put_word(f, FL - 0xA, FILL_OFF)
        put_word(f, FL - 8, FILL_SEG)
    if attr is not None:
        put_word(f, FL + 4, attr)
    if child is not None:
        put_word(f, FL + 4, ORACLE.FRAME)
        put_word(f, FL + 6, child)
    return f


def call(name, args=(), ds=None, frame=None, frame2=None, lst=None, script=None, **regions):
    """A call: `ds` {address: byte}, `frame` and `frame2` windows (`frame_spec`), `lst` {index: byte}, regions by name {index: byte}, `script` {stub: [answers]}."""
    spec = {'ds': dict(ds or {}), 'frame': dict(frame or {}), 'frame2': dict(frame2 or {}), 'lst': dict(lst or {}), 'script': {k: list(v) for k, v in (script or {}).items()}}
    spec.update({k: dict(v) for k, v in regions.items()})
    return name, tuple(args), spec


def ids_list(ids):
    out = {}
    for i, pid in enumerate(ids):
        put_word(out, LIST_OFF + 2 * i, pid)
    return out


def off(key):
    return ORACLE.REGIONS[key][2]


def r8(i, j):
    """The index of byte `j` of the 8-byte row `i` in the rows region."""
    return off('rows') + 8 * i + j


def r15(i, j):
    return off('rows15') + 15 * i + j


def roles_rows(roles):
    """`rows` {8 id + 6: role}."""
    return {r8(pid, 6): r for pid, r in roles.items()}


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
    window = FL + FH

    def made(size, d):
        b = bytearray(size)
        for i, v in d.items():
            b[i] = v
        return bytes(b)
    return {'ds': bytes(ds), 'regions': regions, 'frame': made(window, spec['frame']), 'frame2': made(window, spec['frame2']), 'lst': made(LIST_SIZE, spec['lst']), 'fill': made(FILL_SIZE, spec.get('fill', {}))}


def diff_state(old, new):
    """What differs: {part: [(index, new byte)]} over the data segment, the regions, the list, the fill region and the frames."""
    out = {}
    pairs = [('ds', old['ds'], new['ds']), ('lst', old['lst'], new['lst']), ('fill', old['fill'], new['fill']), ('frame', old['frame'], new['frame']), ('frame2', old['frame2'], new['frame2'])]
    pairs += [(k, old['regions'][k], new['regions'][k]) for k in REGION_KEYS]
    for key, a, b in pairs:
        if len(a) == len(b):
            d = [(m.start(), b[m.start()]) for m in re.finditer(rb'[^\x00]', (int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')).to_bytes(len(a), 'little'))]      # the bytes that differ (the xor is zero elsewhere)
        else:                                   # a rule that changed the length of a part
            d = [(i, b[i]) for i in range(len(b)) if a[i] != b[i]]
        if d:
            out[key] = d
    return out


HELPERS = []


def machine(name, args, spec):
    """The routine run by Unicorn on the state the spec builds: {'value', 'calls', 'balanced', 'diff'} or {'error'}."""
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    st = build_state(spec)
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], st['frame'], st['frame2'], st['lst'], st['fill'], spec['script'])
    if 'error' in got:
        return got
    new = {'ds': bytes(got['ds']), 'regions': got['regions'], 'lst': got['lst'], 'fill': got['fill'], 'frame': got['frame'], 'frame2': got['frame2']}
    return {'value': got['ax'] & 0xFF if name in BYTE_VALUE else None, 'calls': got['calls'], 'balanced': got['balanced'], 'diff': diff_state(st, new)}


def rule(name, args, spec, model):
    st = build_state(spec)
    value, calls, out = model.rule(name, list(args), st, spec['script'])
    new = {'ds': bytes(out['ds']), 'regions': {k: bytes(v) for k, v in out['regions'].items()}, 'lst': bytes(out['lst']), 'fill': bytes(out['fill']), 'frame': bytes(out['frame']), 'frame2': bytes(out['frame2'])}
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
        parts = [k for k in ('value', 'calls', 'balanced') if got[k] != want[k]] + [k for k in sorted(set(got['diff']) | set(want['diff'])) if got['diff'].get(k) != want['diff'].get(k)]
        return f'{name}{args}: the routine gives {want["value"]} calls {want["calls"]}, the rule {got["value"]} calls {got["calls"]}; differs in {parts}'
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
                break                      # a rule that fails five calls is found
    return problems


# ---------------------------------------------------------------- the generators

STALE = [0, 0, 1, 0x100, 0x5501, 0xFF00, 0x7F]          # answers of a byte function: the high byte is stale (the routines test the low byte)


def role_ids(rng, count=11):
    return [rng.choice([1, 2, 3, 5, 9, 17, 40, 41, 100, 150]) for _ in range(count)]


def list_case(rng, name, args=()):
    ids = role_ids(rng, 11 + rng.choice([0, 3, 5]))                  # the words after the eleventh are not looked at
    roles = {pid: rng.choice([0, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6, 7, 8, 9, 10, 11, 12, 13]) for pid in ids}
    script = {'4F89': [rng.choice(STALE) for _ in range(rng.choice([0, 4, 26]))]}      # a script that runs out answers 0
    ds = {}
    if name == 'A613' and rng.random() < 0.4:                       # the tables are data: other roles and limits
        ds = {0xC67 + j: rng.choice([0, 1, 2, 5, 6, 7, 8, 13]) for j in range(6)} | {0xC6D + j: rng.choice([0, 0, 1, 2]) for j in range(7)}
    return call(name, args, ds=ds, frame=frame_spec(rng), lst=ids_list(ids), script=script, rows=roles_rows(roles))


def random_case(rng, name):
    """A structured random call of the routine."""
    if name in ('A5BE', 'A741', 'A7BB'):
        return list_case(rng, name)
    if name == 'A613':
        return list_case(rng, name, (rng.choice([2, 2, 3, 0, 1, 0x102, 5]),))
    if name == 'AC52':
        p = rng.choice([0, 1, 2, 3, 7])
        return call(name, (p,), ds={0xD91: rng.choice([0, 1, 5])}, rows={r8(i, j): rng.choice([0, 1, 5, 0x11, 0x12, 0x13, 0x80, 0xFF]) for i in range(1, 8) for j in (1, 6, 7)})
    if name == 'B52C':
        team = rng.choice([0, 1, 2, 5, 0xFF, 0x80, 0x7F, 3])
        w = rng.choice([0, 1, 7, 0x100, 0x1234, 0xFFFF])
        base = (s8(team) * 0x21 + 0xD0E3) & 0xFFFF
        ds = {}
        for k in range(0, 14):
            put_word(ds, (base + 3 * k) & 0xFFFF, rng.choice([w, w, 1, 2, w ^ 0x100]) if rng.random() < 0.3 else rng.randrange(0x10000))
        return call(name, (w,), ds=ds, frame=frame_spec(rng, team=team))
    if name == 'C358':
        p = rng.choice([0, 1, 2, 3])
        rows15 = {r15(i, j): rng.choice([0, 1, 7]) for i in range(1, 4) for j in (0xC, 0xD)}
        return call(name, (p,), rows={r8(i, 1): rng.choice([0x10, 0x11, 0x12, 0x13, 0xFF, 0]) for i in range(1, 4)}, rows15=rows15,
                    table={off('table') + 4: rng.randrange(256)}, script={'36B5': [rng.choice(STALE)]})
    if name == 'C4B3':
        return call(name, (rng.randrange(0x10000), rng.randrange(0x10000)), ds={0xDE88: rng.randrange(256), 0xDE8A: rng.randrange(256), 0xCD4: rng.randrange(256)})
    if name in ('E4CA', 'E532'):
        return club_case(rng, name)
    if name in ('0060', '0020'):
        return fill_case(rng, name)
    if name == '1998:0085':
        return call(name)
    if name == '1998:0273':
        w8, w6 = rng.choice([0, 1, 2, 3]), rng.choice([0xB, 0xC, 0x16, 0x21, 0x2B, 0x35, 0x36, 0x10C, 0x20C, 1, 0])
        return call(name, (w8, w6), lineup={i: rng.choice([5, 6, 7, 8, 9, 0]) for i in range(0, 0x200)})
    raise KeyError(name)


def s8(v):
    v &= 0xFF
    return v - 256 if v & 0x80 else v


def club_case(rng, name):
    w = rng.choice([0, 1, 2, 3])
    k = rng.choice([1, 2, 3, 5, 11])
    a1, a2 = rng.choice([0, 1, 2, 3, 5, 0x0F, 0xFE]), rng.choice([0, 1, 2, 3, 5, 0x0F, 0xFB])         # DS:D086 and D087 (the goals)
    ds = {0xD086: a1, 0xD087: a2, 0xD6DD: rng.choice([0, 0, 1, 1, 1])}
    cb = ORACLE.REGIONS['club'][2] + 0x2E * w
    club = {cb - 0x18: rng.choice([0, 0x10, 0x01, 0x11, 0x21, 0x12, 0x30, 0x03, 0x77, 0xFF, 0x0F, 0xF0]), cb - 0x14: rng.choice([0, 0x10, 0x01, 0x11, 0x21, 0x12, 0x30, 0x03, 0x77, 0xFF, 0x0F, 0xF0])}
    lineup = {}
    for j in range(0, 4):
        for kk in range(0, 14):
            lineup[ORACLE.REGIONS['lineup'][2] + 0xAE * j + 3 * kk - 0xB0] = rng.choice([0, 1, 2, 5, 9])
    teams = {ORACLE.REGIONS['teams'][2] + 0x3E * b - 7: rng.randrange(256) for b in range(0, 10)}
    if name == 'E4CA':
        off = cb - 0x1A + rng.choice([0, 4])
        return call(name, (off,), ds=ds, frame=frame_spec(rng, list_pointer=False, k=k), frame2=frame_spec(rng, list_pointer=False, child=w), club=club, lineup=lineup, teams=teams)
    return call(name, (w,), ds=ds, frame=frame_spec(rng, list_pointer=False, k=k), club=club, lineup=lineup, teams=teams)


def fill_case(rng, name):
    attr = rng.randrange(0x10000)
    ds = {}
    for i in range(1, 8):
        for b in range(0, 10):
            ds[0x8DC + 10 * i + b] = rng.choice([0, 0, 1, 1, 0xFF])
    if name == '0020':
        return call(name, (rng.choice([0, 1, 2, 0x30, 0x2A0]),), frame=frame_spec(rng, fill=True, attr=attr, list_pointer=False))
    return call(name, (rng.choice([0, 1, 2, 5, 7, 8, 9]), rng.choice([0, 1, 0x20, 0x101])), ds=ds, frame=frame_spec(rng, fill=True, attr=attr, list_pointer=False))


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def quiet(lst_ids, roles, script=None, args=(), name=None):
    return call(name, args, frame=frame_spec(), lst=ids_list(lst_ids), rows=roles_rows(roles), script=script or {})


ID11 = [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
ROLES0 = {pid: 5 for pid in ID11}
named('A5BE: the first acceptable player of slots 2 ... 11 gets the role 0 (slot 1 is not looked at)', *call('A5BE', frame=frame_spec(), lst=ids_list(ID11), rows=roles_rows(ROLES0), script={'4F89': [1, 0]}))
named('A5BE: when slots 2 ... 11 are all refused nothing is written (ten calls to 4F89)', *call('A5BE', frame=frame_spec(), lst=ids_list(ID11), rows=roles_rows(ROLES0), script={'4F89': [1] * 10}))
named('A613: more than one acceptable player with the role 2 makes the first of them take the role w (3); the table is walked from its row 1', *call('A613', (3,), frame=frame_spec(), lst=ids_list(ID11), rows=roles_rows({**ROLES0, 10: 2, 11: 2, 12: 2}), script={'4F89': [0] * 22}))
named('A613: w = 2 starts the table at its second row (role 2 is skipped: one of the role 5 is taken)', *call('A613', (2,), frame=frame_spec(), lst=ids_list(ID11), rows=roles_rows({**ROLES0, 10: 2, 11: 2, 12: 2, 13: 5, 14: 5}), script={'4F89': [0] * 22}))
named('A741: an acceptable player with the role 3 or 4 gets the role 2', *call('A741', frame=frame_spec(), lst=ids_list(ID11), rows=roles_rows({**ROLES0, 10: 3, 11: 4, 12: 5, 13: 3}), script={'4F89': [0, 0, 0, 1]}))
named('A7BB: the first acceptable player with a role from 9 to 11 gets the role 13', *call('A7BB', frame=frame_spec(), lst=ids_list(ID11), rows=roles_rows({**ROLES0, 11: 9, 12: 0xB, 13: 0xC}), script={'4F89': [1, 0]}))
named('AC52: a record with the byte +1 above 0x11 takes the role from its byte +7; the data flag 0D91 calls 10B9', *call('AC52', (2,), ds={0xD91: 1}, rows={r8(2, 1): 0x12, r8(2, 7): 9, r8(2, 6): 3}))
named('AC52: id 0 does nothing', *call('AC52', (0,), ds={0xD91: 1}, rows={r8(0, 1): 0x12, r8(0, 7): 9}))
named('B52C: the id is not among the eleven slots of the team: 1', *call('B52C', (7,), frame=frame_spec(team=1)))
named('B52C: the id is in one slot of the team: 0', *call('B52C', (0x1234,), ds={0xD0E3 + 0x21 + 3 * 4: 0x34, 0xD0E3 + 0x21 + 3 * 4 + 1: 0x12}, frame=frame_spec(team=1)))
named('C358: a record whose byte +1 is below 0x12 returns at once', *call('C358', (2,), rows={r8(2, 1): 0x11}, script={'36B5': [1]}))
named('C358: the byte +1 at 0x12 and 36B5 non-zero: the message of the chairman (232A:0098, 24BC:0702)', *call('C358', (2,), rows={r8(2, 1): 0x12}, table={off('table') + 4: 7}, script={'36B5': [1]}))
named('C358: 36B5 answers 0 in its low byte (0x100) and the byte +0xC of the 15-byte row is set: the byte +0xD := 0', *call('C358', (2,), rows={r8(2, 1): 0x12}, rows15={r15(2, 0xC): 1, r15(2, 0xD): 9}, script={'36B5': [0x100]}))
named('C358: 36B5 zero and the byte +0xC clear: C0A3(p, 0, 0)', *call('C358', (2,), rows={r8(2, 1): 0x12}, script={'36B5': [0]}))
named('C4B3: the first word\'s low byte goes to DS:0CD4, DS:DE88 to DE8A, DE88 := 2', *call('C4B3', (0x1234, 0x56), ds={0xDE88: 9, 0xDE8A: 3}))
named('E4CA: the byte D086 + 16 D087 at +2 of the pointer, the lineup byte at +0 and that team\'s byte at +1', *call('E4CA', (0x100 - 0x1A + 0x2E * 2,), ds={0xD086: 3, 0xD087: 1}, frame=frame_spec(list_pointer=False, k=2), frame2=frame_spec(list_pointer=False, child=1),
                                                                                                         lineup={0x100 + 0xAE * 1 + 6 - 0xB0: 2}, teams={0x100 + 0x3E * 2 - 7: 0x77}))
named('E532: nothing when DS:D6DD is zero', *call('E532', (1,), ds={0xD086: 5, 0xD087: 0, 0xD6DD: 0}, frame=frame_spec(list_pointer=False, k=2)))
named('E532: a win by more than the club\'s record (nibble difference) and above 0: E4CA at -0x1A', *call('E532', (1,), ds={0xD086: 5, 0xD087: 0, 0xD6DD: 1}, frame=frame_spec(list_pointer=False, k=2),
                                                                                                      club={0x100 + 0x2E - 0x18: 0x21}, lineup={0x100 + 0xAE + 6 - 0xB0: 2}, teams={0x100 + 0x3E * 2 - 7: 4}))
named('E532: a defeat by more than the record (below 0): E4CA at -0x16', *call('E532', (1,), ds={0xD086: 0, 0xD087: 5, 0xD6DD: 1}, frame=frame_spec(list_pointer=False, k=2),
                                                                              club={0x100 + 0x2E - 0x14: 0x21}, lineup={0x100 + 0xAE + 6 - 0xB0: 2}, teams={0x100 + 0x3E * 2 - 7: 4}))
named('0020: two words at x and x + 0x50 of the fill region: the attribute + 0xDC and + 0xDB', *call('0020', (3,), frame=frame_spec(list_pointer=False, fill=True, attr=0x1700)))
NO_FLAGS = {0x8DC + 10 * i + b: 0 for i in range(1, 8) for b in range(0, 10)}
named('0060: with the flags of the rows 2 and 5 at the byte 1 set (and no other): row 2 fills four words from w + 0xA0 with the attribute + 0xDF, row 5 calls 0020 for w + 0xA0', *call('0060', (1, 0x10), ds={**NO_FLAGS, 0x8DC + 10 * 2 + 1: 1, 0x8DC + 10 * 5 + 1: 1}, frame=frame_spec(list_pointer=False, fill=True, attr=0x1700)))
named('1998:0273: a slot of the kind 7 and the number 0x2C: 0 (the kind 6 with 0x21 is 0 too)', *call('1998:0273', (1, 0x2C), lineup={0x100 + 0xAE + 3 * 0x2C - 0xB1: 7}))
named('1998:0273: the kind 6 and the number 0x21: 0', *call('1998:0273', (1, 0x21), lineup={0x100 + 0xAE + 3 * 0x21 - 0xB1: 6}))
named('1998:0085: reads the vector of interrupt 0x1C into DS:D1D0 (26B8:007C)', *call('1998:0085'))
named('1998:0273: a slot of the kind 6 and the number 0xC or 0x16: 1', *call('1998:0273', (1, 0xC), lineup={0x100 + 0xAE + 3 * 0xC - 0xB1: 6}))
named('1998:0273: a slot of the kind 7 or 8 and one of the numbers 0xC 0x16 0x21 0x2B 0x35: 1, another number 0', *call('1998:0273', (1, 0x2B), lineup={0x100 + 0xAE + 3 * 0x2B - 0xB1: 8}))


def boundary_cases():
    """Structured calls of each routine, and the thresholds each side."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(150)]
    ids = ID11
    for roles in ([2, 2], [2, 2, 2], [5], [5, 5], [6], [7], [8], [4], [4, 4], [3]):                      # `A613`'s limits: each role of the table at its count and one more
        for w in (2, 3, 0x102):
            for rejected in (0, 1):
                rows = roles_rows({**ROLES0, **{ids[i]: r for i, r in enumerate(roles)}})
                script = {'4F89': ([1] * rejected + [0] * 30)}
                cases.append(call('A613', (w,), frame=frame_spec(), lst=ids_list(ids), rows=rows, script=script))
    for role in range(0, 14):
        for answer in (0, 1, 0x100):
            for slot in (0, 1, 10):
                rows = roles_rows({**ROLES0, ids[slot]: role})
                for name in ('A741', 'A7BB'):
                    cases.append(call(name, frame=frame_spec(), lst=ids_list(ids), rows=rows, script={'4F89': [answer] * 12}))
    for slot in range(0, 11):
        for name in ('A5BE',):
            for before in (0, 1):
                cases.append(call(name, frame=frame_spec(), lst=ids_list(ids), rows=roles_rows(ROLES0), script={'4F89': [1] * slot + [0, before]}))
    for p in (0, 1, 2):
        for b1 in (0x10, 0x11, 0x12, 0x13, 0x80):
            for d91 in (0, 1):
                cases.append(call('AC52', (p,), ds={0xD91: d91}, rows={r8(p, 1): b1, r8(p, 6): 3, r8(p, 7): 9}))
                cases.append(call('C358', (p,), rows={r8(p, 1): b1}, rows15={r15(p, 0xC): d91, r15(p, 0xD): 5}, table={off('table') + 4: 9}, script={'36B5': [d91 * 0x100]}))
                cases.append(call('C358', (p,), rows={r8(p, 1): b1}, rows15={r15(p, 0xC): d91, r15(p, 0xD): 5}, table={off('table') + 4: 9}, script={'36B5': [d91 + 1]}))
    for team in (0, 1, 0x7F, 0x80, 0xFF):
        for k in range(1, 13):
            w = 0x4321
            at = (s8(team) * 0x21 + 3 * k + 0xD0E3) & 0xFFFF
            ds = {at: 0x21, at + 1: 0x43}
            cases.append(call('B52C', (w,), ds=ds, frame=frame_spec(team=team)))
            cases.append(call('B52C', (w,), ds={at: 0x21, at + 1: 0x44}, frame=frame_spec(team=team)))
            cases.append(call('B52C', (w,), ds={at: 0x22, at + 1: 0x43}, frame=frame_spec(team=team)))
    for a1 in (0, 1, 2, 3, 4, 0xFE, 0xFF):
        for a2 in (0, 1, 2, 0xFF):
            for nib in (0x00, 0x10, 0x01, 0x20, 0x02, 0x11, 0x21, 0x12, 0x31, 0x13, 0x30, 0x03, 0xF0, 0x0F):
                for flag in (0, 1):
                    cb = 0x100 + 0x2E
                    club = {cb - 0x18: nib, cb - 0x14: nib}
                    cases.append(call('E532', (1,), ds={0xD086: a1, 0xD087: a2, 0xD6DD: flag}, frame=frame_spec(list_pointer=False, k=3), club=club, lineup={0x100 + 0xAE + 9 - 0xB0: 3}, teams={0x100 + 0x3E * 3 - 7: 6}))
    for b in range(0, 10):
        for i in range(1, 8):
            for w in (0, 1, 0xFFFF):
                cases.append(call('0060', (b, w), ds={0x8DC + 10 * i + b: 1}, frame=frame_spec(list_pointer=False, fill=True, attr=0x0A00)))
    for b in range(0, 11):
        for w6 in (0xB, 0xC, 0x16, 0x21, 0x2B, 0x35, 0x36, 0x10C, 0x20, 0x2A):
            cases.append(call('1998:0273', (2, w6), lineup={0x100 + 0xAE * 2 + 3 * (w6 & 0xFFFF) - 0xB1: b}))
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
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'value': want['value'], 'calls': want['calls'], 'balanced': want['balanced'], 'changed': want['diff']})
    return {'task': 'T273', 'what': 'the values, the calls to the stubs and the bytes written by the routines 0AB9:A5BE, A613, A741, A7BB, AC52, B52C, C358, C4B3, E4CA, E532, 0060, 0020 and 1998:0085, 0273 run as machine code from the listing bytes', 'cases': out}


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
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T273 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, the tables, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
