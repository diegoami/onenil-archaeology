#!/usr/bin/env python3
"""T474: two unread routines of segment 1B55, `4F05` and `50EB`: the listings they are run from, the rules against the machine code.

    python3 runs/T474/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees), the record
    python3 runs/T474/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't474_{name}', HERE / f'{name}.py')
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
    regions={0x129E: 0x34, 0xD674: 0x10},      # the data segment's bytes the routines read or write
    tables={0x3C00: 0x2000, 0x3E00: 0x2000},
    pointers={0xD7BA: 0x3C00, 0xD7C2: 0x3E00},
    stubs={
        '1B55:4A37': stub(0x1B55, 0x4A37, True, 'w'), '1B55:4B4A': stub(0x1B55, 0x4B4A, True, 'ww'),
    },
    entries={'4F05': (0x1B55, 0x4F05, 1, True), '50EB': (0x1B55, 0x50EB, 3, True)},
    frames={'4F05': ((0xFFE2, 6),), '50EB': ((0xFFD6, 0xE),)},
)
WIDTHS = {'4F05': 8, '50EB': 0}      # the bits of the answer the callers read (AL for 4F05)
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


DEFAULT_POINTERS = {0xD7BA: 0, 0xD7C2: 0x3E}      # the far pointers' offset words: the harness's tables start at their first byte (the club rows at 0x3E: the routines subtract it)


def case(name, args=(), b=None, w=None, players=None, clubs=None, rets=None, pointers=None, frame=b''):
    """(routine, args, regions, tables, pointers, frame, rets, entry): the state is zero except for what is given; `entry` is (the words pushed, whether the routine returns near)."""
    return (name, tuple(args), state(b, w), {0x3C00: table(players), 0x3E00: table(clubs)}, {**DEFAULT_POINTERS, **(pointers or {})}, bytes(frame), rets or {},
            (ORACLE.ENTRIES[name][2], not ORACLE.ENTRIES[name][3]))


def random_case(rng):
    return RANDOM[rng.choice(list(RANDOM))](rng)


def window(rng, groups=(0, 1, 2, 3, 4, 5)):
    """The bytes of DS:129E ...: the tables the routines read (12BA: three values 0 ... 2, 12BE: a group per position, 12CC, 12CD: divisors)."""
    raw = {0x129E + k: rng.randrange(256) for k in range(0x34)}
    for k in range(3):
        raw[0x12BA + k] = rng.randrange(3)
    for k in range(14):
        raw[0x12BE + k] = rng.choice(groups)
    raw[0x12CC], raw[0x12CD] = rng.randrange(1, 10), rng.randrange(1, 10)
    return raw


def random_4f05(rng):
    p = rng.randrange(0, 40)
    return case('4F05', (p,), b=window(rng), players={8 * p + 6: rng.choice([0, 3, 4, 7, 8, 10, 11, 1, 2, 9, rng.randrange(256)]), 8 * p + 7: rng.choice([0, 0, 1, 5, 13, rng.randrange(14)])})


def random_50eb(rng):
    club, side = rng.randrange(0, 20), rng.randrange(2)
    ids = [rng.choice([0, 0, rng.randrange(1, 60), rng.randrange(256, 1000)]) for _ in range(11)]
    clubs = {0x3E * club + 2 * k: ids[k] & 0xFF for k in range(11)}
    clubs.update({0x3E * club + 2 * k + 1: ids[k] >> 8 for k in range(11)})
    clubs[0x3E * club + 0x37] = rng.choice([0, 0, 1, rng.randrange(256)])
    players = {8 * p + 6: rng.randrange(14) for p in list(range(60)) + ids}
    b = window(rng)
    b.update({0xD674 + k: rng.choice([0, rng.randrange(256)]) for k in range(0x10)})
    count = 12
    rets = {'1B55:4A37': [rng.choice([0, 1, 0x100, rng.randrange(0x10000)])], '1B55:4B4A': [rng.choice([0, 1, 5, 0x7FFF, 0x8001, 0xFFFF, rng.randrange(0x10000)]) for _ in range(count)]}
    return case('50EB', (club, side, rng.choice([0, 1, 0x100, 0x101])), b=b, clubs=clubs, players=players, rets=rets)


RANDOM = {'4F05': random_4f05, '50EB': random_50eb}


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


def flagged(position, other, kind, p=1):
    """The state for 4F05(p): the position (byte +6) and the byte +7 of the player's row; `kind` the byte 4E81 gives (DS:129E + 14 x DS:[12BA + p mod 3] + byte +7)."""
    return dict(args=(p,), b={0x12BA + p % 3: 0, 0x129E + other: kind}, players={8 * p + 6: position, 8 * p + 7: other})


