#!/usr/bin/env python3
"""T466: three routines of segment 1998 that no finding reads whole, `00D6`, `015A` and `01E0`: the listings they are run from, the rules against the machine code.

    python3 runs/T466/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees), the record
    python3 runs/T466/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't466_{name}', HERE / f'{name}.py')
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
    regions={0xD088: 2, 0xA2EC: 1, 0x0D5E: 1, 0x0D5C: 2},      # the data segment's bytes the routines read or write
    tables={0x3A00: 0x2000},
    pointers={0xD7D2: 0x3A00},
    stubs={
        '24BC:0C58': stub(0x24BC, 0x0C58, True, ''), '232A:0240': stub(0x232A, 0x0240, True, ''), '232A:022E': stub(0x232A, 0x022E, True, ''),
        **{f'26C9:{at:04X}': stub(0x26C9, at, True, 'R', pop=0) for at in (0x12EC, 0x12DE, 0x12C6, 0x149C, 0x12D8, 0x1545, 0x12F8)},
    },
    entries={'00D6': (0x1998, 0x00D6, 1, True), '015A': (0x1998, 0x015A, 3, False), '01E0': (0x1998, 0x01E0, 1, True)},
    frames={'015A': ((0xFFE4, 2),)},
)
WIDTHS = {'00D6': 0, '015A': 0, '01E0': 0}      # no answer
FUZZ = [(1, 150), (2, 150), (3, 150)]
LIBRARY = [0x12EC, 0x12DE, 0x12C6, 0x149C, 0x12D8, 0x1545, 0x12F8]      # the calls of 015A, in order (12EC twice)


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


DEFAULT_POINTERS = {0xD7D2: 0}      # the far pointer's offset word: the harness's table starts at its first byte


def case(name, args=(), b=None, w=None, record=2, rets=None, pointers=None, frame=b''):
    """(routine, args, regions, tables, pointers, frame, rets, entry): the state is zero except for what is given; `record` the byte +2 of the record DS:D7D2 points at; `entry` is (the words pushed,
    whether the routine returns near), from which the rule finds `bp`."""
    return (name, tuple(args), state(b, w), {0x3A00: table({2: record})}, {**DEFAULT_POINTERS, **(pointers or {})}, bytes(frame), rets or {},
            (ORACLE.ENTRIES[name][2], not ORACLE.ENTRIES[name][3]))


def random_case(rng):
    return RANDOM[rng.choice(list(RANDOM))](rng)


def key_script(rng, count, finish=1):
    """The answers of `24BC:0C58`: mostly 0 (with a low byte of 0 sometimes in a higher byte), DS:D088 counted down or set by the routine itself, a key (`finish`) at the end."""
    out = []
    for _ in range(count):
        answer = {'ax': rng.choice([0, 0, 0x100, 0x200])}
        if rng.random() < 0.5:
            answer['ds'] = {0xD088: rng.choice([0, 1, 2, 0x100, rng.randrange(0x10000)]).to_bytes(2, 'little')}
        out.append(answer)
    return out + [{'ax': finish}]


def registers(rng, count):
    return [{'ax': rng.randrange(0x10000), 'bx': rng.randrange(0x10000), 'dx': rng.randrange(0x10000)} for _ in range(count)]


def library_script(rng, rounds=1):
    return {f'26C9:{at:04X}': registers(rng, 2 * rounds if at == 0x12EC else rounds) for at in LIBRARY}


def random_00d6(rng):
    keys = key_script(rng, rng.randrange(4), rng.choice([0, 1, 0x101, 0x80]))
    return case('00D6', (rng.choice([0, 1, 2, 0x100, rng.randrange(0x10000)]),), b={0xD088: rng.randrange(256), 0xD089: rng.randrange(256)}, record=rng.choice([0, 1, 2, 0xFF]), rets={'24BC:0C58': keys})


def random_015a(rng):
    a, b = rng.choice([0, 1, 5, 6, 0xF, rng.randrange(0x30)]), rng.choice([0, 1, 7, 9, 0xB, 0xC, 0x17, rng.randrange(0x40), 0xFFFF, 0x8000])
    return case('015A', (a, b, rng.randrange(0x10000)), b={0xA2EC: rng.choice([0, 0, 0, 1, 0xFF]), 0x0D5E: rng.choice([0, 1, 3, 11, 12, rng.randrange(256)])}, rets=library_script(rng))


def random_01e0(rng):
    rounds = 3
    keys = key_script(rng, rng.randrange(rounds), rng.choice([0, 1, 0x101]))
    return case('01E0', (rng.choice([0, 1, 2, 0x100, rng.randrange(0x10000)]),), b={0xA2EC: rng.choice([0, 0, 1]), 0x0D5E: rng.randrange(14)}, w={0x0D5C: rng.choice([0, 1, 3, rng.randrange(0x10000)])},
                record=rng.choice([0, 1, 2, 0xFF]), rets={**library_script(rng, 2 * (len(keys))), '24BC:0C58': keys})


RANDOM = {'00D6': random_00d6, '015A': random_015a, '01E0': random_01e0}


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


def answers_of(*values):
    """The answers of `24BC:0C58`: each a low byte, and the word DS:D088 it leaves (None: untouched)."""
    return [{'ax': v, **({'ds': {0xD088: d.to_bytes(2, 'little')}} if d is not None else {})} for v, d in values]


def notes(count, start=1):
    """Scripted answers for `count` notes of `015A` (the real-number routines: 12EC twice a note)."""
    return {f'26C9:{at:04X}': [{'ax': start + k + at, 'bx': 0x100 * k + at, 'dx': 3 * k + 1} for k in range(2 * count if at == 0x12EC else count)] for at in LIBRARY}


NAMED = [   # (claim, routine, args, regions, tables, pointers, frame, rets, entry)
    N('00D6: the byte +2 of the record DS:D7D2 points at is 0: nothing happens (0C58 is not called)', '00D6', (5,), record=0, rets={'24BC:0C58': answers_of((1, None))}),
    N('00D6: otherwise DS:D088 := the argument, then 0C58 is called; a low byte of 1 ends the wait, DS:D088 stays', '00D6', (5,), rets={'24BC:0C58': answers_of((1, None))}),
    N('00D6: DS:D088 = 0 ends the wait after one call (an answer of 0x100 has a low byte of 0)', '00D6', (0,), rets={'24BC:0C58': answers_of((0x100, None))}),
    N('00D6: the wait goes on while 0C58 answers a low byte of 0 and DS:D088 (changed by the interrupt, here by the script) is not 0', '00D6', (9,),
      rets={'24BC:0C58': answers_of((0, 3), (0x100, 2), (0, 1), (0, 0))}),
    N('015A: DS:A2EC not 0: nothing', '015A', (6, 9, 1), b={0xA2EC: 1}),
    N('015A: the note (a = 6, b = 9, DS:0D5E = 0): 12EC(11 - b), 12DE (CX = 0x84, DI = 0x4000), 12EC(15 - a), 12C6, 149C(AX = 0x82), 12D8, 1545, 12F8, then the word to the port 0x42 (low byte, high byte)', '015A', (6, 9, 1), rets=notes(1)),
    N('015A: DS:0D5E is added to b and b is brought below 12 by carrying 12 into a (b = 9 + 5 = 14: a = 7, b = 2)', '015A', (6, 9, 1), b={0x0D5E: 5}, rets=notes(1)),
    N('01E0: the byte +2 of the record is 0: nothing', '01E0', (3,), record=0),
    N('01E0: 232A:0240, DS:D088 := the argument x the word DS:0D5C, two notes 015A(6, 9, 1) and 015A(6, 7, 1), 0C58 (a key ends it), 232A:022E', '01E0', (3,), w={0x0D5C: 4},
      rets={**notes(2), '24BC:0C58': answers_of((1, None))}),
    N('01E0: while 0C58 answers 0 and DS:D088 is not 0 the two notes are played again', '01E0', (3,), w={0x0D5C: 4}, rets={**notes(4), '24BC:0C58': answers_of((0, 8), (0, 0))}),
]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    cases.append(B('00D6', (7,), rets={'24BC:0C58': [{'ds': {0xD088: bytes([5, 0])}}, {'ax': 1}]}))             # an answer without a value: 0
    cases.append(B('01E0', (7,), w={0x0D5C: 2}, rets={**notes(2), '24BC:0C58': [{'ds': {0xD088: bytes([5, 0])}}, {'ax': 1}]}))
    for argument in (0, 1, 0x100):
        for answer in (0, 1, 0x80, 0xFF, 0x100, 0x1FF):
            for record in (0, 1, 0xFF):
                cases.append(B('00D6', (argument,), record=record, rets={'24BC:0C58': answers_of((answer, None), (1, None))}))
    for b in (0, 0xA, 0xB, 0xC, 0xD, 0x17, 0x18, 0xFFFF):
        for a in (0, 0xE, 0xF, 0x10, 0xFFFF):
            for shift in (0, 1, 0xFF):
                cases.append(B('015A', (a, b, 0), b={0x0D5E: shift}, rets=notes(1)))
    for flag in (0, 1, 0xFF):
        cases.append(B('015A', (6, 9, 1), b={0xA2EC: flag}, rets=notes(1)))
    for w, d5c in ((1, 1), (0x100, 0x100), (0x101, 0x100), (0xFFFF, 0xFFFF), (0, 5), (5, 0), (0x8000, 2), (0x8001, 2)):
        for answer in (0, 1, 0x100):
            for record in (0, 2):
                cases.append(B('01E0', (w,), w={0x0D5C: d5c}, record=record, rets={**notes(4), '24BC:0C58': answers_of((answer, None), (1, None))}))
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
    return {'task': 'T466', 'what': 'the effects of the routines 1998:00D6, 015A and 01E0 run as machine code from the listing bytes (the answer, the calls to the stubbed routines with the words they see, digests of the memory after)', 'cases': cases}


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
    print(f'T466 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
