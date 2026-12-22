#!/usr/bin/env python3
"""T372: the runtime's DOS boundaries (`26C9:0232`, `021F`, `0218`, `0602`, `26B8:00A7`, `00B2`): the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T372/check.py --check       the listing (digests of the seven routines, every instruction of them), the rule against the machine code on the named calls, on seeded random
                                             states and on the boundary calls (the value, the calls to the stubs, the data segment, the regions)
    python3 runs/T372/check.py --record      write dos-r0001.json (append-only: refuses to overwrite)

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
RECORD = HERE / 'dos-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 120), (2, 120)]       # (seed, calls of each routine)
NAMES = list(ORACLE.ENTRIES)
WORD_VALUE = ('PUTC', 'HEX2', 'HEX4', 'CALLFN', 'INTR', 'MSDOS')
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


def random_case(rng, name):
    ax = rng.choice([0xBEEF, 0, 0x1234, 0x09AF, 0xFA05, rng.randrange(0x10000)])
    script = {'intout': [tuple(rng.randrange(0x10000) for _ in range(10)) for _ in range(5)][:rng.choice([0, 1, 5])]}
    if name in ('PUTC', 'HEX2', 'HEX4'):
        return call(name, (), ax=ax, script=script, reg={'CX': rng.choice([0xC0C0, 0xFF00, 0x0004, 0x1234]), 'DX': rng.choice([0xDEAD, 0, 0xFFFF])})
    if name == 'CALLFN':
        di, bx = rng.choice([(0, 0x14), (0x40, 0x1C), (0x80, 0x14), (0x10, 0xFFF0), (0xFFF0, 0x20), (0x100, 0x1C)]), None
        di, bx = di
        at = (bx + di) & 0xFFFF
        target = rng.choice([(0x0000, 0x4D01), (0x0100, 0x4E02)])
        rec = {(at + k) & 0x1FF: v for k, v in enumerate(target[0].to_bytes(2, 'little') + target[1].to_bytes(2, 'little'))}
        rec.update({(at + 4 + k) & 0x1FF: rng.randrange(1, 256) for k in range(3)})
        rec.update({(at - 1 - k) & 0x1FF: rng.randrange(1, 256) for k in range(2)})
        return call(name, (), ax=ax, rec=rec, reg={'ES': 0xD000, 'DI': di, 'BX': bx}, script={'FNA': [rng.choice([0, 0, 0x67, 0xFFFF, 0x100])], 'FNB': [rng.choice([0, 1, 0xCB, 0x8000])]})
    base = rng.choice([0, 2, 0x20, 0x40, 0xE0])
    words = [rng.randrange(0x10000) for _ in range(10)]
    rb = {base + k: v for i, w in enumerate(words) for k, v in ((2 * i, w & 0xFF), (2 * i + 1, w >> 8))}
    number = rng.choice([0x10, 0x21, 0x1A, 0x00, 0xFF, 0x1234, 0x2F])
    if name == 'INTR':
        return call(name, (number, (0xD100, base)), ax=ax, rb=rb, script=script)
    return call(name, ((0xD100, base),), ax=ax, rb=rb, script=script)


NAMED = []          # (claim, routine, args, spec)


def named(claim, *c):
    NAMED.append((claim, *c))


def nm(claim, name, args=(), **kw):
    named(claim, *call(name, args, **kw))


def pointer(off, seg):
    return {k: v for k, v in enumerate(off.to_bytes(2, 'little') + seg.to_bytes(2, 'little'))}


def block(words, at=0):
    return {at + 2 * i + j: (w >> (8 * j)) & 0xFF for i, w in enumerate(words) for j in range(2)}


nm('PUTC: DOS direct console output: int 21h with AH 6 and DL the character (AL at the entry)', 'PUTC', ax=0x1241)
nm('HEX2: a byte as two hex digits (high nibble first), each by DOS direct console output; CL is 4 from the shift', 'HEX2', ax=0x00B7)
nm('HEX2: the digits above 9 are the capital letters (+7 after 0x30)', 'HEX2', ax=0x00FA)
nm('HEX4: a word as four hex digits, AH first', 'HEX4', ax=0xC0DE)
nm('HEX4: the digits 0 ... 9', 'HEX4', ax=0x1234)
nm('CALLFN: calls the far pointer at ES:[BX + DI] with ES:DI pushed (twice: the callee pops one pair); an answer of 0 leaves DS:A51A, another is stored there', 'CALLFN', ax=0,
   rec={0x54 + k: v for k, v in pointer(0, 0x4D01).items()}, reg={'ES': 0xD000, 'DI': 0x40, 'BX': 0x14}, script={'FNA': [0x67]})
nm('CALLFN: an answer of 0 leaves DS:A51A', 'CALLFN', ax=0, ds={0xA51A: 0x11, 0xA51B: 0x22}, rec={0x5C + k: v for k, v in pointer(0x100, 0x4E02).items()}, reg={'ES': 0xD000, 'DI': 0x40, 'BX': 0x1C}, script={'FNB': [0]})
nm('INTR: the register record (ax bx cx dx bp si di ds es) is loaded, the interrupt number is the argument, and the registers after it (and the flags) are written back', 'INTR', (0x10, (0xD100, 0)),
   rb=block([0x0E41, 2, 3, 4, 5, 6, 7, 0x1234, 0x4321, 0xFFFF]), script={'intout': [(0x1111, 0x2222, 0x3333, 0x4444, 0x5555, 0x6666, 0x7777, 0x8888, 0x9999, 0x0041)]})
nm('MSDOS: the same with the interrupt 0x21', 'MSDOS', ((0xD100, 0x20),), rb=block([0x3000, 2, 3, 4, 5, 6, 7, 0x1234, 0x4321, 0xFFFF], 0x20), script={'intout': [(0x0102, 0x0304, 0x0506, 0x0708, 0x090A, 0x0B0C, 0x0D0E, 0x0F10, 0x1112, 0x0001)]})


def boundary_cases():
    """Structured calls: every nibble, the pointers' offsets, the registers kept or changed by the interrupt."""
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        for _ in range(30):
            cases.append(random_case(rng, name))
    for n in range(16):
        cases.append(call('HEX2', (), ax=n))
        cases.append(call('HEX2', (), ax=n << 4 | 5))
        cases.append(call('PUTC', (), ax=0x300 + n))
        cases.append(call('HEX4', (), ax=n * 0x1111))
    for ax in (0x9, 0xA, 0x39, 0x3A, 0xF, 0x10, 0xFF, 0x100, 0xFFFF, 0x9A9A, 0xA9A9):
        cases.append(call('HEX4', (), ax=ax))
        cases.append(call('HEX2', (), ax=ax))
    for flags in (0, 1, 0x41, 0x8D5, 0xFFFF, 0x0202, 0x0A85):
        cases.append(call('INTR', (0x21, (0xD100, 0)), rb=block(list(range(1, 10))), script={'intout': [tuple(range(0x100, 0x109)) + (flags,)]}))
    for number in (0, 1, 0x21, 0x80, 0xFF, 0x100, 0x1234):
        cases.append(call('INTR', (number, (0xD100, 4)), rb=block(list(range(1, 10)), 4)))
    for off in (0, 1, 0x7E, 0xE0):
        cases.append(call('MSDOS', ((0xD100, off),), rb=block([0x4C01] * 10, off)))
    cases.append(call('CALLFN', (), rec={0x34 + k: v for k, v in pointer(0, 0x4D01).items()}, reg={'ES': 0xD000, 'DI': 0x20, 'BX': 0x14}))
    cases.append(call('CALLFN', (), rec={0x3C + k: v for k, v in pointer(0x100, 0x4E02).items()}, reg={'ES': 0xD000, 'DI': 0x20, 'BX': 0x1C}))
    for answer in (0, 1, 0xFFFF, 0x100, 0x80, 0x6):
        cases.append(call('CALLFN', (), rec={0x34 + k: v for k, v in pointer(0, 0x4D01).items()}, reg={'ES': 0xD000, 'DI': 0x20, 'BX': 0x14}, script={'FNA': [answer]}))
        cases.append(call('CALLFN', (), rec={0x3C + k: v for k, v in pointer(0x100, 0x4E02).items()}, reg={'ES': 0xD000, 'DI': 0x20, 'BX': 0x1C}, script={'FNB': [answer]}, ds={0xA51A: 0x55, 0xA51B: 0x66}))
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
    return {'task': 'T372', 'what': 'the interrupts (with their registers), the calls through a file record\'s pointer and the bytes written by 26C9:0232, 021F, 0218, 0602 and 26B8:00A7, 00B2 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T372 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ) * len(NAMES)} random calls, {len(boundary_cases())} boundary calls, '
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
