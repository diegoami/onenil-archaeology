#!/usr/bin/env python3
"""T376: the runtime's exit routine (`26C9:0116`, its entry `011A`) with the file closing `05C6` and the console output it reaches: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T376/check.py --check       the listing (digests of the ten routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T376/check.py --record      write exit-r0001.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'exit-r0001.json'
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
    return {'ds': bytes(ORACLE.with_pointers(ds)), 'regions': regions, 'frame': bytes(frame), 'ax': spec['ax'], 'regs': {k.lower(): v for k, v in spec['reg'].items()}, 'cs': {o: ORACLE.image()[0x26C9 * 16 + o] for o in range(0x239, 0x265)}}      # the harness writes the far pointers last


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
    got = HELPERS[0].run(name, list(args), st['ds'], st['regions'], spec['script'], st['frame'], st['ax'], regs={k.upper(): v for k, v in st['regs'].items()})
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


def stub_pointer(choice):
    """The far pointer (offset, segment) of a file record's stub."""
    return {'FNA': (0x0000, 0x4D01), 'FNB': (0x0100, 0x4E02)}[choice]


def exit_case(rng, entry=None, ax=None, cx=None, bx=None, head=None, nodes=None, psp=None, proc=None, modes=None, script=None, vectors=True):
    """A call of the exit routine: the error address, the overlay list, the exit procedure, the two file records and the saved vectors."""
    entry = rng.choice(['HALT', 'ERR', 'ERR']) if entry is None else entry
    ds = {}
    ax = rng.choice([0, 1, 9, 10, 99, 100, 101, 199, 200, 255, 0x1234, 0xFF00, rng.randrange(0x10000)]) if ax is None else ax
    cx = rng.choice([0, 1, 0x20, 0xFFF0, rng.randrange(0x10000)]) if cx is None else cx
    bx = rng.choice([0, 0x2A00, 0x1000, 0x1234, 0x2010, 0x2860, rng.randrange(0x10000)]) if bx is None else bx
    head = rng.choice([0, 0xD200, 0xD300]) if head is None else head
    setw(ds, 0xA4EE, head)
    setw(ds, 0xA516, rng.choice([0, 0x10, 0x1000, 0x2850]) if psp is None else psp)
    ov = {'ov1': {}, 'ov2': {}}
    if nodes is None:
        nodes = []
        for i in range(2):
            base = rng.choice([0, 0x1000, 0x2000, 0x2A00 - 0x20, 0x29F0, 0x2860, 0xFFF0])
            nodes.append((base, rng.choice([0, 0x100, 0x400, 0x1000, 0xF000, 0xFFFF]), rng.choice([0, 0xD300]) if i == 0 else 0))      # the list is not a ring
    for key, (base, size, nxt) in zip(('ov1', 'ov2'), nodes):
        setw(ov[key], 0x10, base)
        setw(ov[key], 8, size)
        setw(ov[key], 0x14, nxt)
    proc = rng.choice([None, None, 'one', 'chain']) if proc is None else proc
    if proc:
        setw(ds, 0xA50C, 0x0010)
        setw(ds, 0xA50E, 0x4F03)
    else:
        setw(ds, 0xA50C, 0)
        setw(ds, 0xA50E, 0)
    modes = [rng.choice([0xD7B1, 0xD7B2, 0xD7B0, 0xD7B1, 0xD7B2, 0, 0x1234]) for _ in range(2)] if modes is None else modes
    for record, mode in zip((0xF926, 0xFA26), modes):
        setw(ds, record + 2, mode)
        for offset in (0x14, 0x1C):
            off, seg = stub_pointer(rng.choice(['FNA', 'FNB']))
            setw(ds, record + offset, off)
            setw(ds, record + offset + 2, seg)
    if rng.random() < 0.5:
        setw(ds, 0xA51A, rng.randrange(1, 0x10000))
    if vectors:
        for k in range(rng.choice([0, 3, 10])):
            ds[0xFB26 + rng.randrange(76)] = rng.randrange(256)
    if script is None:
        script = {'FNA': [rng.choice([0, 0, 0x67, 0xFFFF, 0x100]) for _ in range(4)], 'FNB': [rng.choice([0, 1, 0xCB, 0x8000, 0]) for _ in range(4)]}
        if proc:
            script['exitp'] = [(0x10, 0x4F03)] * (1 if proc == 'chain' else 0) + [rng.choice([(0, 0), None])]
    reg = {} if entry == 'HALT' else {'CX': cx, 'BX': bx}
    return call(entry, (), ax=ax, ds=ds, reg=reg, script=script, **ov)


def random_case(rng, name):
    return exit_case(rng, entry=name)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def tidy(extra=None):
    """The data of a call with no error address, no overlay list, no exit procedure and the two files not open."""
    ds = {}
    for at in (0xA4EE, 0xA50C, 0xA50E, 0xA516):
        setw(ds, at, 0)
    for record in (0xF926, 0xFA26):
        setw(ds, record + 2, 0)
    ds.update(extra or {})
    return ds


def with_records(ds, modes):
    ds = dict(ds)
    for record, mode in zip((0xF926, 0xFA26), modes):
        setw(ds, record + 2, mode)
        for offset, choice in ((0x14, 'FNA'), (0x1C, 'FNB')):
            off, seg = stub_pointer(choice)
            setw(ds, record + offset, off)
            setw(ds, record + offset + 2, seg)
    return ds


