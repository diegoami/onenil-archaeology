#!/usr/bin/env python3
"""T482: the runtime routines of segment 26C9 that take Pascal Reals in registers (add, subtract, multiply, divide, longint to real, real to integer, the comparisons) run as machine code: the listings
they are run from, the rules against the machine code.

    python3 runs/T482/check.py --check       the listings (digests of the routines, every instruction of them), the machine code on the named calls, on seeded random registers and on the boundary
                                             calls, the record
    python3 runs/T482/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
from math import isqrt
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
    spec = importlib.util.spec_from_file_location(f't482_{name}', HERE / f'{name}.py')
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
NAMES = list(ORACLE.ENTRIES)
FUZZ = [(1, 120), (2, 120), (3, 120)]      # per routine
REGISTERS = ('ax', 'bx', 'cx', 'dx', 'si', 'di')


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


def real(e, s=0, f=0):
    """The registers (AX, BX, DX) of the Real with exponent `e`, sign `s` and the 39-bit fraction `f` (the leading 1 is implied)."""
    ax, bx, dx = MODEL.pack(e, s, 1 << 39 | f)
    return {'ax': ax, 'bx': bx, 'dx': dx}


def two(a, b, **extra):
    """Registers holding the Real `a` (e, s, f) first and `b` second."""
    first, second = real(*a), real(*b)
    return {**first, 'cx': second['ax'], 'si': second['bx'], 'di': second['dx'], **extra}


def random_real(rng):
    e = rng.choice([rng.randrange(0, 256), rng.randrange(1, 4), rng.randrange(250, 256), rng.randrange(0x78, 0xB0), 0x80, 0x81, 0xA0, 0xA1])
    return (e, rng.randrange(2), rng.choice([rng.randrange(1 << 39), 0, (1 << 39) - 1, rng.randrange(1 << 39)]))


def random_regs(rng, name):
    """Random registers for `name`: Reals of every exponent (0 included), near exponents and signs, a second operand that is the first's neighbour or negation, and the other inputs."""
    a, b = random_real(rng), random_real(rng)
    if rng.random() < 0.4:
        e = a[0] + rng.randrange(-2, 3)
        b = (e if 0 < e < 256 else a[0], rng.randrange(2), b[2])
    if rng.random() < 0.2:
        b = (a[0], 1 - a[1], a[2])
    regs = two(a, b)
    if a[0] == 0:
        regs.update(real(0))
    if b[0] == 0:
        regs.update(cx=0, si=0, di=0)
    if name in ('121C', '12EC'):
        regs.update(ax=rng.choice([0, rng.randrange(65536)]), dx=rng.choice([0, 0xFFFF, 0x8000, 0x7FFF, rng.randrange(65536), rng.randrange(256)]), cx=rng.randrange(65536))
    if name in ('1258', '12F8'):
        regs['cx'] = rng.choice([0, 1, 0x100, 0x101, rng.randrange(65536)])
    return regs


def case_ok(name, regs):
    """The divisors the routines are not given: 117B and 1330 do not test for a zero divisor (12DE does)."""
    return not (name in ('117B', '1330') and regs['cx'] & 0xFF == 0)


def random_cases(rng, count=None):
    out = []
    for name in NAMES:
        while sum(1 for n, _ in out if n == name) < (count or 0):
            regs = random_regs(rng, name)
            if case_ok(name, regs):
                out.append((name, regs))
    return out


SCENE = []


def machine(name, regs):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, regs)


def differs(want, got):
    """The rule's answer `want` against the machine's `got`: a halt, or every register and flag the rule defines (and the stack and BP kept)."""
    if 'error' in got:
        return True
    if 'halt' in want or 'halt' in got:
        return want.get('halt') != got.get('halt')
    return (any(k not in want for k in REGISTERS) or any(v is not None and got[k] != v for k, v in want.items()) or not got['sp'] or got['bp'] != 0xBABE)


