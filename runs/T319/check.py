#!/usr/bin/env python3
"""T319: the competitions' and squad's leaves `1B55:678A` (the clearing of a player's rows), `06E8:08A3` (the pairing of a cup's entrants) and `1B55:3C82` (the swap of club blocks): the listing they are run from, the data tables, the rule (`model.py`) and the routines' machine code.

    python3 runs/T319/check.py --check       the listing (digests of the routines and the library's, every instruction of the three), the tables, the rule against the machine code on the named calls, on seeded
                                             random data segments, rows and scripts and on the boundary calls (the calls to the stubs, the data segment, both row tables)
    python3 runs/T319/check.py --record      write pairs-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't319_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'pairs-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '678A'): ('seg_1B55_10.asm', '35ba2880efaf7bc8d344dadef9198a5536be5a42143fc0d7a9bd0e7c839b1e4d', 22),
    ('06E8', '08A3'): ('seg_06E8_01.asm', '2b15bc62fffac5717d46d73bdec320eb71e99d3d555d2d86e6b05e10bd1b1e5e', 57),
    ('1B55', '3C82'): ('seg_1B55_06.asm', 'f5e450823835e284165b48ee8a16a557a705207d972029bc3e14e031a5cbe4b9', 42),
    ('24BC', '0222'): ('seg_24BC_01.asm', '96abfad49cd3c2385167b08625ba8989f0a7b7e52afc05caf7a48f8991b88041', 16),
    ('24BC', '0203'): ('seg_24BC_01.asm', '1dcdffc96c9558704fe1a9a668a38237d25b99bb6ebbceda6302bec7cd5063da', 16),
    ('232A', '076D'): ('seg_232A_01.asm', 'c7cfa4584855c8d10759682de208ec503e5b23f9d2e86b56460c3672b8af28d2', 8),
}
CITED = [   # (file, address, the listing's text): every instruction of the three routines
    ('seg_1B55_10.asm', '678A', 'push bp'),
    ('seg_1B55_10.asm', '678B', 'mov bp, sp'),
    ('seg_1B55_10.asm', '678D', 'mov ax, word ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6790', 'shl ax, 3'),
    ('seg_1B55_10.asm', '6793', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_10.asm', '6797', 'add di, ax'),
    ('seg_1B55_10.asm', '6799', 'push es'),
    ('seg_1B55_10.asm', '679A', 'push di'),
    ('seg_1B55_10.asm', '679B', 'push 8'),
    ('seg_1B55_10.asm', '679D', 'push 0'),
    ('seg_1B55_10.asm', '679F', 'call far 24BC:0222'),
    ('seg_1B55_10.asm', '67A4', 'imul ax, word ptr [bp + 6], 0xf'),
    ('seg_1B55_10.asm', '67A8', 'les di, ptr [0xd7be]'),
    ('seg_1B55_10.asm', '67AC', 'add di, ax'),
    ('seg_1B55_10.asm', '67AE', 'push es'),
    ('seg_1B55_10.asm', '67AF', 'push di'),
    ('seg_1B55_10.asm', '67B0', 'push 0xf'),
    ('seg_1B55_10.asm', '67B2', 'push 0'),
    ('seg_1B55_10.asm', '67B4', 'call far 24BC:0222'),
    ('seg_1B55_10.asm', '67B9', 'leave'),
    ('seg_1B55_10.asm', '67BA', 'retf 2'),
    ('seg_06E8_01.asm', '08A3', 'enter 6, 0'),
    ('seg_06E8_01.asm', '08A7', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '08AA', 'shr ax, 1'),
    ('seg_06E8_01.asm', '08AC', 'mov word ptr [bp - 6], ax'),
    ('seg_06E8_01.asm', '08AF', 'mov ax, 1'),
    ('seg_06E8_01.asm', '08B2', 'cmp ax, word ptr [bp - 6]'),
    ('seg_06E8_01.asm', '08B5', 'ja 0x922'),
    ('seg_06E8_01.asm', '08B7', 'mov word ptr [bp - 2], ax'),
    ('seg_06E8_01.asm', '08BA', 'jmp 0x8bf'),
    ('seg_06E8_01.asm', '08BC', 'inc word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '08BF', 'mov word ptr [bp - 4], 1'),
    ('seg_06E8_01.asm', '08C4', 'jmp 0x8c9'),
    ('seg_06E8_01.asm', '08C6', 'inc word ptr [bp - 4]'),
    ('seg_06E8_01.asm', '08C9', 'push word ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '08CC', 'call far 232A:076D'),
    ('seg_06E8_01.asm', '08D1', 'mov di, ax'),
    ('seg_06E8_01.asm', '08D3', 'add di, 0xd4fb'),
    ('seg_06E8_01.asm', '08D7', 'push ds'),
    ('seg_06E8_01.asm', '08D8', 'push di'),
    ('seg_06E8_01.asm', '08D9', 'mov di, word ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '08DC', 'add di, 0xd4fb'),
    ('seg_06E8_01.asm', '08E0', 'push ds'),
    ('seg_06E8_01.asm', '08E1', 'push di'),
    ('seg_06E8_01.asm', '08E2', 'push 1'),
    ('seg_06E8_01.asm', '08E4', 'call far 24BC:0203'),
    ('seg_06E8_01.asm', '08E9', 'dec word ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '08EC', 'cmp word ptr [bp - 4], 2'),
    ('seg_06E8_01.asm', '08F0', 'jne 0x8c6'),
    ('seg_06E8_01.asm', '08F2', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '08F5', 'inc ax'),
    ('seg_06E8_01.asm', '08F6', 'mov di, ax'),
    ('seg_06E8_01.asm', '08F8', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_06E8_01.asm', '08FC', 'push ax'),
    ('seg_06E8_01.asm', '08FD', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_06E8_01.asm', '0900', 'inc ax'),
    ('seg_06E8_01.asm', '0901', 'inc ax'),
    ('seg_06E8_01.asm', '0902', 'mov di, ax'),
    ('seg_06E8_01.asm', '0904', 'mov al, byte ptr [di - 0x2b05]'),
    ('seg_06E8_01.asm', '0908', 'push ax'),
    ('seg_06E8_01.asm', '0909', 'mov al, byte ptr [bp + 8]'),
    ('seg_06E8_01.asm', '090C', 'push ax'),
    ('seg_06E8_01.asm', '090D', 'mov al, byte ptr [bp + 6]'),
    ('seg_06E8_01.asm', '0910', 'push ax'),
    ('seg_06E8_01.asm', '0911', 'mov al, byte ptr [bp + 4]'),
    ('seg_06E8_01.asm', '0914', 'push ax'),
    ('seg_06E8_01.asm', '0915', 'call far 1B55:3B99'),
    ('seg_06E8_01.asm', '091A', 'mov ax, word ptr [bp - 2]'),
    ('seg_06E8_01.asm', '091D', 'cmp ax, word ptr [bp - 6]'),
    ('seg_06E8_01.asm', '0920', 'jne 0x8bc'),
    ('seg_06E8_01.asm', '0922', 'leave'),
    ('seg_06E8_01.asm', '0923', 'ret 8'),
    ('seg_1B55_06.asm', '3C82', 'enter 4, 0'),
    ('seg_1B55_06.asm', '3C86', 'push 3'),
    ('seg_1B55_06.asm', '3C88', 'call far 232A:076D'),
    ('seg_1B55_06.asm', '3C8D', 'mov word ptr [bp - 4], ax'),
    ('seg_1B55_06.asm', '3C90', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_06.asm', '3C95', 'jmp 0x3c9a'),
    ('seg_1B55_06.asm', '3C97', 'inc word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3C9A', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3C9D', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '3CA0', 'shl di, 1'),
    ('seg_1B55_06.asm', '3CA2', 'mov si, di'),
    ('seg_1B55_06.asm', '3CA4', 'shl di, 1'),
    ('seg_1B55_06.asm', '3CA6', 'add di, si'),
    ('seg_1B55_06.asm', '3CA8', 'add di, ax'),
    ('seg_1B55_06.asm', '3CAA', 'mov al, byte ptr [di + 0x1139]'),
    ('seg_1B55_06.asm', '3CAE', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3CB0', 'mov di, ax'),
    ('seg_1B55_06.asm', '3CB2', 'add di, 0xd7d5'),
    ('seg_1B55_06.asm', '3CB6', 'push ds'),
    ('seg_1B55_06.asm', '3CB7', 'push di'),
    ('seg_1B55_06.asm', '3CB8', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_06.asm', '3CBB', 'mov di, word ptr [bp - 4]'),
    ('seg_1B55_06.asm', '3CBE', 'shl di, 1'),
    ('seg_1B55_06.asm', '3CC0', 'mov si, di'),
    ('seg_1B55_06.asm', '3CC2', 'shl di, 1'),
    ('seg_1B55_06.asm', '3CC4', 'add di, si'),
    ('seg_1B55_06.asm', '3CC6', 'add di, ax'),
    ('seg_1B55_06.asm', '3CC8', 'mov al, byte ptr [di + 0x114b]'),
    ('seg_1B55_06.asm', '3CCC', 'xor ah, ah'),
    ('seg_1B55_06.asm', '3CCE', 'mov di, ax'),
    ('seg_1B55_06.asm', '3CD0', 'add di, 0xd7d5'),
    ('seg_1B55_06.asm', '3CD4', 'push ds'),
    ('seg_1B55_06.asm', '3CD5', 'push di'),
    ('seg_1B55_06.asm', '3CD6', 'push 8'),
    ('seg_1B55_06.asm', '3CD8', 'call far 24BC:0203'),
    ('seg_1B55_06.asm', '3CDD', 'cmp word ptr [bp - 2], 6'),
    ('seg_1B55_06.asm', '3CE1', 'jne 0x3c97'),
    ('seg_1B55_06.asm', '3CE3', 'leave'),
    ('seg_1B55_06.asm', '3CE4', 'ret'),
]
NAMES = list(ORACLE.ENTRIES)
ACT = 0xCCEF
FL = ORACLE.FRAME_LOW
FUZZ = [(1, 250), (2, 250), (3, 250), (4, 250)]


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



TABLES_SHA = '5c1a5e21279abae6e050c5bae393ef05564b8ebcbcc35cbf9a7d6c9486bcafc5'


def tables():
    return ORACLE.T256.data_bytes(0x1139, 0x1160)



def table_problems(raw=None, model=MODEL):
    """The two offset tables `3C82` reads (DS:1139 + 6 a + i, DS:114B + 6 a + i, a < 3, i 1 ... 6) against the data and the model's addresses."""
    raw = tables() if raw is None else raw
    problems = []
    if hashlib.sha256(raw).hexdigest() != TABLES_SHA:
        problems.append('the tables at DS:1139 ... changed')
    if model.SWAP_TABLES != (0x1139, 0x114B):
        problems.append('the model reads the tables elsewhere')
    return problems


