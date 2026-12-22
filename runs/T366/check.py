#!/usr/bin/env python3
"""T366: the routine `0AB9:DBC6` (two club-row cells are drawn and compared, two bytes left in `DS:D09F` / `D0A0`): the listing it is run from, the rule against the record.

    python3 runs/T366/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the answers of the callees), the record
    python3 runs/T366/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't366_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'DBC6'): ('seg_0AB9_20.asm', 'b9da19345d5aec763a74bd11a49f855bda7b3e4859a9968780378e5b53779c9c', 142),
}
CITED = [   # (file, address, the listing's text): every instruction of `DBC6` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_20.asm', 'DBC6', 'enter 0xa, 0'),
    ('seg_0AB9_20.asm', 'DBCA', 'push 0xa'),
    ('seg_0AB9_20.asm', 'DBCC', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'DBD1', 'inc ax'),
    ('seg_0AB9_20.asm', 'DBD2', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_20.asm', 'DBD5', 'mov di, word ptr [bp - 4]'),
    ('seg_0AB9_20.asm', 'DBD8', 'mov al, byte ptr [di + 0xd00]'),
    ('seg_0AB9_20.asm', 'DBDC', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'DBDE', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_20.asm', 'DBE1', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_20.asm', 'DBE5', 'jmp 0xdbea'),
    ('seg_0AB9_20.asm', 'DBE7', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DBEA', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DBED', 'cwde'),
    ('seg_0AB9_20.asm', 'DBEE', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DBF0', 'mov al, byte ptr [di + 0xd56]'),
    ('seg_0AB9_20.asm', 'DBF4', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'DBF6', 'mov dx, ax'),
    ('seg_0AB9_20.asm', 'DBF8', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DBFB', 'cwde'),
    ('seg_0AB9_20.asm', 'DBFC', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DBFE', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DC00', 'add word ptr [bp + di - 6], dx'),
    ('seg_0AB9_20.asm', 'DC03', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_20.asm', 'DC07', 'jne 0xdbe7'),
    ('seg_0AB9_20.asm', 'DC09', 'imul di, word ptr [bp - 4], 0x19'),
    ('seg_0AB9_20.asm', 'DC0D', 'add di, 0xccef'),
    ('seg_0AB9_20.asm', 'DC11', 'push ds'),
    ('seg_0AB9_20.asm', 'DC12', 'push di'),
    ('seg_0AB9_20.asm', 'DC13', 'push cs'),
    ('seg_0AB9_20.asm', 'DC14', 'call 0x11ca1'),
    ('seg_0AB9_20.asm', 'DC17', 'or al, al'),
    ('seg_0AB9_20.asm', 'DC19', 'je 0xdc1e'),
    ('seg_0AB9_20.asm', 'DC1B', 'jmp 0xdcfe'),
    ('seg_0AB9_20.asm', 'DC1E', 'imul di, word ptr [bp - 6], 0x19'),
    ('seg_0AB9_20.asm', 'DC22', 'add di, 0xccef'),
    ('seg_0AB9_20.asm', 'DC26', 'push ds'),
    ('seg_0AB9_20.asm', 'DC27', 'push di'),
    ('seg_0AB9_20.asm', 'DC28', 'push cs'),
    ('seg_0AB9_20.asm', 'DC29', 'call 0x11ca1'),
    ('seg_0AB9_20.asm', 'DC2C', 'or al, al'),
    ('seg_0AB9_20.asm', 'DC2E', 'je 0xdc33'),
    ('seg_0AB9_20.asm', 'DC30', 'jmp 0xdcfe'),
    ('seg_0AB9_20.asm', 'DC33', 'call far 24BC:0D3F'),
    ('seg_0AB9_20.asm', 'DC38', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_20.asm', 'DC3B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DC3E', 'cwde'),
    ('seg_0AB9_20.asm', 'DC3F', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DC41', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DC43', 'imul di, word ptr [bp + di - 6], 0x19'),
    ('seg_0AB9_20.asm', 'DC47', 'add di, 0xccef'),
    ('seg_0AB9_20.asm', 'DC4B', 'push ds'),
    ('seg_0AB9_20.asm', 'DC4C', 'pop es'),
    ('seg_0AB9_20.asm', 'DC4D', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_20.asm', 'DC50', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_20.asm', 'DC53', 'push 0xe'),
    ('seg_0AB9_20.asm', 'DC55', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_20.asm', 'DC59', 'mov al, 0'),
    ('seg_0AB9_20.asm', 'DC5B', 'jne 0xdc5e'),
    ('seg_0AB9_20.asm', 'DC5D', 'inc ax'),
    ('seg_0AB9_20.asm', 'DC5E', 'cwde'),
    ('seg_0AB9_20.asm', 'DC5F', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DC61', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DC63', 'imul di, word ptr [bp + di - 6], 0x19'),
    ('seg_0AB9_20.asm', 'DC67', 'add di, 0xccef'),
    ('seg_0AB9_20.asm', 'DC6B', 'push ds'),
    ('seg_0AB9_20.asm', 'DC6C', 'push di'),
    ('seg_0AB9_20.asm', 'DC6D', 'push cs'),
    ('seg_0AB9_20.asm', 'DC6E', 'call 0x11ae2'),
    ('seg_0AB9_20.asm', 'DC71', 'push ax'),
    ('seg_0AB9_20.asm', 'DC72', 'push 6'),
    ('seg_0AB9_20.asm', 'DC74', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_20.asm', 'DC77', 'push es'),
    ('seg_0AB9_20.asm', 'DC78', 'push di'),
    ('seg_0AB9_20.asm', 'DC79', 'push cs'),
    ('seg_0AB9_20.asm', 'DC7A', 'call 0x11ae2'),
    ('seg_0AB9_20.asm', 'DC7D', 'pop dx'),
    ('seg_0AB9_20.asm', 'DC7E', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'DC80', 'jae 0xdcfe'),
    ('seg_0AB9_20.asm', 'DC82', 'push 4'),
    ('seg_0AB9_20.asm', 'DC84', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_20.asm', 'DC87', 'push es'),
    ('seg_0AB9_20.asm', 'DC88', 'push di'),
    ('seg_0AB9_20.asm', 'DC89', 'push cs'),
    ('seg_0AB9_20.asm', 'DC8A', 'call 0x11a4c'),
    ('seg_0AB9_20.asm', 'DC8D', 'or al, al'),
    ('seg_0AB9_20.asm', 'DC8F', 'jne 0xdc9c'),
    ('seg_0AB9_20.asm', 'DC91', 'push 0x14'),
    ('seg_0AB9_20.asm', 'DC93', 'call far 24BC:0D1C'),
    ('seg_0AB9_20.asm', 'DC98', 'or al, al'),
    ('seg_0AB9_20.asm', 'DC9A', 'je 0xdcfe'),
    ('seg_0AB9_20.asm', 'DC9C', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_20.asm', 'DCA0', 'mov al, 0'),
    ('seg_0AB9_20.asm', 'DCA2', 'jne 0xdca5'),
    ('seg_0AB9_20.asm', 'DCA4', 'inc ax'),
    ('seg_0AB9_20.asm', 'DCA5', 'cwde'),
    ('seg_0AB9_20.asm', 'DCA6', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DCA8', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DCAA', 'imul di, word ptr [bp + di - 6], 0x19'),
    ('seg_0AB9_20.asm', 'DCAE', 'push word ptr [di - 0x3303]'),
    ('seg_0AB9_20.asm', 'DCB2', 'call far 1B55:4E0C'),
    ('seg_0AB9_20.asm', 'DCB7', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'DCB9', 'push ax'),
    ('seg_0AB9_20.asm', 'DCBA', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'DCBF', 'push ax'),
    ('seg_0AB9_20.asm', 'DCC0', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_20.asm', 'DCC3', 'push word ptr es:[di + 0xe]'),
    ('seg_0AB9_20.asm', 'DCC7', 'call far 1B55:4E0C'),
    ('seg_0AB9_20.asm', 'DCCC', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'DCCE', 'push ax'),
    ('seg_0AB9_20.asm', 'DCCF', 'call far 232A:076D'),
    ('seg_0AB9_20.asm', 'DCD4', 'pop dx'),
    ('seg_0AB9_20.asm', 'DCD5', 'cmp ax, dx'),
    ('seg_0AB9_20.asm', 'DCD7', 'jle 0xdcfe'),
    ('seg_0AB9_20.asm', 'DCD9', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DCDC', 'cwde'),
    ('seg_0AB9_20.asm', 'DCDD', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DCDF', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DCE1', 'mov al, byte ptr [bp + di - 6]'),
    ('seg_0AB9_20.asm', 'DCE4', 'mov byte ptr [0xd0a0], al'),
    ('seg_0AB9_20.asm', 'DCE7', 'cmp byte ptr [bp - 1], 0'),
    ('seg_0AB9_20.asm', 'DCEB', 'mov al, 0'),
    ('seg_0AB9_20.asm', 'DCED', 'jne 0xdcf0'),
    ('seg_0AB9_20.asm', 'DCEF', 'inc ax'),
    ('seg_0AB9_20.asm', 'DCF0', 'cwde'),
    ('seg_0AB9_20.asm', 'DCF1', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DCF3', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DCF5', 'mov al, byte ptr [bp + di - 6]'),
    ('seg_0AB9_20.asm', 'DCF8', 'mov byte ptr [0xd09f], al'),
    ('seg_0AB9_20.asm', 'DCFB', 'call 0x69b8'),
    ('seg_0AB9_20.asm', 'DCFE', 'leave'),
    ('seg_0AB9_20.asm', 'DCFF', 'ret 2'),
    ('seg_232A_01.asm', '0780', 'retf 2'),
    ('seg_0AB9_03.asm', '1CB8', 'retf 4'),
    ('seg_24BC_02.asm', '0D5E', 'retf'),
    ('seg_0AB9_03.asm', '1BD3', 'retf 6'),
    ('seg_0AB9_03.asm', '1ADF', 'retf 6'),
    ('seg_24BC_02.asm', '0D3C', 'retf 2'),
    ('seg_1B55_08.asm', '4E7E', 'retf 2'),
    ('seg_0AB9_11.asm', '6A79', 'ret'),
]

FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
STUB_NAMES = list(ORACLE.STUBS)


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


def random_case(rng):
    """(routine, args, regions, rets)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    for k in range(0x40):
        regions[0x0D00][k] = rng.randrange(0x11)          # the cell numbers (the harness's rows of 0x19 bytes hold 0x14 cells ... )
    regions[0x0D56] = bytearray(rng.randrange(4) for _ in range(2))
    if rng.random() < 0.5:                                # the words compared at `+0xE` of the two cells: equal, near, far
        for cell in range(0x20):
            at = 0xCCEF - 0xCCE0 + 0x19 * cell + 0xE
            if at + 1 < len(regions[0xCCE0]):
                v = rng.choice([0, 1, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x10000)])
                regions[0xCCE0][at], regions[0xCCE0][at + 1] = v & 0xFF, v >> 8
    rets = {'076D': [rng.randrange(0x11)] + [rng.choice([0, 1, 5, 0x7FFF, 0x8000, 0xFFFF]) for _ in range(2)], '1CA1': [rng.choice([0, 0, 0, 0x100, 1]) for _ in range(2)], '0D3F': [rng.choice([0, 1])],
            '1AE2': [rng.choice([0, 1, 5, 0x8000, 0xFFFF, rng.randrange(0x10000)]) for _ in range(2)], '1A4C': [rng.choice([0, 1, 0x100])], '0D1C': [rng.choice([0, 1, 0x100])],
            '4E0C': [rng.choice([0, 1, 0x7F, 0x80, 0x1FF, 0xFFFF]) for _ in range(2)]}
    return 'DBC6', [rng.randrange(0x10000)], {lo: bytes(raw) for lo, raw in regions.items()}, rets