def comparison_problems(model=MODEL, cases=None):
    """The rules (`model`) against the machine code: the registers and flags each routine defines, a halt with its code, the stack and BP."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            cases += random_cases(random.Random(seed), count)
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, regs in cases:
        got = machine(name, regs)
        try:
            want = model.rule(name, regs)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got):
            problems.append(f'{name} {regs}: the routine gave {got}, the rule {want}')
            if len(problems) >= 5:
                break
    return problems


def N(claim, name, regs):
    return (claim, name, regs)


def longint(value, **extra):
    value &= 0xFFFFFFFF
    return {'ax': value & 0xFFFF, 'dx': value >> 16, 'bx': 0, 'cx': 0, 'si': 0, 'di': 0, **extra}


ONE, TWO, THREE_HALVES = (0x81, 0, 0), (0x82, 0, 0), (0x81, 0, 1 << 38)
NAMED = [   # (claim, routine, registers)
    N('0FB5: 1.0 + 2.0 = 3.0 (AL 0x82, the mantissa 1.5)', '0FB5', two(ONE, TWO)),
    N('0FB5: a second operand with the exponent 0 gives the first back as it is', '0FB5', {**two(ONE, TWO), 'cx': 0}),
    N('0FB5: a first operand with the exponent 0 gives the second', '0FB5', {**two(ONE, TWO), 'ax': 0}),
    N('0FB5: exponents 0x29 or more apart give the larger operand', '0FB5', two((0x81, 0, 5), (0xAA, 1, 7))),
    N('0FB5: exponents 0x28 apart add the shifted operand', '0FB5', two((0x81, 0, (1 << 39) - 1), (0xA9, 0, 3))),
    N('0FB5: equal magnitudes of opposite signs give 0', '0FB5', two(THREE_HALVES, (0x81, 1, 1 << 38))),
    N('0FB5: a carry out of the mantissa adds 1 to the exponent (1.5 + 1.5 = 3.0)', '0FB5', two(THREE_HALVES, THREE_HALVES)),
    N('0FB5: a sum past the largest exponent sets the carry flag', '0FB5', two((0xFF, 0, 1 << 38), (0xFF, 0, 1 << 38))),
    N('0FB1: the second operand is subtracted (3.0 - 1.0 = 2.0)', '0FB1', two((0x82, 0, 1 << 38), ONE)),
    N('1312: the sum, with CX, SI and DI given back', '1312', two(ONE, TWO)),
    N('131C: the difference, with CX, SI and DI given back', '131C', two(ONE, TWO)),
    N('12C6: the sum; an overflow halts the runtime with 0xCD', '12C6', two((0xFF, 0, 1 << 38), (0xFF, 0, 1 << 38))),
    N('12D8: 2.0 x 4.0 = 8.0; the product of mantissas is rounded', '12D8', two(TWO, (0x83, 0, 0))),
    N('12D8: an exponent that falls to 0 gives 0', '12D8', two((1, 0, 0), (1, 0, 0))),
    N('12D8: an exponent past 0xFF halts the runtime with 0xCD', '12D8', two((0xFF, 0, 0), (0xFF, 0, 0))),
    N('117B: 1.0 / 4.0 = 0.25 (a dividend of 0 gives 0)', '117B', two(ONE, (0x83, 0, 0))),
    N('1330: the quotient, with CX, SI and DI given back', '1330', two(ONE, (0x83, 0, 0))),
    N('12DE: a divisor with the exponent 0 halts the runtime with 0xC8', '12DE', two(ONE, (0, 0, 0))),
    N('12DE: 3.0 / 2.0 = 1.5', '12DE', two((0x82, 0, 1 << 38), TWO)),
    N('121C: 0 gives 0 and leaves CX alone', '121C', longint(0, cx=0x1234)),
    N('121C: the longint 1 is 1.0 (AL 0x81)', '121C', longint(1)),
    N('121C: -1 is -1.0 and CH takes the high byte of DX', '121C', longint(-1, cx=0x0055)),
    N('12EC: 0x7FFFFFFF has the exponent 0x9F', '12EC', longint(0x7FFFFFFF)),
    N('12EC: -0x80000000 has the exponent 0xA0', '12EC', longint(-0x80000000)),
    N('1258: 2.5 rounded (CH not 0) is 3', '1258', {**two((0x82, 0, 1 << 37), ONE), 'cx': 0x0100}),
    N('1258: 2.5 truncated (CH 0) is 2', '1258', {**two((0x82, 0, 1 << 37), ONE), 'cx': 0}),
    N('1258: -2.5 rounded is -3', '1258', {**two((0x82, 1, 1 << 37), ONE), 'cx': 0x0100}),
    N('1258: 0.5 rounded is 1 and truncated is 0', '1258', {**two((0x80, 0, 0), ONE), 'cx': 0x0100}),
    N('1258: 2^31 sets the carry flag, -2^31 does not', '1258', {**two((0xA0, 0, 0), ONE), 'cx': 0}),
    N('1258: -2^31 fits', '1258', {**two((0xA0, 1, 0), ONE), 'cx': 0}),
    N('12F8: rounds; a value that does not fit halts the runtime with 0xCF', '12F8', {**two((0xA1, 0, 0), ONE), 'cx': 0}),
    N('12F8: 2.5 is 3', '12F8', {**two((0x82, 0, 1 << 37), ONE), 'cx': 0}),
    N('1209: equal Reals give zero set, carry clear; the first below the second gives carry set', '1209', two(ONE, ONE)),
    N('1209: the first below the second', '1209', two(ONE, TWO)),
    N('11F2: of the same sign the first below the second gives carry set (equal: zero set)', '11F2', two(ONE, TWO)),
    N('11F2: two negative Reals compare the other way round', '11F2', two((0x81, 1, 0), (0x82, 1, 0))),
    N('11F2: opposite signs: the carry is the sign of the first', '11F2', two((0x81, 1, 0), TWO)),
]


def fraction(m):
    """The 39-bit fraction of the 40-bit mantissa `m` (its leading 1 dropped)."""
    return m - (1 << 39)


def carry_cases():
    """Operands whose rounding carries out of the mantissa: a sum (two near-full mantissas 40 exponents apart), a difference (0x40 below the larger, after one bit of normalising) and a product."""
    cases = []
    full = (1 << 40) - 1
    m2 = 5 << 37
    for sign in (0, 1):
        cases.append(('0FB5', two((0x90, sign, fraction(full)), (0x90 + 0x28, sign, fraction(full)))))
        cases.append(('0FB5', two((0x90, sign, fraction(4 * m2 - (1 << 41) + 1)), (0x92, 1 - sign, fraction(m2)))))
        cases.append(('0FB5', two((0x92, sign, fraction(m2)), (0x90, 1 - sign, fraction(4 * m2 - (1 << 41) + 1)))))
    root = isqrt((1 << 79) - (1 << 37))
    for k in (-1, 0, 1):
        cases.append(('12D8', two((0x90, 0, fraction(root + k)), (0x90, 1, fraction(root + k)))))
    return cases


def exponent_cases():
    """Products and quotients whose exponent is 0, 1, 2 or 0xFE ... 0x100: the exponent falls to 0, or is kept, or overflows; mantissas on both sides of the carry of the product's 80th bit."""
    cases = []
    big, small = fraction((1 << 40) - 1), 0
    for t in (0, 1, 2, 0xFE, 0xFF, 0x100):
        e1 = max(1, t + 0x81 - 255)                      # e1 + e2 - 0x81 = t, both in 1 ... 255
        e2 = t + 0x81 - e1
        e3 = max(1, t - 0x80)                            # e3 - e4 + 0x81 = t
        e4 = e3 - t + 0x81
        for f1, f2 in ((small, small), (big, big), (big, small), (small, big)):
            for sign in (0, 1):
                cases.append(('12D8', two((e1, sign, f1), (e2, 0, f2))))
                if 1 <= e4 <= 255:
                    for name in ('117B', '1330', '12DE'):
                        cases.append((name, two((e3, sign, f1), (e4, 1, f2))))
    for e2 in (0x81, 0x82, 0xA0, 0xFF):                                 # a zero operand with another exponent: a product of 0
        cases.append(('12D8', {**two((0, 0, 0), (e2, 0, 0)), 'ax': 0}))
        cases.append(('12D8', two((e2, 0, 0), (0, 0, 0))))
    return cases


