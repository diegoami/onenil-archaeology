#!/usr/bin/env python3
"""T470: three unread routines, `0AB9:ED8F`, `1B55:0055` and `1B55:0EA2`: the listings they are run from, the rules against the machine code.

    python3 runs/T470/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees), the record
    python3 runs/T470/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't470_{name}', HERE / f'{name}.py')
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
    regions={0xD08A: 0x14, 0xD0D0: 2, 0xDCBA: 2, 0xA1BC: 0x108, 0xA330: 0x20},      # the data segment's bytes the routines read or write
    tables={0x3E00: 0x2000, 0x4B00: 0x2000, 0x4D00: 0x2000},
    pointers={0xDD58: 0x4800, 0xDD5C: 0x4900, 0xDD60: 0x4A00, 0xDE26: 0x4B00, 0xD7C2: 0x3E00},
    stubs={
        '24BC:1485': stub(0x24BC, 0x1485, True, 'www'), '232A:052F': stub(0x232A, 0x052F, True, 'wwww'),
        '232A:1250': stub(0x232A, 0x1250, True, 'ww', peeks=[(0, 1)]), '232A:07F6': stub(0x232A, 0x07F6, True, 'ww', peeks=[(0, 1)]),
    },
    entries={'ED8F': (0x0AB9, 0xED8F, 0, True), '0055': (0x1B55, 0x0055, 2, False), '0EA2': (0x1B55, 0x0EA2, 1, True)},
    frames={'0055': ((0xFED2, 0x116),), '0EA2': ((0xFFE2, 6),)},
)
WIDTHS = {'ED8F': 0, '0055': 0, '0EA2': 8}      # the bits of the answer the callers read (AL for 0EA2)
FUZZ = [(1, 150), (2, 150), (3, 150)]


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


DEFAULT_POINTERS = {0xDD58: 0, 0xDD5C: 0, 0xDD60: 0, 0xDE26: 0, 0xD7C2: 0x3E}      # the far pointers' offset words: the harness's tables start at their first byte (the club rows at 0x3E: the routines subtract it)


def case(name, args=(), b=None, w=None, rows=None, words=None, strings=None, rets=None, pointers=None, frame=b''):
    """(routine, args, regions, tables, pointers, frame, rets, entry): the state is zero except for what is given; `entry` is (the words pushed, whether the routine returns near)."""
    return (name, tuple(args), state(b, w), {0x3E00: table(rows), 0x4B00: table(words), 0x4D00: table(strings)}, {**DEFAULT_POINTERS, **(pointers or {})}, bytes(frame), rets or {},
            (ORACLE.ENTRIES[name][2], not ORACLE.ENTRIES[name][3]))


def random_case(rng):
    return RANDOM[rng.choice(list(RANDOM))](rng)


def random_ed8f(rng):
    words = {k: rng.randrange(256) for k in range(0x20)}
    return case('ED8F', b={at: rng.randrange(256) for at in range(0xD08A, 0xD09E)}, words=words, pointers={0xDD58: rng.randrange(0x10000), 0xDD5C: rng.randrange(0x10000),
                0xDD60: rng.randrange(0x10000), 0xDE26: rng.randrange(0x18)},
                rets={'24BC:1485': [{'ds': {0xD092: bytes(rng.randrange(256) for _ in range(4))}}]})


def pascal(rng, longest):
    n = rng.choice([0, 1, 5, 0x13, 0x14, 0x15, 0x16, rng.randrange(longest + 1)])
    return bytes([n]) + bytes(rng.randrange(256) for _ in range(n))


def random_0055(rng):
    text = pascal(rng, 0x30)
    at = rng.randrange(0x100)
    return case('0055', (0x4D00, at), strings={at + i: v for i, v in enumerate(text)}, rets={'232A:1250': [rng.choice([0, 0, 1, 0x100, 0x200, 5])]})


def random_0ea2(rng):
    club = rng.choice([0, 1, 2, 7, 0x1F, rng.randrange(0x40)])
    rows = {0x3E * club + 0x37: rng.choice([0, 1, 0x7F, 0x80, 0xFF, 0xFE, rng.randrange(256)])}
    tag = {0xDCBA: rng.choice([club, rng.randrange(256)]), 0xDCBB: rng.choice([club, rng.randrange(256)])}
    return case('0EA2', (club,), b={**tag, **{0xA1BC + k: rng.randrange(256) for k in range(0x108)}, **{0xA330 + k: rng.randrange(256) for k in range(0x20)}}, rows=rows)


RANDOM = {'ED8F': random_ed8f, '0055': random_0055, '0EA2': random_0ea2}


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


def N(claim, *a, **kw):
    return (claim,) + case(*a, **kw)


def B(*a, **kw):
    return case(*a, **kw)


def pstr(text):
    return MODEL.pstring(text)


def put(at, text):
    return {at + i: v for i, v in enumerate(text)}


NAMED = [   # (claim, routine, args, regions, tables, pointers, frame, rets, entry)
    N('ED8F: the far pointers DS:DD58 (twice: D09A and D08A), DD5C (D08E) and DD60 (D096) are copied, 24BC:1485(DS:D092, 0xFA0) is called between, and the word DE26 points at goes to D0D0', 'ED8F',
      pointers={0xDD58: 0x1234, 0xDD5C: 0x2345, 0xDD60: 0x3456, 0xDE26: 4}, words={4: 0xCD, 5: 0xAB}, rets={'24BC:1485': [{'ds': {0xD092: bytes([1, 2, 3, 4])}}]}),
    N('1B55:0055: the name is kept to 20 characters; 232A:052F(DS:0E8A, DS:DD58) then 232A:1250 is shown it; a non-zero answer (low byte) ends', '0055', (0x4D00, 3), strings=put(3, pstr('x' * 30)), rets={'232A:1250': [1]}),
    N('1B55:0055: an answer of 0 shows \'Cannot load file "\', the name and \'" - program terminated - \' to 232A:07F6', '0055', (0x4D00, 3), strings=put(3, pstr('ABC.DAT')), rets={'232A:1250': [0x100]}),
    N('1B55:0055: a name of 20 characters or less is kept whole', '0055', (0x4D00, 0), strings=put(0, pstr('y' * 20))),
    N('1B55:0EA2: a club that 0E7A names (DS:DCBA or DCBB) gives 0xF', '0EA2', (7,), b={0xDCBB: 7}),
    N('1B55:0EA2: another club gives the byte DS:A23C + the signed byte +0x37 of its 62-byte record', '0EA2', (7,), rows={0x3E * 7 + 0x37: 3}, b={0xA23C + 3: 0x55, 0xDCBA: 1, 0xDCBB: 2}),
    N('1B55:0EA2: the byte +0x37 is signed (0xFE reads DS:A23C - 2)', '0EA2', (7,), rows={0x3E * 7 + 0x37: 0xFE}, b={0xA23C - 2: 0x66, 0xA23C + 0xFE: 0x77}),
]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for length in (0, 1, 0x13, 0x14, 0x15, 0x16, 0x30):
        for answer in (0, 1, 0x100, 0xFF):
            cases.append(B('0055', (0x4D00, 5), strings=put(5, pstr('q' * length)), rets={'232A:1250': [answer]}))
    for club in (0, 1, 0x7F):
        for first, second in ((club, 0), (0, club), (1, 2), (club ^ 1, club ^ 2)):
            for index in (0, 1, 0x7F, 0x80, 0xFF):
                cases.append(B('0EA2', (club,), rows={0x3E * club + 0x37: index}, b={0xDCBA: first & 0xFF, 0xDCBB: second & 0xFF, 0xA23C + ((index ^ 0x80) - 0x80): 0x42, 0xA23C + index: 0x43}))
    for off in (0, 1, 0xFFF):
        cases.append(B('ED8F', pointers={0xDE26: off}, words={off: 0xFF, off + 1: 0x01}))
    return cases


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
    return {'task': 'T470', 'what': 'the effects of the routines 1998:00D6, 015A and 01E0 run as machine code from the listing bytes (the answer, the calls to the stubbed routines with the words they see, digests of the memory after)', 'cases': cases}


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
    print(f'T470 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
