#!/usr/bin/env python3
"""T358: the routine `0AB9:52B6` (the copy of the 22 club-row words and the pass over the 22 rows that reads their flags): the listing it is run from, the rule against the record.

    python3 runs/T358/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the answers and the bytes the callees leave), the record
    python3 runs/T358/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't358_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '52B6'): ('seg_0AB9_09.asm', 'ad637bfffbfad3a8a002af7221b7c408a8ad77b8feff41443cb2756c11f4a5f8', 94),
}
CITED = [   # (file, address, the listing's text): every instruction of `52B6` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_09.asm', '52B6', 'enter 8, 0'),
    ('seg_0AB9_09.asm', '52BA', 'mov byte ptr [0xd0b8], 1'),
    ('seg_0AB9_09.asm', '52BF', 'push 4'),
    ('seg_0AB9_09.asm', '52C1', 'call far 1998:01E0'),
    ('seg_0AB9_09.asm', '52C6', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_09.asm', '52CB', 'jmp 0x52d0'),
    ('seg_0AB9_09.asm', '52CD', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '52D0', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_09.asm', '52D4', 'mov ax, word ptr [di - 0x3311]'),
    ('seg_0AB9_09.asm', '52D8', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_09.asm', '52DC', 'mov word ptr [di - 0x3309], ax'),
    ('seg_0AB9_09.asm', '52E0', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_09.asm', '52E4', 'jne 0x52cd'),
    ('seg_0AB9_09.asm', '52E6', 'mov al, byte ptr [0xd1ca]'),
    ('seg_0AB9_09.asm', '52E9', 'mov byte ptr [bp - 3], al'),
    ('seg_0AB9_09.asm', '52EC', 'cmp byte ptr [0xd0b9], 0'),
    ('seg_0AB9_09.asm', '52F1', 'je 0x52f6'),
    ('seg_0AB9_09.asm', '52F3', 'jmp 0x537a'),
    ('seg_0AB9_09.asm', '52F6', 'call 0x5267'),
    ('seg_0AB9_09.asm', '52F9', 'cmp byte ptr [bp - 3], 0'),
    ('seg_0AB9_09.asm', '52FD', 'mov al, 0'),
    ('seg_0AB9_09.asm', '52FF', 'jne 0x5302'),
    ('seg_0AB9_09.asm', '5301', 'inc ax'),
    ('seg_0AB9_09.asm', '5302', 'push ax'),
    ('seg_0AB9_09.asm', '5303', 'call 0xa4f2'),
    ('seg_0AB9_09.asm', '5306', 'mov word ptr [bp - 2], 1'),
    ('seg_0AB9_09.asm', '530B', 'jmp 0x5310'),
    ('seg_0AB9_09.asm', '530D', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_09.asm', '5310', 'imul di, word ptr [bp - 2], 0x19'),
    ('seg_0AB9_09.asm', '5314', 'add di, 0xccef'),
    ('seg_0AB9_09.asm', '5318', 'push ds'),
    ('seg_0AB9_09.asm', '5319', 'pop es'),
    ('seg_0AB9_09.asm', '531A', 'mov word ptr [bp - 8], di'),
    ('seg_0AB9_09.asm', '531D', 'mov word ptr [bp - 6], es'),
    ('seg_0AB9_09.asm', '5320', 'push es'),
    ('seg_0AB9_09.asm', '5321', 'push di'),
    ('seg_0AB9_09.asm', '5322', 'push cs'),
    ('seg_0AB9_09.asm', '5323', 'call 0x1ca1'),
    ('seg_0AB9_09.asm', '5326', 'or al, al'),
    ('seg_0AB9_09.asm', '5328', 'jne 0x5374'),
    ('seg_0AB9_09.asm', '532A', 'cmp byte ptr [0xd1ca], 0'),
    ('seg_0AB9_09.asm', '532F', 'jne 0x5350'),
    ('seg_0AB9_09.asm', '5331', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5334', 'push es'),
    ('seg_0AB9_09.asm', '5335', 'push di'),
    ('seg_0AB9_09.asm', '5336', 'push cs'),
    ('seg_0AB9_09.asm', '5337', 'call 0x1e4e'),
    ('seg_0AB9_09.asm', '533A', 'cwde'),
    ('seg_0AB9_09.asm', '533B', 'mov di, ax'),
    ('seg_0AB9_09.asm', '533D', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '5341', 'cwde'),
    ('seg_0AB9_09.asm', '5342', 'push ax'),
    ('seg_0AB9_09.asm', '5343', 'push 0'),
    ('seg_0AB9_09.asm', '5345', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5348', 'push es'),
    ('seg_0AB9_09.asm', '5349', 'push di'),
    ('seg_0AB9_09.asm', '534A', 'push cs'),
    ('seg_0AB9_09.asm', '534B', 'call 0x67d0'),
    ('seg_0AB9_09.asm', '534E', 'jmp 0x5374'),
    ('seg_0AB9_09.asm', '5350', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '5353', 'push es'),
    ('seg_0AB9_09.asm', '5354', 'push di'),
    ('seg_0AB9_09.asm', '5355', 'push cs'),
    ('seg_0AB9_09.asm', '5356', 'call 0x1e4e'),
    ('seg_0AB9_09.asm', '5359', 'or al, al'),
    ('seg_0AB9_09.asm', '535B', 'mov al, 0'),
    ('seg_0AB9_09.asm', '535D', 'jne 0x5360'),
    ('seg_0AB9_09.asm', '535F', 'inc ax'),
    ('seg_0AB9_09.asm', '5360', 'cwde'),
    ('seg_0AB9_09.asm', '5361', 'mov di, ax'),
    ('seg_0AB9_09.asm', '5363', 'mov al, byte ptr [di - 0x5cc8]'),
    ('seg_0AB9_09.asm', '5367', 'cwde'),
    ('seg_0AB9_09.asm', '5368', 'push ax'),
    ('seg_0AB9_09.asm', '5369', 'push 0'),
    ('seg_0AB9_09.asm', '536B', 'les di, ptr [bp - 8]'),
    ('seg_0AB9_09.asm', '536E', 'push es'),
    ('seg_0AB9_09.asm', '536F', 'push di'),
    ('seg_0AB9_09.asm', '5370', 'push cs'),
    ('seg_0AB9_09.asm', '5371', 'call 0x67d0'),
    ('seg_0AB9_09.asm', '5374', 'cmp word ptr [bp - 2], 0x16'),
    ('seg_0AB9_09.asm', '5378', 'jne 0x530d'),
    ('seg_0AB9_09.asm', '537A', 'leave'),
    ('seg_0AB9_09.asm', '537B', 'ret'),
    ('seg_1998_01.asm', '0228', 'retf 2'),
    ('seg_0AB9_09.asm', '52B5', 'ret'),
    ('seg_0AB9_16.asm', 'A5BB', 'ret 2'),
    ('seg_0AB9_03.asm', '1CB8', 'retf 4'),
    ('seg_0AB9_03.asm', '1E6E', 'retf 4'),
    ('seg_0AB9_11.asm', '6846', 'retf 8'),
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
    """(routine, args, regions, rets, effects)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    regions[0xD0B8][1] = rng.choice([0, 0, 0, 1, 2])           # DS:D0B9: non-zero ends the routine early
    regions[0xD1CA][0] = rng.choice([0, 0, 1, 0x80])
    rets = {'5267': [rng.choice([0, 1, 0x100, 0x7F00, rng.randrange(0x10000)])], '1CA1': [rng.choice([0, 0, 0, 1, 0x100, 0x101]) for _ in range(22)],
            '1E4E': [rng.choice([0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x1FF, rng.randrange(0x10000)]) for _ in range(22)]}
    effects = {}
    if rng.random() < 0.5:
        effects['5267'] = [[(0xD1CA, rng.choice([0, 1, 5]))]]
    if rng.random() < 0.3:
        effects['1CA1'] = [[(0xD1CA, rng.choice([0, 1, 5]))] if rng.random() < 0.2 else [] for _ in range(22)]
    return '52B6', [], {lo: bytes(raw) for lo, raw in regions.items()}, rets, effects