def rounding_cases():
    """A product that carries out of the mantissa when rounded, quotients whose guard byte is 0x7F, 0x80 and 0x81 (the rounding threshold), found by a search of the model's own arithmetic."""
    cases = []
    m1 = (1 << 39) + 1
    while True:
        m2 = ((1 << 79) - 1) // m1
        if m1 * m2 >= (1 << 79) - (1 << 38) and m2 < 1 << 40:
            break
        m1 += 1
    cases.append(('12D8', two((0x90, 0, fraction(m1)), (0x90, 0, fraction(m2)))))
    wanted = {0x7F, 0x80, 0x81}
    m1, m2 = (1 << 39) + 12345, (1 << 39) + 1
    while wanted:
        quotient = (m1 << 48) // m2
        quotient = quotient >> 1 if quotient >> 48 else quotient
        if quotient & 0xFF in wanted:
            wanted.discard(quotient & 0xFF)
            for name in ('117B', '12DE'):
                cases.append((name, two((0x90, 0, fraction(m1)), (0x88, 1, fraction(m2)))))
        m1 += 7919
        m2 += 104729
    return cases


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    full = (1 << 39) - 1
    for name in ('0FB5', '0FB1', '1312', '131C', '12C6'):
        for d in (0, 1, 7, 8, 9, 0x27, 0x28, 0x29, 0x2A):                  # the distance of the exponents against 0x29, the byte shifts
            for signs in ((0, 0), (0, 1)):
                for f1, f2 in ((0, 0), (full, full), (full, 1), (1, full), (1 << 38, 1 << 38), (full, 0), (0, full)):
                    cases.append((name, two((0x81, signs[0], f1), (0x81 + d, signs[1], f2))))
                    cases.append((name, two((0x81 + d, signs[0], f1), (0x81, signs[1], f2))))
        for e in (0xFE, 0xFF):                                         # a sum and a rounding carry at the top
            cases.append((name, two((e, 0, full), (e, 0, full))))
            cases.append((name, two((e, 0, 0), (e, 0, 0))))
        for e in (1, 2):                                               # a difference that normalises to exponent 0
            cases.append((name, two((e, 0, 1), (e, 1, 0))))
            cases.append((name, two((e, 0, 0), (e, 1, 1 << 38))))
        cases.append((name, {**two(ONE, TWO), 'ax': 0x0100 | 0}))      # a first operand with exponent 0 and a mantissa byte
        cases.append((name, {**two(ONE, TWO), 'cx': 0x0500}))
    for e1, e2 in ((1, 0x81), (0x81, 1), (0x80, 0x81), (0x81, 0x80), (0x40, 0x40), (0x41, 0x40), (0xFF, 0x83), (0x83, 0xFF), (0xFF, 0x82), (0x82, 0xFF), (0xFE, 0x84), (0x7F, 0x82), (0xFF, 1)):
        for f1, f2 in ((0, 0), (full, full), (full, 0), (0, full), (1 << 38, 1 << 38)):
            cases.append(('12D8', two((e1, 0, f1), (e2, 1, f2))))
            cases.append(('117B', two((e1, 0, f1), (e2, 1, f2))))
            cases.append(('12DE', two((e1, 1, f1), (e2, 1, f2))))
            cases.append(('1330', two((e1, 0, f1), (e2, 0, f2))))
    cases += carry_cases()
    cases += exponent_cases()
    cases += rounding_cases()
    for f in (0x7F, 0x80, 0xFF, 0x100):                                # the rounding bit in the low byte of a mantissa, at the exponent 0xA0 (a negative value of 2^31 or a little more)
        cases.append(('1258', {**two((0xA0, 1, f), ONE), 'cx': 0x0100}))
        cases.append(('1258', {**two((0xA0, 0, f), ONE), 'cx': 0x0100}))
    cases.append(('117B', two((0, 0, 0), ONE)))
    cases.append(('12DE', two((0, 0, 0), ONE)))
    for value in (0, 1, -1, 2, 0xFF, 0x100, 0x7FFF, 0x8000, 0xFFFF, 0x10000, 0x7FFFFFFF, -0x80000000, -0x7FFFFFFF, 0x1234567, -0x1234567, 0x80, -0x80):
        for name in ('121C', '12EC'):
            cases.append((name, longint(value, cx=0x4321)))
    for e in (0x7F, 0x80, 0x81, 0x9F, 0xA0, 0xA1, 0xA8):
        for f in (0, 1, 1 << 37, 1 << 38, (1 << 39) - 1, 1 << 30):
            for sign in (0, 1):
                for ch in (0, 1, 0x80):
                    cases.append(('1258', {**two((e, sign, f), ONE), 'cx': ch << 8}))
                cases.append(('12F8', {**two((e, sign, f), ONE), 'cx': 0}))
    for e in (0, 0x40):
        cases.append(('1258', {**two((e, 0, 0), ONE), 'cx': 0x100}))
    for a, b in ((ONE, ONE), (ONE, TWO), (TWO, ONE), ((0x81, 0, 5), (0x81, 0, 4)), ((0x81, 1, 5), (0x81, 1, 4)), ((0x81, 0, 1), (0x81, 1, 1)), ((0x81, 1, 1), (0x81, 0, 1)), ((0, 0, 0), (0, 1, 0)),
                 ((0, 0, 0), ONE), (ONE, (0, 0, 0)), ((0x81, 0, 1 << 20), (0x81, 0, 1 << 30)), ((0x81, 0, 0x100), (0x81, 0, 0)), ((0x81, 0, 1 << 10), (0x81, 0, 1 << 11)), ((0x81, 1, 1 << 10), (0x81, 1, 1 << 11))):
        for name in ('1209', '11F2'):
            cases.append((name, two(a, b)))
            cases.append((name, {**two(a, b), 'ax': two(a, b)['ax'] ^ 0x0300}))
            cases.append((name, {**two(a, b), 'cx': two(a, b)['cx'] ^ 0x0300}))
    return cases