SCENE = []


def machine(name, args, regions, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['calls'] != got['calls'] or not want['balanced']


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


def guarded(model):
    """The model's `Machine.stub` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub = model.Machine.stub
    if not getattr(stub, 'guarded', False):
        def limited(self, *args):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub(self, *args)
        limited.guarded = True
        model.Machine.stub = limited
    return model


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the call to the routine outside the batch with its word, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, rets in cases:
        want = machine(name, args, regions, rets)
        try:
            got = model.rule(regions, rets)
        except RuntimeError as e:
            got = {'error': str(e)}
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break
    return problems


def cell(number):
    return 0xCCEF + 0x19 * number


def N(claim, b=None, w=None, rets=None):
    """The named call: `b` / `w` the bytes / words of the data windows, `rets` the answers of the callees (the first answer of 076D is the draw)."""
    return (claim, 'DBC6', [0], state(b, w), rets or {})


NAMED = [   # (claim, routine, args, regions, rets)
    N('DBC6: 076D(10) draws; the first cell number is the byte DS:0D00 + draw + 1 plus DS:0D56, the second the draw + 1 plus DS:0D57; 1CA1 is asked of the second cell then the first', b={0xD00 + 4: 2, 0xD56: 1, 0xD57: 3}, rets={'076D': [3], '1CA1': [0, 0]}),
    N('DBC6: a non-zero low byte of the first 1CA1 answer ends the routine', rets={'076D': [3], '1CA1': [1]}),
    N('DBC6: a non-zero low byte of the second 1CA1 answer ends it; a high byte alone does not', rets={'076D': [3], '1CA1': [0x100, 1]}),
    N('DBC6: 0D3F picks the side; 1AE2(0xE, the other cell) then 1AE2(6, the side\'s cell); the second answer not below the first ends it', rets={'076D': [3], '0D3F': [1], '1AE2': [5, 5]}),
    N('DBC6: the second 1AE2 answer below the first goes on: 1A4C(4, the side\'s cell)', rets={'076D': [3], '0D3F': [0], '1AE2': [5, 4], '1A4C': [1]}),
    N('DBC6: 1A4C false: 0D1C(0x14) false ends the routine', rets={'076D': [3], '1AE2': [5, 4], '1A4C': [0], '0D1C': [0]}),
    N('DBC6: 1A4C false and 0D1C true goes on', rets={'076D': [3], '1AE2': [5, 4], '1A4C': [0], '0D1C': [1]}),
    N('DBC6: the words at +0xE of the two cells go through 4E0C and 076D; the side\'s result not above the other\'s (signed) ends it', w={cell(4) + 0xE: 0x1111, cell(0) + 0xE: 0x2222}, rets={'076D': [3, 7, 7], '1AE2': [5, 4], '1A4C': [1], '4E0C': [1, 2]}),
    N('DBC6: the side\'s result above the other\'s: DS:D0A0 := the side\'s cell number, DS:D09F := the other\'s, 69B8()', rets={'076D': [3, 1, 9], '1AE2': [5, 4], '1A4C': [1]}, b={0xD57: 2}),
    N('DBC6: the compare of the results is signed (0xFFFF is below 1)', rets={'076D': [3, 1, 0xFFFF], '1AE2': [5, 4], '1A4C': [1]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for a1, a2 in ((4, 5), (5, 5), (6, 5), (0, 0xFFFF), (0xFFFF, 0), (0x8000, 0x7FFF), (0x7FFF, 0x8000)):
        for side in (0, 1):
            cases.append(B(rets={'076D': [3], '0D3F': [side], '1AE2': [a1, a2], '1A4C': [1]}))
    for r1, r2 in ((0, 0), (1, 0), (0, 1), (0x7FFF, 0x8000), (0x8000, 0x7FFF), (0xFFFF, 0), (0, 0xFFFF), (5, 5)):
        for side in (0, 1):
            cases.append(B(rets={'076D': [3, r1, r2], '0D3F': [side], '1AE2': [5, 4], '1A4C': [1]}))
    for key in ((0, 0), (1, 0), (0x100, 0), (0, 0x100), (0xFF, 0xFF)):
        cases.append(B(rets={'076D': [2], '1CA1': list(key)}))
    for draw in (0, 1, 0x10):
        cases.append(B(b={0xD00 + draw + 1: 7, 0xD56: 2, 0xD57: 1}, rets={'076D': [draw, 1, 9], '1AE2': [5, 4], '1A4C': [1]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, rets)
        got = model.rule(regions, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rets in NAMED:
        out = machine(name, args, regions, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T366', 'what': 'the effects of the routine 0AB9:DBC6 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:4]}, the routine gives {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T366 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
