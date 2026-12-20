#!/usr/bin/env python3
"""T350: the routine `0AB9:BAF6(player, club)`: the listing it is run from, the rule against the record.

    python3 runs/T350/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the 8-byte rows, the arguments, the answers of the callees), the record
    python3 runs/T350/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't350_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'BAF6'): ('seg_0AB9_18.asm', 'f044bc073f198b2b0cf885d6f21d4e51204018b54dda2c92296d22b0586e7a70', 51),
}
CITED = [   # (file, address, the listing's text): every instruction of `BAF6` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_18.asm', 'BAF6', 'enter 0x20a, 0'),
    ('seg_0AB9_18.asm', 'BAFA', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BAFD', 'shl ax, 3'),
    ('seg_0AB9_18.asm', 'BB00', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_18.asm', 'BB04', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BB06', 'mov word ptr [bp - 6], di'),
    ('seg_0AB9_18.asm', 'BB09', 'mov word ptr [bp - 4], es'),
    ('seg_0AB9_18.asm', 'BB0C', 'imul ax, word ptr [bp + 4], 0x3e'),
    ('seg_0AB9_18.asm', 'BB10', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_18.asm', 'BB14', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BB16', 'add di, 0xffc2'),
    ('seg_0AB9_18.asm', 'BB1A', 'les di, ptr [bp - 6]'),
    ('seg_0AB9_18.asm', 'BB1D', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_18.asm', 'BB20', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BB22', 'cmp ax, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BB25', 'jne 0xbb36'),
    ('seg_0AB9_18.asm', 'BB27', 'push word ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BB2A', 'push word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BB2D', 'call far 1B55:7B19'),
    ('seg_0AB9_18.asm', 'BB32', 'or al, al'),
    ('seg_0AB9_18.asm', 'BB34', 'jne 0xbb3a'),
    ('seg_0AB9_18.asm', 'BB36', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BB38', 'jmp 0xbb3c'),
    ('seg_0AB9_18.asm', 'BB3A', 'mov al, 1'),
    ('seg_0AB9_18.asm', 'BB3C', 'push ax'),
    ('seg_0AB9_18.asm', 'BB3D', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_18.asm', 'BB41', 'push ss'),
    ('seg_0AB9_18.asm', 'BB42', 'push di'),
    ('seg_0AB9_18.asm', 'BB43', 'mov di, 0xbadb'),
    ('seg_0AB9_18.asm', 'BB46', 'push cs'),
    ('seg_0AB9_18.asm', 'BB47', 'push di'),
    ('seg_0AB9_18.asm', 'BB48', 'call far 26C9:0B53'),
    ('seg_0AB9_18.asm', 'BB4D', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_18.asm', 'BB51', 'push ss'),
    ('seg_0AB9_18.asm', 'BB52', 'push di'),
    ('seg_0AB9_18.asm', 'BB53', 'push word ptr [bp + 6]'),
    ('seg_0AB9_18.asm', 'BB56', 'call far 1B55:44DC'),
    ('seg_0AB9_18.asm', 'BB5B', 'call far 26C9:0BD2'),
    ('seg_0AB9_18.asm', 'BB60', 'mov di, 0xbae6'),
    ('seg_0AB9_18.asm', 'BB63', 'push cs'),
    ('seg_0AB9_18.asm', 'BB64', 'push di'),
    ('seg_0AB9_18.asm', 'BB65', 'call far 26C9:0BD2'),
    ('seg_0AB9_18.asm', 'BB6A', 'call far 232A:0098'),
    ('seg_0AB9_18.asm', 'BB6F', 'mov byte ptr [bp - 1], al'),
    ('seg_0AB9_18.asm', 'BB72', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_18.asm', 'BB75', 'leave'),
    ('seg_0AB9_18.asm', 'BB76', 'ret 4'),
    ('seg_1B55_12.asm', '7B60', 'retf 4'),
    ('seg_26C9_02.asm', '0B6A', 'retf 4'),
    ('seg_1B55_07.asm', '453A', 'retf 2'),
    ('seg_26C9_02.asm', '0BFB', 'retf 4'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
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


def random_case(rng):
    """(routine, args, rows8, rets)."""
    player = rng.choice([0, 1, 3, rng.randrange(0x400)])
    club = rng.choice([0, 1, 2, rng.randrange(256), rng.randrange(0x10000)])
    rows8 = bytearray(rng.randrange(256) for _ in range(0x2000))
    if rng.random() < 0.5:
        rows8[player << 3] = club & 0xFF
    rets = {'7B19': [rng.choice([0, 1, 0x100, 0x101, 0x5500, 0x5501, rng.randrange(0x10000)])], '0098': [rng.randrange(0x10000)]}
    return 'BAF6', [player, club], bytes(rows8), rets


SCENE = []


def machine(name, args, rows8, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, rows8, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['ax'] != got['value'] or want['calls'] != got['calls'] or not want['balanced']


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
    for name, args, rows8, rets in cases:
        want = machine(name, args, rows8, rets)
        try:
            got = model.rule(args, rows8, rets)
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


def table(items, size=0x2000):
    """A table of `size` bytes with the given {offset: value}."""
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


def N(claim, player=3, club=2, rows=None, rets=None):
    """The named call: `rows` {offset: byte} of the 8-byte rows."""
    return (claim, 'BAF6', [player, club], table(rows or {}), rets or {})


NAMED = [   # (claim, routine, args, rows8, rets)
    N('BAF6: the row byte 0 differs from the club: no 7B19; the flag word 0 goes to the last call with the buffer at [bp - 0x20a]; 0B53, 44DC(player), 0BD2 twice follow', rows={3 * 8: 5}),
    N('BAF6: the row byte 0 equals the club: 7B19(player, club) is called; its answer 0 leaves the flag 0', rows={3 * 8: 2}),
    N('BAF6: ... its answer non-zero (low byte) makes the flag 1', rows={3 * 8: 2}, rets={'7B19': [1]}),
    N('BAF6: only the low byte of the answer counts for the flag (0x100: flag 0), but its high byte stays in the word pushed', rows={3 * 8: 2}, rets={'7B19': [0x100]}),
    N('BAF6: the answer of the last call (0098) is the routine\'s', rows={3 * 8: 5}, rets={'0098': [0x1234]}),
    N('BAF6: another player\'s row (8 * player)', player=9, club=7, rows={9 * 8: 7}, rets={'7B19': [1]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for club in (0, 1, 2, 0xFF, 0x100, 0x102, 0xFFFF):
        for row in (0, 1, 2, 0xFF):
            for reply in (0, 1, 0x100, 0x101, 0xFF00, 0xFFFF):
                cases.append(B(club=club, rows={3 * 8: row}, rets={'7B19': [reply], '0098': [0x00AA]}))
    for player in (0, 1, 0x3FF):
        cases.append(B(player=player, club=4, rows={player * 8: 4}, rets={'7B19': [1]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, rows8, rets in (NAMED if named is None else named):
        want = machine(name, args, rows8, rets)
        got = model.rule(args, rows8, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, rows8, rets in NAMED:
        out = machine(name, args, rows8, rets)
        cases.append({'claim': claim, 'routine': name, 'ax': out['ax'], 'calls': [list(c) for c in out['calls']], 'balanced': out['balanced']})
    return {'task': 'T350', 'what': 'the effects of the routine 0AB9:BAF6 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, the value returned)', 'cases': cases}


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
    print(f'T350 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
