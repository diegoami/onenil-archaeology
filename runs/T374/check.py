#!/usr/bin/env python3
"""T374: the routine `0AB9:B570` (two passes over the sides' twenty players: the position byte of the 15-byte rows set from a table, then adjusted where the 8-byte row says 0xD): the listing it is run from, the rule against the record.

    python3 runs/T374/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the three tables, the answers of the callees), the record
    python3 runs/T374/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't374_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'B570'): ('seg_0AB9_17.asm', '7150e3835b0d28ec3c334de238337013f7c34f95c33e57903b59abb19ed2e999', 128),
}
CITED = [   # (file, address, the listing's text): every instruction of `B570` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_17.asm', 'B570', 'enter 0xe, 0'),
    ('seg_0AB9_17.asm', 'B574', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_17.asm', 'B578', 'jmp 0xb57d'),
    ('seg_0AB9_17.asm', 'B57A', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B57D', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_17.asm', 'B582', 'jmp 0xb587'),
    ('seg_0AB9_17.asm', 'B584', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B587', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B58A', 'cwde'),
    ('seg_0AB9_17.asm', 'B58B', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B58D', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B58F', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_17.asm', 'B594', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'B598', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B59A', 'add di, 0xffc2'),
    ('seg_0AB9_17.asm', 'B59E', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_17.asm', 'B5A1', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_17.asm', 'B5A4', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B5A7', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B5A9', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B5AB', 'cmp word ptr es:[di - 2], 0'),
    ('seg_0AB9_17.asm', 'B5B0', 'je 0xb5db'),
    ('seg_0AB9_17.asm', 'B5B2', 'mov dx, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B5B5', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B5B8', 'cwde'),
    ('seg_0AB9_17.asm', 'B5B9', 'imul di, ax, 0x14'),
    ('seg_0AB9_17.asm', 'B5BC', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B5BE', 'mov dl, byte ptr [di - 0x2e69]'),
    ('seg_0AB9_17.asm', 'B5C2', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B5C5', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B5C7', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B5CA', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B5CC', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_17.asm', 'B5D1', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_17.asm', 'B5D5', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B5D7', 'mov byte ptr es:[di + 6], dl'),
    ('seg_0AB9_17.asm', 'B5DB', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_0AB9_17.asm', 'B5DF', 'jne 0xb584'),
    ('seg_0AB9_17.asm', 'B5E1', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_17.asm', 'B5E5', 'jne 0xb57a'),
    ('seg_0AB9_17.asm', 'B5E7', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_17.asm', 'B5EB', 'jmp 0xb5f0'),
    ('seg_0AB9_17.asm', 'B5ED', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B5F0', 'mov word ptr [bp - 6], 1'),
    ('seg_0AB9_17.asm', 'B5F5', 'jmp 0xb5fa'),
    ('seg_0AB9_17.asm', 'B5F7', 'inc word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B5FA', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B5FD', 'cwde'),
    ('seg_0AB9_17.asm', 'B5FE', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B600', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B602', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_17.asm', 'B607', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'B60B', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B60D', 'add di, 0xffc2'),
    ('seg_0AB9_17.asm', 'B611', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_17.asm', 'B614', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_17.asm', 'B617', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B61A', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B61C', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B61E', 'cmp word ptr es:[di - 2], 0'),
    ('seg_0AB9_17.asm', 'B623', 'je 0xb6a1'),
    ('seg_0AB9_17.asm', 'B625', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B628', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B62A', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B62D', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B62F', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_17.asm', 'B633', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'B636', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'B63A', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B63C', 'cmp byte ptr es:[di + 6], 0xd'),
    ('seg_0AB9_17.asm', 'B641', 'jne 0xb6a1'),
    ('seg_0AB9_17.asm', 'B643', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B646', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B648', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B64A', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B64D', 'cwde'),
    ('seg_0AB9_17.asm', 'B64E', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B651', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B653', 'cmp word ptr [di - 0x2eba], 0x1388'),
    ('seg_0AB9_17.asm', 'B659', 'jge 0xb6a1'),
    ('seg_0AB9_17.asm', 'B65B', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B65E', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B660', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B663', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B665', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_17.asm', 'B669', 'push bp'),
    ('seg_0AB9_17.asm', 'B66A', 'call 0xb52c'),
    ('seg_0AB9_17.asm', 'B66D', 'or al, al'),
    ('seg_0AB9_17.asm', 'B66F', 'je 0xb6a1'),
    ('seg_0AB9_17.asm', 'B671', 'mov ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B674', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B676', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B679', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B67B', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_17.asm', 'B680', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_17.asm', 'B684', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B686', 'mov word ptr [bp - 0xe], di'),
    ('seg_0AB9_17.asm', 'B689', 'mov word ptr [bp - 0xc], es'),
    ('seg_0AB9_17.asm', 'B68C', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_17.asm', 'B690', 'cwde'),
    ('seg_0AB9_17.asm', 'B691', 'add ax, 0xfffd'),
    ('seg_0AB9_17.asm', 'B694', 'push ax'),
    ('seg_0AB9_17.asm', 'B695', 'call far 1998:0DAE'),
    ('seg_0AB9_17.asm', 'B69A', 'les di, ptr [bp - 0xe]'),
    ('seg_0AB9_17.asm', 'B69D', 'mov byte ptr es:[di + 6], al'),
    ('seg_0AB9_17.asm', 'B6A1', 'cmp word ptr [bp - 6], 0xb'),
    ('seg_0AB9_17.asm', 'B6A5', 'je 0xb6aa'),
    ('seg_0AB9_17.asm', 'B6A7', 'jmp 0xb5f7'),
    ('seg_0AB9_17.asm', 'B6AA', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_17.asm', 'B6AE', 'je 0xb6b3'),
    ('seg_0AB9_17.asm', 'B6B0', 'jmp 0xb5ed'),
    ('seg_0AB9_17.asm', 'B6B3', 'leave'),
    ('seg_0AB9_17.asm', 'B6B4', 'ret'),
    ('seg_0AB9_17.asm', 'B56D', 'ret 4'),
    ('seg_1998_02.asm', '0DD2', 'retf 2'),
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
    """(routine, args, regions, clubs, rows8, rows15, rets)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    for off in (0xD6E4 - 0xD6E0, 0xD6E6 - 0xD6E0):
        regions[0xD6E0][off], regions[0xD6E0][off + 1] = rng.randrange(1, 0x70), 0
    for k in range(0x28):                                  # the 0x28 rating words D146 ... near the 0x1388 limit
        if rng.random() < 0.5:
            v = rng.choice([0, 0x1387, 0x1388, 0x1389, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x10000)])
            regions[0xD140][6 + 2 * k], regions[0xD140][7 + 2 * k] = v & 0xFF, v >> 8
    clubs = bytearray(0x2000)
    for side in (0, 1):
        w = regions[0xD6E0][4 + 2 * side]
        for slot in range(1, 0x16):                        # one slot beyond the twenty the routine reads
            v = rng.choice([0, 0, 1, 2, rng.randrange(1, 0x200)])
            at = 62 * w + 2 * slot - 0x40
            clubs[at], clubs[at + 1] = v & 0xFF, v >> 8
    rows8 = bytearray(rng.choice([0, 0xD, 0xD, 1, rng.randrange(256)]) for _ in range(0x2000))
    rows15 = bytes(rng.randrange(256) for _ in range(0x2000))
    rets = {'B52C': [rng.choice([0, 1, 0x100, 0x101]) for _ in range(30)], '0DAE': [rng.choice([0, 1, 0x7F, 0x80, 0x1FF, 0xFFFF, rng.randrange(0x10000)]) for _ in range(30)]}
    return 'B570', [], {lo: bytes(raw) for lo, raw in regions.items()}, bytes(clubs), bytes(rows8), rows15, rets