# ---------------------------------------------------------------- the cases

BASE = []
VALUE_MASK = {}


def base():
    if not BASE:
        BASE.append(ORACLE.with_rows_pointer(ORACLE.initial_data()))
    return bytearray(BASE[0])


def put(buf, at, **fields):
    """Set fields of a record at `at` in a buffer: `b7=3` a byte at +7, `w4=300` a word at +4 (the key's hex digits are the offset)."""
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            buf[at + off] = v & 0xFF
        else:
            buf[at + off:at + off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return buf


def actor(ds, i, **fields):
    return put(ds, ACT + 25 * i, **fields)


def world(**fields):
    """A data segment: the teams of the match `DS:D6E4`, `D6E6`; other bytes by address (`D0C4=1`, the key is the whole address)."""
    ds = base()
    ds[0xD6E4:0xD6E8] = bytes([1, 0, 2, 0])
    for k, v in fields.items():
        ds[int(k, 16)] = v & 0xFF
    return ds


def rec(**fields):
    return bytes(put(bytearray(32), 0, **fields))


def team_bytes(rng=None, wanted=None):
    """The team records: 12 records of 62 bytes; the words of a record random (or the given words in the slots of team 1)."""
    raw = bytearray(ORACLE.TEAMS_SIZE)
    if rng is not None:
        for i in range(0, len(raw), 2):
            raw[i:i + 2] = rng.choice([0, 1, 5, 0x77, 0x1234, rng.randrange(65536)]).to_bytes(2, 'little')
    for i, w in enumerate(wanted or []):
        raw[2 * i:2 * i + 2] = w.to_bytes(2, 'little')
    return bytes(raw)


def random_map(rng, hot):
    pool = [0, 1, 2, 3, 5, 6, 7, 8, 9, 0x10, 0x40, 0x80, 0xFF, 0xCF, 0xEA, 0xEF, 0xFE]
    raw = bytearray(rng.choices(pool, k=ORACLE.MAP_SIZE))
    return raw


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    for a in list(range(0xD4F0, 0xD5F0)) + list(range(0xD7D0, 0xD8D0)):
        ds[a] = rng.randrange(256)
    rows = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS_SIZE))
    rows15 = bytearray(rng.randrange(256) for _ in range(ORACLE.ROWS15_SIZE))
    script = {'0D01': [rng.randrange(0, 40) for _ in range(rng.choice([0, 1, 3, 40]))]}
    if name == '678A':
        args = [rng.choice([0, 1, 2, 5, 40, 100, rng.randrange(0, 255)])]
    elif name == '08A3':
        n = rng.choice([0, 1, 2, 3, 4, 8, 16, 31, 32, rng.randrange(0, 40)])
        args = [n, rng.randrange(65536), rng.randrange(65536), rng.randrange(65536)]
        script['0D01'] = [rng.randrange(0, 60) for _ in range(rng.choice([0, 2, 40, 40]))]
    else:
        args = []
        script['0D01'] = [rng.choice([0, 1, 2])] + [0] * 3
    return name, args, bytes(32), ORACLE.with_rows_pointer(ds), bytes(rows), bytes(rows15), bytes(ORACLE.TEAMS_SIZE), bytes(ORACLE.TABLE2_SIZE), script


