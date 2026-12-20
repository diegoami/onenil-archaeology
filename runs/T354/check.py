#!/usr/bin/env python3
"""T354: the routine `0AB9:DA41` (the "HANG ON" screen: two lines of text, a club's name and a final call): the listing it is run from, the rule against the record.

    python3 runs/T354/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the two tables), the record
    python3 runs/T354/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't354_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'DA41'): ('seg_0AB9_20.asm', '6031681f5586aba432f72fa799f92d9b56ec6752acacf3324dfa608fa1880f38', 120),
}
CITED = [   # (file, address, the listing's text): every instruction of `DA41` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_20.asm', 'DA41', 'enter 0x202, 0'),
    ('seg_0AB9_20.asm', 'DA45', 'mov di, 0x63e2'),
    ('seg_0AB9_20.asm', 'DA48', 'push ds'),
    ('seg_0AB9_20.asm', 'DA49', 'push di'),
    ('seg_0AB9_20.asm', 'DA4A', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DA4D', 'push ds'),
    ('seg_0AB9_20.asm', 'DA4E', 'push di'),
    ('seg_0AB9_20.asm', 'DA4F', 'call far 232A:052F'),
    ('seg_0AB9_20.asm', 'DA54', 'mov di, 0x66b4'),
    ('seg_0AB9_20.asm', 'DA57', 'push ds'),
    ('seg_0AB9_20.asm', 'DA58', 'push di'),
    ('seg_0AB9_20.asm', 'DA59', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DA5C', 'push ds'),
    ('seg_0AB9_20.asm', 'DA5D', 'push di'),
    ('seg_0AB9_20.asm', 'DA5E', 'call far 232A:052F'),
    ('seg_0AB9_20.asm', 'DA63', 'mov di, 0x19de'),
    ('seg_0AB9_20.asm', 'DA66', 'push ds'),
    ('seg_0AB9_20.asm', 'DA67', 'push di'),
    ('seg_0AB9_20.asm', 'DA68', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DA6B', 'push ds'),
    ('seg_0AB9_20.asm', 'DA6C', 'push di'),
    ('seg_0AB9_20.asm', 'DA6D', 'call far 232A:052F'),
    ('seg_0AB9_20.asm', 'DA72', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_20.asm', 'DA76', 'jmp 0xda7b'),
    ('seg_0AB9_20.asm', 'DA78', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DA7B', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DA7E', 'cwde'),
    ('seg_0AB9_20.asm', 'DA7F', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DA81', 'mov al, byte ptr [di - 0x2f38]'),
    ('seg_0AB9_20.asm', 'DA85', 'push ax'),
    ('seg_0AB9_20.asm', 'DA86', 'lea di, [bp - 0x102]'),
    ('seg_0AB9_20.asm', 'DA8A', 'push ss'),
    ('seg_0AB9_20.asm', 'DA8B', 'push di'),
    ('seg_0AB9_20.asm', 'DA8C', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DA8F', 'cwde'),
    ('seg_0AB9_20.asm', 'DA90', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DA92', 'shl di, 1'),
    ('seg_0AB9_20.asm', 'DA94', 'mov ax, word ptr [di - 0x291c]'),
    ('seg_0AB9_20.asm', 'DA98', 'shl ax, 4'),
    ('seg_0AB9_20.asm', 'DA9B', 'les di, ptr [0xd7b2]'),
    ('seg_0AB9_20.asm', 'DA9F', 'add di, ax'),
    ('seg_0AB9_20.asm', 'DAA1', 'add di, 0xfff0'),
    ('seg_0AB9_20.asm', 'DAA5', 'push es'),
    ('seg_0AB9_20.asm', 'DAA6', 'push di'),
    ('seg_0AB9_20.asm', 'DAA7', 'call far 24BC:005A'),
    ('seg_0AB9_20.asm', 'DAAC', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_20.asm', 'DAAF', 'cwde'),
    ('seg_0AB9_20.asm', 'DAB0', 'mov di, ax'),
    ('seg_0AB9_20.asm', 'DAB2', 'mov al, byte ptr [di + 0xcde]'),
    ('seg_0AB9_20.asm', 'DAB6', 'push ax'),
    ('seg_0AB9_20.asm', 'DAB7', 'push 2'),
    ('seg_0AB9_20.asm', 'DAB9', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DABC', 'push ds'),
    ('seg_0AB9_20.asm', 'DABD', 'push di'),
    ('seg_0AB9_20.asm', 'DABE', 'call far 232A:041B'),
    ('seg_0AB9_20.asm', 'DAC3', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_20.asm', 'DAC7', 'jne 0xda78'),
    ('seg_0AB9_20.asm', 'DAC9', 'push 5'),
    ('seg_0AB9_20.asm', 'DACB', 'lea di, [bp - 0x202]'),
    ('seg_0AB9_20.asm', 'DACF', 'push ss'),
    ('seg_0AB9_20.asm', 'DAD0', 'push di'),
    ('seg_0AB9_20.asm', 'DAD1', 'lea di, [bp - 0x102]'),
    ('seg_0AB9_20.asm', 'DAD5', 'push ss'),
    ('seg_0AB9_20.asm', 'DAD6', 'push di'),
    ('seg_0AB9_20.asm', 'DAD7', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_20.asm', 'DADB', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_20.asm', 'DADE', 'xor ah, ah'),
    ('seg_0AB9_20.asm', 'DAE0', 'mov si, ax'),
    ('seg_0AB9_20.asm', 'DAE2', 'shl ax, 1'),
    ('seg_0AB9_20.asm', 'DAE4', 'add ax, si'),
    ('seg_0AB9_20.asm', 'DAE6', 'mov dx, ax'),
    ('seg_0AB9_20.asm', 'DAE8', 'imul ax, word ptr [0xd6e6], 0xae'),
    ('seg_0AB9_20.asm', 'DAEE', 'les di, ptr [0xd7ca]'),
    ('seg_0AB9_20.asm', 'DAF2', 'add di, ax'),
    ('seg_0AB9_20.asm', 'DAF4', 'add di, dx'),
    ('seg_0AB9_20.asm', 'DAF6', 'mov al, byte ptr es:[di - 0xb1]'),
    ('seg_0AB9_20.asm', 'DAFB', 'push ax'),
    ('seg_0AB9_20.asm', 'DAFC', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_20.asm', 'DB00', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_20.asm', 'DB03', 'push ax'),
    ('seg_0AB9_20.asm', 'DB04', 'call far 1B55:142B'),
    ('seg_0AB9_20.asm', 'DB09', 'call far 24BC:005A'),
    ('seg_0AB9_20.asm', 'DB0E', 'push 1'),
    ('seg_0AB9_20.asm', 'DB10', 'push 0x2a'),
    ('seg_0AB9_20.asm', 'DB12', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DB15', 'push ds'),
    ('seg_0AB9_20.asm', 'DB16', 'push di'),
    ('seg_0AB9_20.asm', 'DB17', 'call far 232A:041B'),
    ('seg_0AB9_20.asm', 'DB1C', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DB1F', 'push ds'),
    ('seg_0AB9_20.asm', 'DB20', 'push di'),
    ('seg_0AB9_20.asm', 'DB21', 'call far 1998:02DF'),
    ('seg_0AB9_20.asm', 'DB26', 'push 6'),
    ('seg_0AB9_20.asm', 'DB28', 'lea di, [bp - 0x102]'),
    ('seg_0AB9_20.asm', 'DB2C', 'push ss'),
    ('seg_0AB9_20.asm', 'DB2D', 'push di'),
    ('seg_0AB9_20.asm', 'DB2E', 'push word ptr [0xd6ea]'),
    ('seg_0AB9_20.asm', 'DB32', 'push word ptr [0xd6e8]'),
    ('seg_0AB9_20.asm', 'DB36', 'call far 232A:07C9'),
    ('seg_0AB9_20.asm', 'DB3B', 'push 3'),
    ('seg_0AB9_20.asm', 'DB3D', 'push 0x1b'),
    ('seg_0AB9_20.asm', 'DB3F', 'mov di, 0xdd5c'),
    ('seg_0AB9_20.asm', 'DB42', 'push ds'),
    ('seg_0AB9_20.asm', 'DB43', 'push di'),
    ('seg_0AB9_20.asm', 'DB44', 'call far 232A:030C'),
    ('seg_0AB9_20.asm', 'DB49', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_20.asm', 'DB4D', 'push es'),
    ('seg_0AB9_20.asm', 'DB4E', 'push di'),
    ('seg_0AB9_20.asm', 'DB4F', 'les di, ptr [0xd092]'),
    ('seg_0AB9_20.asm', 'DB53', 'push es'),
    ('seg_0AB9_20.asm', 'DB54', 'push di'),
    ('seg_0AB9_20.asm', 'DB55', 'push 0xfa0'),
    ('seg_0AB9_20.asm', 'DB58', 'call far 24BC:01C2'),
    ('seg_0AB9_20.asm', 'DB5D', 'leave'),
    ('seg_0AB9_20.asm', 'DB5E', 'ret'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_24BC_01.asm', '0095', 'retf 4'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_1B55_02.asm', '153F', 'retf 4'),
    ('seg_1998_01.asm', '0335', 'retf 4'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
    ('seg_232A_01.asm', '039A', 'retf 0xe'),
    ('seg_24BC_01.asm', '0200', 'retf 0xa'),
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
    """(routine, args, regions, first, clubs, rets)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    w6 = rng.choice([2, 3, rng.randrange(2, 0x59)])       # the club row's index stays inside the harness's table (the byte read is at 0xAE * w6 + 3 * the byte - 0xB1)
    regions[0xD6E4][2:4] = bytes([w6 & 0xFF, w6 >> 8])
    first = bytes(rng.randrange(256) for _ in range(0x2000))
    clubs = bytes(rng.randrange(256) for _ in range(ORACLE.CLUBS_SIZE))
    return 'DA41', [], {lo: bytes(raw) for lo, raw in regions.items()}, first, clubs, {}