nm('HALT: the exit code is stored in DS:A510; no error address (DS:A512, A514 are 0); both files not open (DS:A51A := 0x67); the 19 vectors are restored (DOS set-vector, AL from the table, DS:DX from DS:FB26...); then DOS terminate with AL the code', 'HALT', ax=0x0005, ds=tidy())
nm('ERR: an error address in CX:BX is stored (the segment less the program prefix and 0x10); the message "Runtime error", the code in three digits, " at ", the segment, ":", the offset and ".", CR, LF is written by direct console output before the terminate', 'ERR', ax=0x00D9,
   ds=tidy({0xA516: 0x50, 0xA517: 0x00}), reg={'CX': 0x1234, 'BX': 0x2A00})
nm('ERR: the overlay list: a node whose base (+0x10) is at or below the segment and less than 0x1000 paragraphs below, with the offset (BX - base) * 16 + CX under its size (+8): the address becomes node:offset', 'ERR', ax=0x0003,
   ds={**tidy(), **{0xA4EE: 0x00, 0xA4EF: 0xD2}}, reg={'CX': 0x0021, 'BX': 0x2A10}, ov1={0x10: 0x00, 0x11: 0x2A, 8: 0x00, 9: 0x01})
nm('HALT: an exit procedure (a far pointer in DS:A50C): it is cleared (with DS:A51A) and called, and the exit goes on when it returns with nothing installed', 'HALT', ax=0x0001,
   ds={**tidy(), **{0xA50C: 0x10, 0xA50D: 0, 0xA50E: 0x03, 0xA50F: 0x4F}}, script={'exitp': [(0, 0)]})
nm('HALT: an exit procedure that installs another is followed by the second (a chain)', 'HALT', ax=0x0001,
   ds={**tidy(), **{0xA50C: 0x10, 0xA50D: 0, 0xA50E: 0x03, 0xA50F: 0x4F}}, script={'exitp': [(0x10, 0x4F03), (0, 0)]})
nm('HALT: an exit procedure that installs another and the second installs nothing (the stub\'s script is empty: nothing)', 'HALT', ax=0x0001,
   ds={**tidy(), **{0xA50C: 0x10, 0xA50D: 0, 0xA50E: 0x03, 0xA50F: 0x4F}}, script={'exitp': [(0x10, 0x4F03)]})
nm('HALT: an input file (mode 0xD7B1) is closed by its close function (+0x1C), mode := 0xD7B0; an output file (0xD7B2) first by its flush function (+0x14); a function answering not 0 sets DS:A51A', 'HALT', ax=0x0000,
   ds=with_records(tidy(), (0xD7B1, 0xD7B2)), script={'FNB': [0x67, 0]})
nm('HALT: both files not open: DS:A51A := 0x67', 'HALT', ax=0x0000, ds=tidy(), script={})


def boundary_cases():
    """Structured calls: the node tests, the codes, the modes."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(60):
            cases.append(exit_case(rng, entry=name))
    for code in (0, 9, 10, 99, 100, 199, 200, 255, 0x100, 0x1FF, 0xFFFF):
        cases.append(exit_case(random.Random(code), entry='ERR', ax=code, cx=0x10, bx=0x1000, head=0, psp=0))
    for modes in ((0xD7B1, 0xD7B1), (0xD7B2, 0xD7B2), (0xD7B0, 0xD7B1), (0x0000, 0xD7B2), (0xD7B3, 0xD7B1), (0xD7B1, 0xD7B0), (0xD7B2, 0xD7B0)):
        cases.append(exit_case(random.Random(sum(modes)), entry='HALT', modes=modes, proc=False))
    # the node's tests: base = bx, below, 0xFFF below, 0x1000 below, above; the offset at the size and one below
    for delta in (0, 1, 0xFFF, 0x1000, -1, 0x10):
        for cx, size in ((0x10, 0x20), (0x10, 0x10), (0x10, 0x11), (0xFFF0, 0xFFFF), (0, 0x100)):
            cases.append(exit_case(random.Random(delta), entry='ERR', ax=7, cx=cx, bx=0x3000, head=0xD200, nodes=[((0x3000 - delta) & 0xFFFF, size, 0), (0, 0, 0)], psp=0x2850, proc=False, modes=[0, 0]))
    for delta in (0, 1, 2, 3, 0x10, 0x100, 0xFFF):
        for size in (delta * 16 + 0x0F, delta * 16 + 0x10, delta * 16 + 0x11):
            cases.append(exit_case(random.Random(delta), entry='ERR', ax=7, cx=0x10, bx=0x3000, head=0xD200, nodes=[((0x3000 - delta) & 0xFFFF, size, 0), (0, 0, 0)], psp=0x2850, proc=False, modes=[0, 0]))
    cases.append(exit_case(random.Random(5), entry='ERR', ax=7, cx=1, bx=0x3000, head=0xD200, nodes=[(0, 0x100, 0xD300), (0x3000, 0x100, 0)], psp=0x10, proc=False, modes=[0, 0]))
    cases.append(exit_case(random.Random(6), entry='ERR', ax=7, cx=1, bx=0x3000, head=0xD200, nodes=[(0x2FFF, 0x100, 0xD300), (0x3000, 0x100, 0)], psp=0x10, proc=False, modes=[0, 0]))
    cases.append(exit_case(random.Random(7), entry='ERR', ax=7, cx=1, bx=0x3000, head=0xD200, nodes=[(0x3001, 0x100, 0xD300), (0x3000, 0x100, 0)], psp=0x10, proc=False, modes=[0, 0]))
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
    return {'task': 'T376', 'what': 'the interrupts (with their registers), the stub calls and the data bytes written by 26C9:0116 (and its entry 011A) with 05C6 and the console output, run as machine code from the listing bytes', 'cases': out}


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
    print(f'T376 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
