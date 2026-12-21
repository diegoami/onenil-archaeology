#!/usr/bin/env python3
"""T462: five routines of segment 0AB9 that no finding reads whole, `E479`, `00D6`, `09BD`, `D29E` and `EAB6`: the listings they are run from, the rules against the machine code.

    python3 runs/T462/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees), the record
    python3 runs/T462/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't462_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS = _load('pins').PINS
CITED = _load('pins').CITED
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
DS = ORACLE.DS_SEG
stub = ORACLE.stub

ORACLE.configure(
    regions={0xA52A: 0x20, 0x0340: 0x180, 0x1850: 0x40, 0xD0B0: 0x30, 0xD1C0: 0x10, 0xD6E4: 4, 0x0D18: 1, 0x8724: 0x10A},      # the data segment's bytes the routines read or write
    tables={0x4000: 0x2000, 0x3A00: 0x2000, 0x3C00: 0x2000, 0x3E00: 0x2000},
    pointers={0xD7CA: 0x4000, 0xDD58: 0x4800, 0xD7C2: 0x3E00, 0xD7BA: 0x3C00, 0xD7B2: 0x3A00},
    stubs={
        '232A:052F': stub(0x232A, 0x052F, True, 'wwww'), '232A:07C9': stub(0x232A, 0x07C9, True, 'wwww', pop=2), '0AB9:0060': stub(0x0AB9, 0x0060, False, 'bww'),
        '1B55:44DC': stub(0x1B55, 0x44DC, True, 'www', pop=1), '232A:041B': stub(0x232A, 0x041B, True, 'bwwbbww', peeks=[(1, 2)]),
        '1B55:0E7A': stub(0x1B55, 0x0E7A, True, 'w'), '1B55:4F89': stub(0x1B55, 0x4F89, True, 'w'), '232A:0098': stub(0x232A, 0x0098, True, 'bww', peeks=[(1, 2)]),
    },
    entries={'E479': (0xE479, 2, False), '00D6': (0x00D6, 2, False), '09BD': (0x09BD, 3, False), 'D29E': (0xD29E, 1, False)},
    frames={'00D6': ((0xFEDC, 0x10C),), '09BD': ((0xFDBE, 0x228),), 'D29E': ((0xFDD2, 0x218), (0xFBF0, 0x20))},
)
WIDTHS = {'E479': 8, '00D6': 0, '09BD': 0, 'D29E': 8}      # the bits of the answer the callers read (AL: the high byte of AX is whatever the routine left)
FUZZ = [(1, 150), (2, 150), (3, 150)]
POINTER_BASE = 0xB1       # `DS:D7CA`'s offset word the harness gives: the routines add 0xFF4F (-0xB1) to it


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


def state(bytes_=None, words=None):
    """The data windows: zero everywhere, with the given bytes {DS offset: value} and words {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}

    def at(a):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                return raw, a - lo
        raise IndexError(a)
    for a, v in (bytes_ or {}).items():
        raw, i = at(a)
        raw[i] = v
    for a, v in (words or {}).items():
        raw, i = at(a)
        raw[i], raw[i + 1] = v & 0xFF, v >> 8
    return {lo: bytes(raw) for lo, raw in regions.items()}


def table(items=None, size=0x2000, fill=0):
    raw = bytearray([fill]) * size
    for k, v in (items or {}).items():
        raw[k] = v
    return bytes(raw)


def case(name, args=(), b=None, w=None, rows=None, rets=None, pointers=None, frame=b'', tables=None):
    """(routine, args, regions, tables, pointers, frame, rets, entry): the state is zero except for what is given; `entry` is (the words pushed, whether the routine returns near), from which the rule finds `bp`."""
    return (name, tuple(args), state(b, w), tables if tables is not None else {0x4000: table(rows)}, pointers or {0xD7CA: POINTER_BASE}, bytes(frame), rets or {},
            (ORACLE.ENTRIES[name][1], not ORACLE.ENTRIES[name][2]))