SCENE = []


def machine(name, args, regions, first, clubs, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, first, clubs, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['calls'] != got['calls'] or not want['balanced']


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


def guarded(model):
    """The model's `Machine.call` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub = model.Machine.call
    if not getattr(stub, 'guarded', False):
        def limited(self, *args):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub(self, *args)
        limited.guarded = True
        model.Machine.call = limited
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
    for name, args, regions, first, clubs, rets in cases:
        want = machine(name, args, regions, first, clubs, rets)
        try:
            got = model.rule(regions, first, clubs, rets)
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


def table(size, items):
    """A table of `size` bytes with the given {offset: value}."""
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


def N(claim, b=None, w=None, first=None, clubs=None):
    """The named call: `b` / `w` the bytes / words of the data windows, `first` / `clubs` {offset: byte} of the tables `DS:D7D2` / `D7CA` point at."""
    return (claim, 'DA41', [], state(b, {0xD6E6: 2, **(w or {})}), table(0x2000, first or {}), table(ORACLE.CLUBS_SIZE, clubs or {}), {})


NAMED = [   # (claim, routine, args, regions, first, clubs, rets)
    N('DA41: the three strings 052F(DS:63E2), (DS:66B4), (DS:19DE), then the two lines of the loop (005A and 041B each) and the club line (142B, 005A, 041B(1, 0x2A)), 02DF, 07C9, 030C and 01C2(0xFA0) in this order'),
    N('DA41: each turn of the loop sends the byte DS:D0C8 + side and the table word DS:D6E4 + 2 side << 4 (less 0x10 from the pointer DS:D7B2) to 005A, and the byte DS:0CDE + side to 041B',
      b={0xD0C8: 0x11, 0xD0C9: 0x22, 0x0CDE: 0x33, 0x0CDF: 0x44}, w={0xD6E4: 3, 0xD6E6: 5, 0xD7B2: 0x1000, 0xD7B4: 0x2000}),
    N('DA41: 142B gets the byte of the club rows (DS:D7CA + 0xAE * DS:D6E6 + 3 * the byte DS:D7D2 points at - 0xB1) and that byte, both with the high byte of the product 0xAE * DS:D6E6 above them',
      w={0xD6E6: 0x0023}, first={0: 2}, clubs={0xAE * 0x23 + 6 - 0xB1: 0x5A}),
    N('DA41: 07C9 gets the words DS:D6EA and DS:D6E8; 01C2 the screen pointer DS:DD5C and the pointer DS:D092 as segment and offset words, and 0xFA0', w={0xD6EA: 0x1111, 0xD6E8: 0x2222, 0xDD5C: 0x3333, 0xDD5E: 0x4444, 0xD092: 0x5555, 0xD094: 0x6666}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for w6 in (2, 3, 0x23, 0x58):
        for byte in (0, 1, 2, 0xFF):
            cases.append(B(w={0xD6E6: w6}, first={0: byte}, clubs={(0xAE * w6 + 3 * byte - 0xB1) & 0xFFFF: 0x77}))
    for side, words in ((0, (0, 1, 0xFFF, 0xFFFF)), (1, (2, 3, 0x58))):      # the word of side 1 is also the club row's index
        for word in words:
            cases.append(B(w={0xD6E4 + 2 * side: word, 0xD7B2: 0xFFF0, 0xD7B4: 0x1234}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, first, clubs, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, first, clubs, rets)
        got = model.rule(regions, first, clubs, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, first, clubs, rets in NAMED:
        out = machine(name, args, regions, first, clubs, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T354', 'what': 'the effects of the routine 0AB9:DA41 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T354 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
