#!/usr/bin/env python3
"""T310: the match engine's tile restore and placement `1998:0A16`: the listing it is run from, the rule the finding states (`model.py`) and the routine's machine code.

    python3 runs/T310/check.py --check       the listing (digests of the routine and its callees, every instruction), the rule against the machine code on the named calls, on seeded random records,
                                             data segments and maps and on the boundary calls (the record, the data segment, both maps)
    python3 runs/T310/check.py --record      write tile-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't310_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'tile-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1998', '0A16'): ('seg_1998_02.asm', '9efa4e0e8334cb93314b5177ce55c68ba8848fddd1702a7ef0b6d04e167e4bb3', 117),
    ('1998', '0B3F'): ('seg_1998_02.asm', '375dc1fcf7edcea80ef0ab1ec0ebace085bf4894aab5cf90c1f02632b5e9f9c7', 23),
    ('26C9', '0A2A'): ('seg_26C9_02.asm', 'e2fc2452f3b42fb04c54050e0c8bf24ecd89c6d97a106b1d74aed2b612d53422', 27),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_1998_02.asm', '0A16', 'push bp'),
    ('seg_1998_02.asm', '0A17', 'mov bp, sp'),
    ('seg_1998_02.asm', '0A19', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0A1C', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1998_02.asm', '0A20', 'cmp ax, word ptr [0xd2e]'),
    ('seg_1998_02.asm', '0A24', 'je 0xa9a'),
    ('seg_1998_02.asm', '0A26', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1998_02.asm', '0A2A', 'cmp ax, word ptr es:[di]'),
    ('seg_1998_02.asm', '0A2D', 'je 0xa9a'),
    ('seg_1998_02.asm', '0A2F', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1998_02.asm', '0A33', 'cwde'),
    ('seg_1998_02.asm', '0A34', 'shl ax, 1'),
    ('seg_1998_02.asm', '0A36', 'mov dx, ax'),
    ('seg_1998_02.asm', '0A38', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '0A3C', 'cwde'),
    ('seg_1998_02.asm', '0A3D', 'imul ax, ax, 0xa0'),
    ('seg_1998_02.asm', '0A41', 'les di, ptr [0xd08a]'),
    ('seg_1998_02.asm', '0A45', 'add di, ax'),
    ('seg_1998_02.asm', '0A47', 'add di, dx'),
    ('seg_1998_02.asm', '0A49', 'mov al, byte ptr es:[di + 0x90e]'),
    ('seg_1998_02.asm', '0A4E', 'cmp al, 7'),
    ('seg_1998_02.asm', '0A50', 'je 0xa56'),
    ('seg_1998_02.asm', '0A52', 'cmp al, 9'),
    ('seg_1998_02.asm', '0A54', 'jne 0xa9a'),
    ('seg_1998_02.asm', '0A56', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0A59', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1998_02.asm', '0A5D', 'cwde'),
    ('seg_1998_02.asm', '0A5E', 'shl ax, 1'),
    ('seg_1998_02.asm', '0A60', 'mov dx, ax'),
    ('seg_1998_02.asm', '0A62', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '0A66', 'cwde'),
    ('seg_1998_02.asm', '0A67', 'imul ax, ax, 0xa0'),
    ('seg_1998_02.asm', '0A6B', 'les di, ptr [0xd092]'),
    ('seg_1998_02.asm', '0A6F', 'add di, ax'),
    ('seg_1998_02.asm', '0A71', 'add di, dx'),
    ('seg_1998_02.asm', '0A73', 'mov cx, word ptr es:[di + 0x90e]'),
    ('seg_1998_02.asm', '0A78', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0A7B', 'mov al, byte ptr es:[di + 3]'),
    ('seg_1998_02.asm', '0A7F', 'cwde'),
    ('seg_1998_02.asm', '0A80', 'shl ax, 1'),
    ('seg_1998_02.asm', '0A82', 'mov dx, ax'),
    ('seg_1998_02.asm', '0A84', 'mov al, byte ptr es:[di + 2]'),
    ('seg_1998_02.asm', '0A88', 'cwde'),
    ('seg_1998_02.asm', '0A89', 'imul ax, ax, 0xa0'),
    ('seg_1998_02.asm', '0A8D', 'les di, ptr [0xd08a]'),
    ('seg_1998_02.asm', '0A91', 'add di, ax'),
    ('seg_1998_02.asm', '0A93', 'add di, dx'),
    ('seg_1998_02.asm', '0A95', 'mov word ptr es:[di + 0x90e], cx'),
    ('seg_1998_02.asm', '0A9A', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0A9D', 'mov ax, word ptr es:[di]'),
    ('seg_1998_02.asm', '0AA0', 'mov word ptr es:[di + 2], ax'),
    ('seg_1998_02.asm', '0AA4', 'cmp byte ptr es:[di + 0xe], 0'),
    ('seg_1998_02.asm', '0AA9', 'je 0xab6'),
    ('seg_1998_02.asm', '0AAB', 'push es'),
    ('seg_1998_02.asm', '0AAC', 'push di'),
    ('seg_1998_02.asm', '0AAD', 'push cs'),
    ('seg_1998_02.asm', '0AAE', 'call 0xb3f'),
    ('seg_1998_02.asm', '0AB1', 'cmp ax, 2'),
    ('seg_1998_02.asm', '0AB4', 'ja 0xaba'),
    ('seg_1998_02.asm', '0AB6', 'mov al, 0'),
    ('seg_1998_02.asm', '0AB8', 'jmp 0xabc'),
    ('seg_1998_02.asm', '0ABA', 'mov al, 1'),
    ('seg_1998_02.asm', '0ABC', 'cwde'),
    ('seg_1998_02.asm', '0ABD', 'mov di, ax'),
    ('seg_1998_02.asm', '0ABF', 'mov al, byte ptr [di + 0xd70]'),
    ('seg_1998_02.asm', '0AC3', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0AC6', 'mov byte ptr es:[di + 4], al'),
    ('seg_1998_02.asm', '0ACA', 'mov ax, word ptr es:[di]'),
    ('seg_1998_02.asm', '0ACD', 'cmp ax, word ptr [0xd2e]'),
    ('seg_1998_02.asm', '0AD1', 'je 0xb3b'),
    ('seg_1998_02.asm', '0AD3', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_02.asm', '0AD7', 'cwde'),
    ('seg_1998_02.asm', '0AD8', 'shl ax, 1'),
    ('seg_1998_02.asm', '0ADA', 'mov dx, ax'),
    ('seg_1998_02.asm', '0ADC', 'mov al, byte ptr es:[di]'),
    ('seg_1998_02.asm', '0ADF', 'cwde'),
    ('seg_1998_02.asm', '0AE0', 'imul ax, ax, 0xa0'),
    ('seg_1998_02.asm', '0AE4', 'les di, ptr [0xd092]'),
    ('seg_1998_02.asm', '0AE8', 'add di, ax'),
    ('seg_1998_02.asm', '0AEA', 'add di, dx'),
    ('seg_1998_02.asm', '0AEC', 'mov cx, word ptr es:[di + 0x90e]'),
    ('seg_1998_02.asm', '0AF1', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0AF4', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_02.asm', '0AF8', 'cwde'),
    ('seg_1998_02.asm', '0AF9', 'shl ax, 1'),
    ('seg_1998_02.asm', '0AFB', 'mov dx, ax'),
    ('seg_1998_02.asm', '0AFD', 'mov al, byte ptr es:[di]'),
    ('seg_1998_02.asm', '0B00', 'cwde'),
    ('seg_1998_02.asm', '0B01', 'imul ax, ax, 0xa0'),
    ('seg_1998_02.asm', '0B05', 'les di, ptr [0xd08a]'),
    ('seg_1998_02.asm', '0B09', 'add di, ax'),
    ('seg_1998_02.asm', '0B0B', 'add di, dx'),
    ('seg_1998_02.asm', '0B0D', 'mov ax, word ptr es:[di + 0x90e]'),
    ('seg_1998_02.asm', '0B12', 'cmp ax, cx'),
    ('seg_1998_02.asm', '0B14', 'jne 0xb3b'),
    ('seg_1998_02.asm', '0B16', 'les di, ptr [bp + 6]'),
    ('seg_1998_02.asm', '0B19', 'mov cx, word ptr es:[di + 4]'),
    ('seg_1998_02.asm', '0B1D', 'mov al, byte ptr es:[di + 1]'),
    ('seg_1998_02.asm', '0B21', 'cwde'),
    ('seg_1998_02.asm', '0B22', 'shl ax, 1'),
    ('seg_1998_02.asm', '0B24', 'mov dx, ax'),
    ('seg_1998_02.asm', '0B26', 'mov al, byte ptr es:[di]'),
    ('seg_1998_02.asm', '0B29', 'cwde'),
    ('seg_1998_02.asm', '0B2A', 'imul ax, ax, 0xa0'),
    ('seg_1998_02.asm', '0B2E', 'les di, ptr [0xd08a]'),
    ('seg_1998_02.asm', '0B32', 'add di, ax'),
    ('seg_1998_02.asm', '0B34', 'add di, dx'),
    ('seg_1998_02.asm', '0B36', 'mov word ptr es:[di + 0x90e], cx'),
    ('seg_1998_02.asm', '0B3B', 'leave'),
    ('seg_1998_02.asm', '0B3C', 'retf 4'),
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


def table_problems(raw=None, model=MODEL):
    """No data table is read by the three routines (the rows and the globals are the match's own): nothing to pin."""
    return []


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
    name = name or '0A16'
    ds = base()
    ds[0xD2E:0xD30] = rng.choice([0x000B, 0x0000, 0x0101, 0x0102, rng.randrange(65536)]).to_bytes(2, 'little')
    ds[0xD70:0xD72] = rng.choice([bytes([7, 9]), bytes([7, 7]), bytes([1, 2]), rng.randbytes(2)])
    cells = [0, 1, 2, 3, 5, 6, 0xFF, 0xFE, 0x0B, 0x25, 0x24, 0xDB]
    record = bytearray(32)
    for k in range(32):
        record[k] = rng.choice([0, 1, 2, 3, 5, 0xFF, 0xFE, rng.randrange(256)])
    record[0], record[1], record[2], record[3] = rng.choice(cells), rng.choice(cells), rng.choice(cells), rng.choice(cells)
    if rng.random() < 0.15:
        record[2:4] = ds[0xD2E:0xD30]
    if rng.random() < 0.15:
        record[0:2] = ds[0xD2E:0xD30]
    if rng.random() < 0.15:
        record[2:4] = record[0:2]
    record[0xE] = rng.choice([0, 0, 1, 5])
    record[7:9], record[9:11], record[11:13] = rng.choice([(1, 0), (0, 0), (0xFFFF, 1), (2, 5)])[0].to_bytes(2, 'little'), rng.choice([0, 1, 2, 3]).to_bytes(2, 'little'), rng.choice([0, 1, 2, 3, 5, 0x100]).to_bytes(2, 'little')
    map_a, map_b = random_map(rng, True), random_map(rng, False)
    for who in (map_a, map_b):                                                                  # the cells the record points at: the tiles that are given back or equal
        for row, col in ((s8(record[2]), s8(record[3])), (s8(record[0]), s8(record[1]))):
            at = (row * 0xA0 + col * 2 + 0x90E) & 0xFFFF
            if rng.random() < 0.5:
                who[at], who[at + 1] = rng.choice([7, 9, 0, 8, 5]), rng.choice([0, 1, 0xEA])
    for row, col in ((s8(record[2]), s8(record[3])), (s8(record[0]), s8(record[1]))):          # equal tiles in both maps half of the time
        at = (row * 0xA0 + col * 2 + 0x90E) & 0xFFFF
        if rng.random() < 0.5:
            map_b[at:at + 2] = map_a[at:at + 2]
    return name, [], bytes(record), ORACLE.with_rows_pointer(ds), bytes(map_a), bytes(map_b)


def s8(v):
    v &= 0xFF
    return v - 256 if v >= 128 else v


HELPERS = []


def machine(name, args, rec_, ds, map_a, map_b):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, b'', b'', b'', {}, map_a, map_b, b'')