NAMED = [   # (claim, routine, args, regions, tables, pointers, frame, rets, entry)
    N('4F05: a kind of 4E81 that is not 0 and a position of 3, 7 or 10 give 1', '4F05', **flagged(3, 0, 1)),
    N('4F05: a kind of 0 and a position of 4, 8 or 11 give 1; a kind that is not 0 and the position 4 do not', '4F05', **flagged(8, 0, 0)),
    N('4F05: the position 0 with a byte +7 that is not 0 gives 1', '4F05', **flagged(0, 5, 0)),
    N('4F05: a position that is not 0 with a byte +7 of 0 gives 1', '4F05', **flagged(2, 0, 0)),
    N('4F05: the position 0 with a byte +7 of 0 gives 0', '4F05', **flagged(0, 0, 0)),
    N('4F05: a position that is not 0 with a byte +7 that is not 0 (kind 0, position 1) gives 0', '4F05', **flagged(1, 3, 0)),
    N('50EB: the ratings DS:D674 + 4 k + 2 side are cleared, 4A37(club) is asked, then 4B4A(player, 0) for each player of the club\'s record that is not 0, the value (plus the club\'s 4A37 when not 0) goes to the group t of the position: below 4 to the rating t, otherwise halved to the ratings t - 3 and t - 2',
      '50EB', (2, 1, 0), clubs={0x3E * 2 + 0: 1, 0x3E * 2 + 2: 2, 0x3E * 2 + 4: 3}, players={8 * 1 + 6: 0, 8 * 2 + 6: 1, 8 * 3 + 6: 2},
      b={0xD674 + k: 0x11 for k in range(0x10)} | {0x12BE: 0, 0x12BF: 1, 0x12C0: 4, 0x12CC: 2, 0x12CD: 3}, rets={'1B55:4A37': [5], '1B55:4B4A': [10, 20, 30]}),
    N('50EB: a non-zero flag adds to each rating its quotient by the byte DS:12CC (the club\'s byte +0x37 is 0) or DS:12CD', '50EB', (2, 0, 1), clubs={0x3E * 2 + 0x37: 0}, b={0xD674 + k: 0x10 for k in range(0x10)} | {0x12CC: 4, 0x12CD: 8}),
]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for position in (0, 1, 3, 4, 7, 8, 10, 11, 12):
        for other in (0, 1, 13):
            for kind in (0, 1, 0xFF):
                for p in (0, 1, 2, 4):
                    cases.append(B('4F05', **flagged(position, other, kind, p)))
    for answers in ([0, 0, 0], [1, 1, 1], [0x7FFF, 0x7FFF, 0x7FFF], [0xFFFF, 0xFFFF, 0xFFFF], [3, 4, 5]):
        for bonus in (0, 1, 0xFFFF):
            for group in (0, 3, 4, 5):
                for flag in (0, 1, 0x100):
                    cases.append(B('50EB', (1, 1, flag), clubs={0x3E * 1 + 2 * k: k + 1 for k in range(3)} | {0x3E + 0x37: group & 1}, players={8 * k + 6: group for k in range(1, 4)},
                                   b={0x12BE + g: g for g in range(14)} | {0x12CC: 3, 0x12CD: 5}, rets={'1B55:4A37': [bonus], '1B55:4B4A': answers}))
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
    return {'task': 'T474', 'what': 'the effects of the routines 1998:00D6, 015A and 01E0 run as machine code from the listing bytes (the answer, the calls to the stubbed routines with the words they see, digests of the memory after)', 'cases': cases}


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
    print(f'T474 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