SCENE = []


def machine(name, args, regions, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rets, effects)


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
    for name, args, regions, rets, effects in cases:
        want = machine(name, args, regions, rets, effects)
        try:
            got = model.rule(regions, rets, effects)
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


def N(claim, b=None, w=None, rets=None, effects=None):
    """The named call: `b` / `w` the bytes / words of the data windows (the club-row words of the 22 rows at DS:CCEF + 0x19 row)."""
    return (claim, '52B6', [], state(b, w), rets or {}, effects or {})


def row(i):
    """The address of the row `i` (1 ... 0x16)."""
    return 0xCCEF + 0x19 * i


NAMED = [   # (claim, routine, args, regions, rets, effects)
    N('52B6: DS:D0B8 := 1, 01E0(4), the word at +0 of each of the 22 rows is copied to its +8, then 5267, A4F2(1) when DS:D1CA is 0; and for each row 1CA1(DS, row), 1E4E(DS, row), 67D0(the byte of DS:A338 + the answer, 0, DS, row)',
      w={row(1): 0x1111, row(0x16): 0x2222}),
    N('52B6: DS:D0B9 non-zero ends the routine after the copy (no 5267)', b={0xD0B9: 1}, w={row(2): 0x3333}),
    N('52B6: DS:D1CA read before 5267 gives A4F2\'s flag (1 when 0, else 0)', b={0xD1CA: 5}),
    N('52B6: A4F2\'s word carries the high byte of 5267\'s answer', rets={'5267': [0x7701]}),
    N('52B6: a non-zero 1CA1 answer (low byte) skips the row; a high byte alone does not', rets={'1CA1': [1, 0x100, 0]}),
    N('52B6: DS:D1CA 0 reads the 1E4E answer as a signed byte index (0xFF is -1: the byte DS:A337), the sign-extended byte goes to 67D0', rets={'1E4E': [0xFF, 0x80, 0x7F]}, b={0xA337: 0xF0, 0xA338: 0x12, 0xA2B8: 0x81, 0xA3B7: 0x7F}),
    N('52B6: DS:D1CA non-zero reads index 1 when the answer\'s low byte is 0, else 0', b={0xD1CA: 3, 0xA338: 0x21, 0xA339: 0xE1}, rets={'1E4E': [0, 1, 0x100]}),
    N('52B6: 5267 changing DS:D1CA is seen by the rows (the flag for A4F2 was read before)', b={0xD1CA: 0, 0xA338: 0x21, 0xA339: 0xE1}, effects={'5267': [[(0xD1CA, 1)]]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for d1ca in (0, 1, 0xFF):
        for answer in (0, 1, 0x7F, 0x80, 0xFF, 0x100, 0x17F, 0x180):
            cases.append(B(b={0xD1CA: d1ca, 0xA337: 0x85, 0xA338: 0x7F, 0xA339: 0x80, 0xA2B8: 0x81, 0xA3B7: 0x01}, rets={'1E4E': [answer] * 22}))
    for flag in (0, 1, 2, 0xFF):
        cases.append(B(b={0xD0B9: flag}))
    for first in (0, 1, 0x100, 0x101):
        cases.append(B(rets={'1CA1': [first] + [0] * 21}))
    for row_i in (1, 2, 0x15, 0x16):
        cases.append(B(w={row(row_i): 0xBEEF}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, rets, effects)
        got = model.rule(regions, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rets, effects in NAMED:
        out = machine(name, args, regions, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T358', 'what': 'the effects of the routine 0AB9:52B6 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T358 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