def kept_problems(model=MODEL, cases=None):
    """The registers the model says a routine gives back are the ones the machine code never changes (over the random and boundary registers): the model claims neither less nor more."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            cases += random_cases(random.Random(seed), count)
        cases += boundary_cases()
    never = {name: set(REGISTERS) for name in NAMES}
    for name, regs in cases:
        got = machine(name, regs)
        if 'halt' not in got and 'error' not in got:
            never[name] -= {k for k in REGISTERS if got[k] != regs[k]}
    return [f'{name}: the machine code keeps {sorted(never[name])}, the rule {sorted(model.KEPT[name])}' for name in NAMES if never[name] != set(model.KEPT[name])]


def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, regs in (NAMED if named is None else named):
        got = machine(name, regs)
        if differs(model.rule(name, regs), got) or 'error' in got:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def build_record():
    cases = []
    for claim, name, regs in NAMED:
        out = machine(name, regs)
        keep = {k: v for k, v in out.items() if k in ('ax', 'bx', 'cx', 'dx', 'si', 'di', 'cf', 'zf', 'halt')}
        cases.append({'claim': claim, 'routine': name, 'in': regs, 'out': keep})
    return {'task': 'T482', 'what': 'the registers and flags the runtime Real routines of segment 26C9 give for the named inputs, run as machine code from the listing bytes (AX, BX, CX, DX, SI, DI in and out, the carry and zero flags, or the code of the halt)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["out"]}, the routine gives {new["out"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + kept_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T482 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {len(NAMES) * sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
        RECORD.write_text(json.dumps(build_record(), separators=(',', ':')) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