def compare(name, args, rec_, ds, map_a, map_b, model=MODEL):
    """The problem the rule has on a call, or None: the record, the data segment, both maps, the stack."""
    want = machine(name, args, rec_, ds, map_a, map_b)
    try:
        value, calls, r2, d2, a2, b2 = model.rule(name, args, rec_, ds, map_a, map_b)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['rec'][:32] != r2.ljust(32, b'\0')[:32] or want['ds'] != d2 or want['map_a'] != a2 or want['map_b'] != b2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} record {rec_[:16].hex()}: record {want["rec"][:32] == r2.ljust(32, bytes(1))[:32]} data segment differs at {changed} maps {want["map_a"] == a2} {want["map_b"] == b2} '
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


NAMED = []          # (claim, routine, args, record, data segment, map a, map b)


def named(claim, record, ds=None, map_a=None, map_b=None):
    NAMED.append((claim, '0A16', [], record, base() if ds is None else ds, bytes(ORACLE.MAP_SIZE) if map_a is None else map_a, bytes(ORACLE.MAP_SIZE) if map_b is None else map_b))


def cells(**at):
    """A map of 64 KiB with the words given as `r<row>c<col>=word` (`m` for a minus)."""
    raw = bytearray(ORACLE.MAP_SIZE)
    for key, word in at.items():
        row, col = key[1:].split('c')
        row, col = int(row.replace('m', '-')), int(col.replace('m', '-'))
        spot = (row * 0xA0 + col * 2 + 0x90E) & 0xFFFF
        raw[spot:spot + 2] = word.to_bytes(2, 'little')
    return bytes(raw)