HELPERS = []


def machine(name, args, rec_, ds, rows, rows15, teams, table, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, rows15, teams, script, b'', b'', table)


def compare(name, args, rec_, ds, rows, rows15, teams, table, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs, the data segment, the two row tables, the stack."""
    want = machine(name, args, rec_, ds, rows, rows15, teams, table, script)
    try:
        calls, d2, r2, f2 = model.rule(name, args, ds, rows, rows15, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['rows'] != r2 or want['rows15'] != f2 or not want['balanced']:
        return (f'{name} {args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} rows {want["rows"] == r2} rows15 {want["rows15"] == f2} '
                f'stack {want["balanced"]}')
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


NAMED = []          # (claim, routine, args, record, data segment, rows, rows15, teams, table, script)


def named(claim, routine, args, ds=None, rows=None, rows15=None, script=None):
    NAMED.append((claim, routine, list(args), bytes(32), ORACLE.with_rows_pointer(base() if ds is None else ds), bytes([0xAA] * ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes([0xBB] * ORACLE.ROWS15_SIZE) if rows15 is None else rows15, bytes(ORACLE.TEAMS_SIZE), bytes(ORACLE.TABLE2_SIZE), script or {}))


def slots(values):
    ds = base()
    ds[0xD4FB + 1:0xD4FB + 1 + len(values)] = bytes(values)
    return ds


named('678A: the 8-byte row and the 15-byte row of the player are zeroed', '678A', [3])
named('678A: the player 0', '678A', [0])
named('08A3: four entrants: two picks of random(4), random(3), the pair is passed on; then random(2), random(1) for the second pair', '08A3', [4, 11, 22, 33], ds=slots([1, 2, 3, 4]), script={'0D01': [1, 2, 0, 1]})
named('08A3: an odd count leaves the first slot', '08A3', [3, 11, 22, 33], ds=slots([1, 2, 3]), script={'0D01': [1, 1]})
named('08A3: fewer than two: nothing', '08A3', [1, 11, 22, 33], ds=slots([1, 2, 3]))
named('3C82: the draw 0: six block swaps by the first table row', '3C82', [], script={'0D01': [0]})
named('3C82: the draw 2', '3C82', [], script={'0D01': [2]})


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(3000)]
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, rows15, teams, table, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, rows15, teams, table, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, rows15, teams, table, script in NAMED:
        want = machine(routine, args, record, ds, rows, rows15, teams, table, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'calls': want['calls'], 'data_changed': changed(ds, want['ds']), 'rows_changed': changed(rows, want['rows'][:len(rows)]),
                    'rows15_changed': changed(rows15, want['rows15'][:len(rows15)]), 'balanced': want['balanced']})
    return {'task': 'T319', 'what': 'the calls to the stubs and the bytes written by the routines 1B55:678A, 06E8:08A3 and 1B55:3C82 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: the routine now gives other bytes')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T319 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