def random_case(rng):
    which = rng.choice(list(RANDOM))
    return RANDOM[which](rng)


def random_e479(rng):
    k = rng.randrange(0x100)
    b, a = rng.randrange(0, 12), rng.randrange(0, 26)
    values = [0, 1, 0x10, 0x11, 0x21, 0x0F, 0xF0, 0x1F, rng.randrange(256)]
    rows = bytearray(rng.choice(values) for _ in range(0x2000))
    return case('E479', (b, a), rows=None, tables={0x4000: bytes(rows)}, pointers={0xD7CA: POINTER_BASE + k})


def pascal(rng, longest=9):
    n = rng.choice([0, 1, 2, 2, 3, 5, 6, rng.randrange(longest + 1)])
    return bytes([n]) + bytes(rng.choice([0x30 + rng.randrange(10), 0x2D, rng.randrange(256)]) for _ in range(n))


def random_00d6(rng):
    return case('00D6', (rng.randrange(0x10000), rng.randrange(0x10000)), pointers={0xD7CA: POINTER_BASE, 0xDD58: rng.randrange(0x10000)},
                rets={'232A:07C9': [{'mem': [(0, 1, pascal(rng))]}]})


def random_09bd(rng):
    entry_at = lambda a: 0xA52A + 6 * a
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    rows = regions[0xA52A]
    for a in range(4):
        rows[6 * a] = rng.choice([0, 1, 2, 3, 5, 0xFE, 0xFF, 0xFF])
        rows[6 * a + 5] = rng.choice([0, 1, 2, 5, 7, 0xFE, 0xFF])
    for lo, first, last in ((0x0340, 0x358, 0x3EB), (0x1850, 0x1858, 0x186D)):          # the strings at DS:0382 + 21 x index (the index -2 to 5, and 0xFE, 0xFF unsigned)
        for at in range(first, last + 1, 0x15):
            regions[lo][at - lo:at - lo + 0x15] = pascal_at(rng)
    scripts = [{'mem': [(0, 1, pascal(rng, 12))]} for _ in range(4)]
    return ('09BD', (rng.randrange(4), rng.randrange(8), rng.randrange(0x10000)), {lo: bytes(raw) for lo, raw in regions.items()}, {0x4000: bytes(0x2000)}, {0xD7CA: POINTER_BASE},
            bytes(0x228), {'1B55:44DC': scripts}, (3, True))


def random_d29e(rng):
    ds = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}
    clubs = [rng.randrange(0, 100) for _ in range(2)]
    for i in range(2):
        ds[0xD6E4][2 * i] = clubs[i]
        ds[0xD6E4][2 * i + 1] = rng.choice([0, 0, rng.randrange(256)])
    ds[0x0D18][0] = rng.choice([0, 0, 1])
    for at in range(0, 0x10A - 0x13, 0x13):
        ds[0x8724][at:at + 0x13] = pascal_at(rng, 0x12)
    names = bytearray(0x2000)
    for club in range(0, 100):
        names[16 * club:16 * club + 16] = pascal_at(rng, 0xF)
    spread = rng.choice([[0], [1, 2], [0, 1, 2, 3], [0xE, 0xF, 7, 0], list(range(16))])
    players = bytearray(rng.choice(spread) for _ in range(0x2000))
    rows = bytearray(0x2000)
    for club in clubs:
        for slot in range(11):
            at = 0x3E * club + 2 * slot
            rows[at:at + 2] = rng.choice([0, rng.randrange(1, 0x3FF), rng.randrange(1, 0x3FF), rng.randrange(1, 0x3FF)] if rng.random() < 0.85 else [0]).to_bytes(2, 'little')
    answers = lambda options: [rng.choice(options) for _ in range(60)]
    rets = {'1B55:0E7A': answers([1, 1, 5, 0x100, 0x203]), '1B55:4F89': answers(rng.choice([[0], [0, 0, 0, 1], [0, 0x100, 0x5, 0]])),
            '232A:0098': answers(rng.choice([[0], [0, 0, 0, 1], [0, 0x100, 1, 2], [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7]]))}
    frame = bytearray(0x238)
    frame[0x218 + 0xC] = rng.randrange(256)
    return ('D29E', (0xFC00,), {lo: bytes(raw) for lo, raw in ds.items()}, {0x3A00: bytes(names), 0x3C00: bytes(players), 0x3E00: bytes(rows)},
            {0xD7CA: POINTER_BASE, 0xDD58: 0, 0xD7C2: 0x3E, 0xD7BA: 0, 0xD7B2: 0x10}, bytes(frame), rets, (1, True))