def rec(**fields):
    raw = bytearray(32)
    for k, v in fields.items():
        off = int(k[1:], 16)
        if k[0] == 'b':
            raw[off] = v & 0xFF
        else:
            raw[off:off + 2] = (v & 0xFFFF).to_bytes(2, 'little')
    return bytes(raw)


named('0A16: an old cell holding the tile 7 is given back from the second map; the new cell takes the record\'s tile', rec(b0=3, b1=2, b2=1, b3=1, b4=0), map_a=cells(r1c1=0x1107, r3c2=0x00AA), map_b=cells(r1c1=0x1234, r3c2=0x00AA))
named('0A16: an old cell holding another tile is left', rec(b0=3, b1=2, b2=1, b3=1), map_a=cells(r1c1=0x1108, r3c2=0x00AA), map_b=cells(r1c1=0x1234, r3c2=0x00AA))
named('0A16: the old cell is the no-position word: nothing is given back; the new cell is the no-position word: nothing is placed', rec(w0=0x000B, w2=0x000B))
named('0A16: a record that did not move gives nothing back', rec(w0=0x0305, w2=0x0305), map_a=cells(r5c3=0x1107), map_b=cells(r5c3=0x1234))
named('0A16: the distance byte set and the weighted distance above 2: the second kind', rec(b0=3, b1=2, b2=1, b3=1, bE=1, w7=3, w9=0, wB=1), map_a=cells(r3c2=0x00AA), map_b=cells(r3c2=0x00AA))
named('0A16: the distance byte set and the distance 2: the first kind', rec(b0=3, b1=2, b2=1, b3=1, bE=1, w7=1, w9=1, wB=1), map_a=cells(r3c2=0x00AA), map_b=cells(r3c2=0x00AA))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(4000)]
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, map_a, map_b in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, map_a, map_b, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, map_a, map_b in NAMED:
        want = machine(routine, args, record, ds, map_a, map_b)
        out.append({'claim': claim, 'routine': routine, 'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'map_a_changed': changed(map_a, want['map_a']),
                    'map_b_changed': changed(map_b, want['map_b']), 'balanced': want['balanced']})
    return {'task': 'T310', 'what': 'the bytes written by the routine 1998:0A16 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: the routine now writes different bytes')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T310 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
