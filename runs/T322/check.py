#!/usr/bin/env python3
"""T322: the cup tail `0AB9:E87A` and the week step `1B55:73D5`: the listing they are run from, the rule against
the record.

    python3 runs/T322/check.py --check       the listing (digests of the routines, every instruction of `E87A` and `73D5`, the `ret` of the stubbed callees), the machine code on the named calls and on
                                             seeded random states (the data windows, the rows, the calls to the routines outside the batch, the stack), the record
    python3 runs/T322/check.py --record      write record-r0002.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't322_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0002.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'E87A'): ('seg_0AB9_22.asm', 'bf0af55c0079cf9e18ff55e60bfa833254a369807bec825eda42f5df9da7c482', 48),
    ('1B55', '73D5'): ('seg_1B55_11.asm', '1856b81b8a04e4acfa94a072dec7e7811d309151d3b251519deb418524905c4c', 50),
}
CITED = [   # (file, address, the listing's text): every instruction of `E87A` and `73D5`, and the `ret` of the stubbed `72D6`
    ('seg_0AB9_22.asm', 'E87A', 'enter 8, 0'),
    ('seg_0AB9_22.asm', 'E87E', 'mov ax, word ptr [0xd686]'),
    ('seg_0AB9_22.asm', 'E881', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_22.asm', 'E884', 'mov ax, 1'),
    ('seg_0AB9_22.asm', 'E887', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_22.asm', 'E88A', 'ja 0xe8ef'),
    ('seg_0AB9_22.asm', 'E88C', 'mov word ptr [bp - 2], ax'),
    ('seg_0AB9_22.asm', 'E88F', 'jmp 0xe894'),
    ('seg_0AB9_22.asm', 'E891', 'inc word ptr [bp - 2]'),
    ('seg_0AB9_22.asm', 'E894', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_22.asm', 'E897', 'mov ax, word ptr ss:[di + 6]'),
    ('seg_0AB9_22.asm', 'E89B', 'mov si, ax'),
    ('seg_0AB9_22.asm', 'E89D', 'shl ax, 1'),
    ('seg_0AB9_22.asm', 'E89F', 'add ax, si'),
    ('seg_0AB9_22.asm', 'E8A1', 'mov dx, ax'),
    ('seg_0AB9_22.asm', 'E8A3', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_22.asm', 'E8A6', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_0AB9_22.asm', 'E8AA', 'xor ah, ah'),
    ('seg_0AB9_22.asm', 'E8AC', 'imul ax, ax, 0xae'),
    ('seg_0AB9_22.asm', 'E8B0', 'les di, ptr [0xd7ca]'),
    ('seg_0AB9_22.asm', 'E8B4', 'add di, ax'),
    ('seg_0AB9_22.asm', 'E8B6', 'add di, dx'),
    ('seg_0AB9_22.asm', 'E8B8', 'add di, 0xff4f'),
    ('seg_0AB9_22.asm', 'E8BC', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_22.asm', 'E8BF', 'cwde'),
    ('seg_0AB9_22.asm', 'E8C0', 'mov di, ax'),
    ('seg_0AB9_22.asm', 'E8C2', 'mov al, byte ptr [di + 0xd0c]'),
    ('seg_0AB9_22.asm', 'E8C6', 'xor ah, ah'),
    ('seg_0AB9_22.asm', 'E8C8', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_22.asm', 'E8CB', 'cmp ax, word ptr ss:[di + 6]'),
    ('seg_0AB9_22.asm', 'E8CF', 'jne 0xe8e7'),
    ('seg_0AB9_22.asm', 'E8D1', 'mov di, word ptr [bp - 2]'),
    ('seg_0AB9_22.asm', 'E8D4', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_0AB9_22.asm', 'E8D8', 'xor ah, ah'),
    ('seg_0AB9_22.asm', 'E8DA', 'push ax'),
    ('seg_0AB9_22.asm', 'E8DB', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_22.asm', 'E8DE', 'push word ptr ss:[di + 6]'),
    ('seg_0AB9_22.asm', 'E8E2', 'call far 1B55:73D5'),
    ('seg_0AB9_22.asm', 'E8E7', 'mov ax, word ptr [bp - 2]'),
    ('seg_0AB9_22.asm', 'E8EA', 'cmp ax, word ptr [bp - 4]'),
    ('seg_0AB9_22.asm', 'E8ED', 'jne 0xe891'),
    ('seg_0AB9_22.asm', 'E8EF', 'leave'),
    ('seg_0AB9_22.asm', 'E8F0', 'ret 2'),
    ('seg_1B55_11.asm', '73D5', 'enter 4, 0'),
    ('seg_1B55_11.asm', '73D9', 'les di, ptr [0xd7d2]'),
    ('seg_1B55_11.asm', '73DD', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_11.asm', '73E0', 'cmp al, 0x25'),
    ('seg_1B55_11.asm', '73E2', 'jne 0x73f0'),
    ('seg_1B55_11.asm', '73E4', 'push 3'),
    ('seg_1B55_11.asm', '73E6', 'push 8'),
    ('seg_1B55_11.asm', '73E8', 'push 2'),
    ('seg_1B55_11.asm', '73EA', 'push bp'),
    ('seg_1B55_11.asm', '73EB', 'call 0x72d6'),
    ('seg_1B55_11.asm', '73EE', 'jmp 0x742e'),
    ('seg_1B55_11.asm', '73F0', 'cmp al, 0x33'),
    ('seg_1B55_11.asm', '73F2', 'jne 0x7400'),
    ('seg_1B55_11.asm', '73F4', 'push 4'),
    ('seg_1B55_11.asm', '73F6', 'push 7'),
    ('seg_1B55_11.asm', '73F8', 'push 2'),
    ('seg_1B55_11.asm', '73FA', 'push bp'),
    ('seg_1B55_11.asm', '73FB', 'call 0x72d6'),
    ('seg_1B55_11.asm', '73FE', 'jmp 0x742e'),
    ('seg_1B55_11.asm', '7400', 'cmp al, 0x30'),
    ('seg_1B55_11.asm', '7402', 'jne 0x7410'),
    ('seg_1B55_11.asm', '7404', 'push 7'),
    ('seg_1B55_11.asm', '7406', 'push 7'),
    ('seg_1B55_11.asm', '7408', 'push 4'),
    ('seg_1B55_11.asm', '740A', 'push bp'),
    ('seg_1B55_11.asm', '740B', 'call 0x72d6'),
    ('seg_1B55_11.asm', '740E', 'jmp 0x742e'),
    ('seg_1B55_11.asm', '7410', 'cmp al, 0x35'),
    ('seg_1B55_11.asm', '7412', 'jne 0x7420'),
    ('seg_1B55_11.asm', '7414', 'push 8'),
    ('seg_1B55_11.asm', '7416', 'push 8'),
    ('seg_1B55_11.asm', '7418', 'push 4'),
    ('seg_1B55_11.asm', '741A', 'push bp'),
    ('seg_1B55_11.asm', '741B', 'call 0x72d6'),
    ('seg_1B55_11.asm', '741E', 'jmp 0x742e'),
    ('seg_1B55_11.asm', '7420', 'cmp al, 0x39'),
    ('seg_1B55_11.asm', '7422', 'jne 0x742e'),
    ('seg_1B55_11.asm', '7424', 'push 6'),
    ('seg_1B55_11.asm', '7426', 'push 6'),
    ('seg_1B55_11.asm', '7428', 'push 6'),
    ('seg_1B55_11.asm', '742A', 'push bp'),
    ('seg_1B55_11.asm', '742B', 'call 0x72d6'),
    ('seg_1B55_11.asm', '742E', 'leave'),
    ('seg_1B55_11.asm', '742F', 'retf 4'),
    ('seg_1B55_11.asm', '73D2', 'ret 8'),
]
FUZZ = [(1, 150), (2, 150), (3, 150)]
NAMES = list(ORACLE.ENTRIES)
DS = ORACLE.DS_SEG
PARENT = ORACLE.PARENT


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
    """(routine, args, regions, table, bank, rets, week)."""
    name = rng.choice(NAMES + ['E87A'])
    regions = {lo: bytearray(ORACLE.REGIONS[lo]) for lo in ORACLE.REGIONS}

    def put(a, v, n=1):
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                for k in range(n):
                    raw[a - lo + k] = (v >> (8 * k)) & 0xFF
    week = rng.choice([1, 2, 3, 5, 7, 0x14, 0x25, 0x30, 0x33, 0x35, 0x39, rng.randrange(1, 0x40)])
    put(0xD686, rng.choice([0, 1, 2, 5, 12, rng.randrange(0, 20)]), 2)
    for i in range(1, 0x30):
        put(0xD4FB + i, rng.randrange(1, 6))
    for k in range(0x310):
        regions[0x0A80][k] = rng.choice([0, 0, 1, 2, 5, 0x25, week, week, rng.randrange(256)])
    table = bytes(rng.choice([0, 1, 2, 0xFF, 0x80, 0x7F, rng.randrange(256)]) for _ in range(ORACLE.TABLE_SIZE))
    bank = bytes([rng.choice([0x25, 0x33, 0x30, 0x35, 0x39, 0, 1, 0xFF, 0x24, 0x26])] + [0] * 15)
    args = [PARENT] if name == 'E87A' else [rng.randrange(256), week]
    return name, args, {lo: bytes(raw) for lo, raw in regions.items()}, table, bank, {}, week


SCENE = []


def machine(name, args, regions, table, bank, rets, week):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, table, bank, rets, week)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['calls'] != got['calls'] or not want['balanced']


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the calls to `72D6` with their words, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for name, args, regions, table, bank, rets, week in cases:
        want = machine(name, args, regions, table, bank, rets, week)
        try:
            got = model.rule(name, args, regions, table, bank, rets, week)
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name, model):
            problems.append(f'{name} {args}: the routine made {want.get("calls", want)}, the rule {got.get("calls", got)}')
            if len(problems) >= 5:
                break                      # a rule that fails five calls is found
    return problems


NO = {}
BANK = bytes([0x25] + [0] * 15)


def W(b=None, w=None):
    """The data windows: the cup list `n` clubs long (D686) with the clubs 1 ... n, and the given bytes / words."""
    return state({**{0xD4FB + i: i for i in range(1, 8)}, **(b or {})}, {**{0xD686: 3}, **(w or {})})


def N(claim, name='E87A', args=None, regions=None, table=None, bank=BANK, week=5):
    return (claim, name, [PARENT] if args is None and name == 'E87A' else ([1, week] if args is None else list(args)), W() if regions is None else regions,
            bytes(ORACLE.TABLE_SIZE) if table is None else table, bank, NO, week)


def T(week, entries):
    """The table: the byte of the row (club, week) is the given kind: {club: kind}."""
    raw = bytearray(ORACLE.TABLE_SIZE)
    for club, kind in entries.items():
        raw[0xAE * club + 3 * week - 0xB1] = kind
    return bytes(raw)


def K(kind, week):
    """The data window with DS:0D0C + the (signed) kind holding `week`."""
    return {0x0D0C + ((kind + 128) % 256 - 128): week}


NAMED = [   # (claim, routine, args, regions, table, bank, rets, week)
    N('E87A: a list of 0 clubs calls nothing (the loop is not entered)', regions=W(w={0xD686: 0}), table=T(5, {1: 1}) ),
    N('E87A: club 2 of 3 whose row byte names a kind of this week calls 73D5 once (the bank 0x25: 72D6(3, 8, 2, frame))', regions=W(b=K(1, 5)), table=T(5, {2: 1})),
    N('E87A: no club whose kind is of this week: no call', regions=W(b=K(1, 6)), table=T(5, {1: 1, 2: 1, 3: 1})),
    N('E87A: every club of the list is looked at (3 clubs, all of the week: three calls)', regions=W(b=K(1, 5)), table=T(5, {1: 1, 2: 1, 3: 1})),
    N('E87A: the kind byte is signed: 0xFF reads DS:0D0B, 0x80 reads DS:0C8C', regions=W(b={**K(0xFF, 5), **K(0x80, 5)}), table=T(5, {1: 0xFF, 2: 0x80, 3: 0x7F})),
    N('E87A: the row of the club and the week: 0xAE per club, 3 per week (club 3, week 7)', regions=W(b=K(2, 7)), table=T(7, {3: 2}), week=7),
    N('E87A: the week compared is a byte (a table byte of the week 5 is not the week 0x105)', regions=W(b=K(1, 5)), table=T(0x105 & 0x3F, {1: 1}), week=0x105),
    N('73D5: the bank 0x25 settles the kind-3 final: 72D6(3, 8, 2, frame)', '73D5', bank=bytes([0x25] + [0] * 15)),
    N('73D5: the bank 0x33: 72D6(4, 7, 2, frame)', '73D5', bank=bytes([0x33] + [0] * 15)),
    N('73D5: the bank 0x30: 72D6(7, 7, 4, frame)', '73D5', bank=bytes([0x30] + [0] * 15)),
    N('73D5: the bank 0x35: 72D6(8, 8, 4, frame)', '73D5', bank=bytes([0x35] + [0] * 15)),
    N('73D5: the bank 0x39: 72D6(6, 6, 6, frame)', '73D5', bank=bytes([0x39] + [0] * 15)),
    N('73D5: any other bank byte (0x24, 0x26, 0) calls nothing', '73D5', bank=bytes([0x26] + [0] * 15)),
]


def B(name='E87A', args=None, regions=None, table=None, bank=BANK, week=5):
    return N('b', name, args, regions, table, bank, week)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for n in (0, 1, 2, 3, 7):
        for week in (1, 5, 0x25, 0x39):
            cases.append(B(regions=W(b=K(1, week), w={0xD686: n}), table=T(week, {1: 1, 2: 1, 3: 1, 4: 1, 5: 1, 6: 1, 7: 1}), week=week))
    for n in (0xFF, 0x100, 0x101, 0x13F):
        cases.append(B(regions=W(b={**K(1, 5), **{0xD4FB + i: 1 + i % 5 for i in range(1, 0x140)}}, w={0xD686: n}), table=T(5, {1: 1, 2: 1, 3: 1, 4: 1, 5: 1})))
    for kind in (0, 1, 0x7F, 0x80, 0xFE, 0xFF):
        for equal in (4, 5, 6):
            cases.append(B(regions=W(b=K(kind, equal)), table=T(5, {1: kind, 2: kind, 3: kind})))
    for bank0 in (0x24, 0x25, 0x26, 0x2F, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x38, 0x39, 0x3A, 0, 0xFF):
        cases.append(B('73D5', bank=bytes([bank0] + [0] * 15)))
        cases.append(B(regions=W(b=K(1, 5)), table=T(5, {1: 1}), bank=bytes([bank0] + [0] * 15)))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    for claim, name, args, regions, table, bank, rets, week in (NAMED if named is None else named):
        want = machine(name, args, regions, table, bank, rets, week)
        got = model.rule(name, args, regions, table, bank, rets, week)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, table, bank, rets, week in NAMED:
        out = machine(name, args, regions, table, bank, rets, week)
        cases.append({'claim': claim, 'routine': name, 'args': args, 'week': week, 'calls': [list(c) for c in out['calls']], 'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()},
                      'balanced': out['balanced']})
    return {'task': 'T322', 'what': 'the effects of the routines 0AB9:E87A and 1B55:73D5 run as machine code from the listing bytes (the calls to the stubbed 72D6 with the words it pops, digests of the data windows after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]}, the routine gives {new["calls"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T322 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