SCENE = []


def machine(name, args, regions, clubs, rows8, rows15, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, clubs, rows8, rows15, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['rows15'] != got['rows15'] or want['calls'] != got['calls'] or not want['balanced']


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
    for name, args, regions, clubs, rows8, rows15, rets in cases:
        want = machine(name, args, regions, clubs, rows8, rows15, rets)
        try:
            got = model.rule(regions, clubs, rows8, rows15, rets)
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


SIDE0, SIDE1 = 3, 4         # the club rows' numbers the named calls give the two sides (the words DS:D6E4, D6E6)


def club_table(players):
    """The club rows `DS:D7C2` points at (0x2000 bytes): `players` {(side, slot): the word}."""
    raw = bytearray(0x2000)
    for (side, slot), v in players.items():
        at = 62 * (SIDE0, SIDE1)[side] + 2 * slot - 0x40
        raw[at], raw[at + 1] = v & 0xFF, v >> 8
    return bytes(raw)


def table(items, size=0x2000):
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


def N(claim, players=None, b=None, w=None, rows8=None, rows15=None, rets=None):
    """The named call: `players` {(side, slot): the player number}, `b` / `w` the bytes / words of the data windows, `rows8` / `rows15` {offset: byte} of the two row tables."""
    return (claim, 'B570', [], state(b, {0xD6E4: SIDE0, 0xD6E6: SIDE1, **(w or {})}), club_table(players or {}), table(rows8 or {}), table(rows15 or {}), rets or {})


NAMED = [   # (claim, routine, args, regions, clubs, rows8, rows15, rets)
    N('B570: no player: nothing is written and nothing called'),
    N('B570: the player 5 of side 0 slot 2: the byte DS:D197 + 0x14 side + slot goes into the 15-byte row 5 at +6', players={(0, 2): 5}, b={0xD197 + 2: 0x42}),
    N('B570: side 1 reads DS:D6E6 for its club row and the byte at D197 + 0x14 + slot', players={(1, 3): 7}, b={0xD197 + 0x14 + 3: 0x33}),
    N('B570: the second pass: the 8-byte row byte +6 is 0xD, the rating word below 0x1388: B52C(player, frame pointer); a false answer leaves the row', players={(0, 1): 9}, rows8={9 * 8 + 6: 0xD}),
    N('B570: B52C true: the row byte +6 (signed) - 3 goes to 1998:0DAE, its low byte is stored', players={(0, 1): 9}, rows8={9 * 8 + 6: 0xD}, rows15={9 * 15 + 6: 0x80}, rets={'B52C': [1], '0DAE': [0x1AB]}),
    N('B570: a rating word of 0x1388 or more (signed) skips the player', players={(0, 1): 9}, rows8={9 * 8 + 6: 0xD}, w={0xD146 + 2: 0x1388}, rets={'B52C': [1]}),
    N('B570: a rating word above 0x7FFF (negative) does not skip it', players={(0, 1): 9}, rows8={9 * 8 + 6: 0xD}, w={0xD146 + 2: 0x8000}, rets={'B52C': [1]}),
    N('B570: the second pass looks at the slots 1 ... 0xB only', players={(0, 0xC): 9}, rows8={9 * 8 + 6: 0xD}, rets={'B52C': [1]}),
    N('B570: a row byte +6 other than 0xD skips the player', players={(0, 1): 9}, rows8={9 * 8 + 6: 0xC}, rets={'B52C': [1]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for rating in (0, 0x1387, 0x1388, 0x1389, 0x7FFF, 0x8000, 0xFFFF):
        for slot in (1, 0xB, 0xC):
            for side in (0, 1):
                cases.append(B(players={(side, slot): 9}, rows8={9 * 8 + 6: 0xD}, w={0xD146 + 0x28 * side + 2 * slot: rating}, rets={'B52C': [1], '0DAE': [0x55]}))
    for byte in (0, 1, 0x7F, 0x80, 0xFD, 0xFE, 0xFF):
        for reply in (0, 1, 0x100, 0x1FF, 0xFFFD):
            cases.append(B(players={(0, 1): 9}, rows8={9 * 8 + 6: 0xD}, rows15={9 * 15 + 6: byte}, rets={'B52C': [1], '0DAE': [reply]}))
    cases.append(B(players={(0, 0x15): 9, (1, 0x15): 8}, rows8={9 * 8 + 6: 0xD}, rets={'B52C': [1]}))      # the slot after the last is not read
    for who in (1, 0x1FF):
        cases.append(B(players={(0, 20): who, (1, 1): who}, rows8={who * 8 + 6: 0xD}, b={0xD197 + 20: 0x66, 0xD197 + 0x14 + 1: 0x77}, rets={'B52C': [0]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, clubs, rows8, rows15, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, clubs, rows8, rows15, rets)
        got = model.rule(regions, clubs, rows8, rows15, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, clubs, rows8, rows15, rets in NAMED:
        out = machine(name, args, regions, clubs, rows8, rows15, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'rows15': digest(out['rows15']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T374', 'what': 'the effects of the routine 0AB9:B570 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T374 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