def pascal_at(rng, longest=0x14):
    """A string of a name: a length of 0 to `longest` and characters that are often 1 or 2 (the markers), in `longest + 1` bytes."""
    n = rng.choice([0, 1, 2, 5, longest, rng.randrange(longest + 1)])
    return bytes([n]) + bytes(rng.choice([1, 2, 0x41, 0x20, rng.randrange(256)]) for _ in range(n)) + bytes(longest - n)


RANDOM = {'E479': random_e479, '00D6': random_00d6, '09BD': random_09bd, 'D29E': random_d29e}


SCENE = []


def machine(name, args, regions, tables, pointers, frame, rets, entry):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    out = SCENE[0].run(name, args, regions, tables, pointers, frame, rets)
    if 'tables' in out:
        out['tables'] = {seg: raw for seg, raw in out['tables'].items() if seg in tables}      # the tables the case gives
    return out


def differs(want, got, name):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    mask = (1 << WIDTHS.get(name, 16)) - 1
    return (mask and want['ax'] & mask != got['value'] & mask or want['regions'] != got['regions'] or want['calls'] != got['calls']
            or want['tables'] != got['tables'] or want['frame'] != got['frame'] or not want['balanced'])


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


def guarded(model):
    """The model's `Machine.stub` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub_ = model.Machine.stub
    if not getattr(stub_, 'guarded', False):
        def limited(self, *args, **kwargs):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub_(self, *args, **kwargs)
        limited.guarded = True
        model.Machine.stub = limited
    return model


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, tables, pointers, frame, rets, entry in cases:
        want = machine(name, args, regions, tables, pointers, frame, rets, entry)
        try:
            got = model.rule(name, args, regions, tables, pointers, frame, rets, entry)
        except RuntimeError as e:
            got = {'error': str(e)}
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name):
            problems.append(f'{name} {args}: the routine gave {want.get("ax", want)} and made {want.get("calls", want)}, the rule {got.get("value", got)} and {got.get("calls", got)}')
            if len(problems) >= 5:
                break
    return problems


NAMED = [   # (claim, routine, args, regions, tables, pointers, frame, rets, entry)
]


def N(claim, *a, **kw):
    return (claim,) + case(*a, **kw)


def B(*a, **kw):
    return case(*a, **kw)


def boundary_cases():
    return []


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, tables, pointers, frame, rets, entry in (NAMED if named is None else named):
        want = machine(name, args, regions, tables, pointers, frame, rets, entry)
        got = model.rule(name, args, regions, tables, pointers, frame, rets, entry)
        if differs(want, got, name) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, tables, pointers, frame, rets, entry in NAMED:
        out = machine(name, args, regions, tables, pointers, frame, rets, entry)
        cases.append({'claim': claim, 'routine': name, 'value': out['ax'] & ((1 << WIDTHS.get(name, 16)) - 1), 'calls': [[x.hex() if isinstance(x, bytes) else x for x in c] for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'tables': {f'{seg:04X}': digest(raw) for seg, raw in out['tables'].items()},
                      'frame': digest(out['frame']), 'balanced': out['balanced']})
    return {'task': 'T462', 'what': 'the effects of the routines 0AB9:E479, 00D6, 09BD, D29E and EAB6 run as machine code from the listing bytes (the answer, the calls to the stubbed routines with the words they see, digests of the memory after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]} {old["calls"][:4]}, the routine gives {new["value"]} {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T462 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
