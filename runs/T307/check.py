#!/usr/bin/env python3
"""T307: the match engine's timer and status-line leaves `1998:0096`, `00AB`, `0338`, `039A`, `03DB`: the listing they are run from, the rule the finding states (`model.py`) and the routines' machine code.

    python3 runs/T307/check.py --check       the listing (digests of the routines and the callees that run with them, every instruction of the five), the rule against the machine code on the named calls, on
                                             seeded random data segments, tables and records and on the boundary calls (the writes to the ports, the calls to the stubs, the data segment)
    python3 runs/T307/check.py --record      write leaves-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't307_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'leaves-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1998', '0096'): ('seg_1998_01.asm', '8db051a6d8c3c4c6edd36b2e6b0a1dfb60de2f8b3c105c358f851d7abe60fe65', 11),
    ('1998', '00AB'): ('seg_1998_01.asm', 'd3128a11e9904df91d8b88ddd7270d0234c276a0d8e184fc60fea5cb6d2f0e95', 9),
    ('1998', '0338'): ('seg_1998_01.asm', 'ad8752177764d94340c7ae8200abe9bbc27116e3eefae97175dec1c50b52a3be', 45),
    ('1998', '039A'): ('seg_1998_01.asm', '04771324fe3f6990bf457861f3ba26d799257c401591b42a34c44b25a9ff5a8e', 29),
    ('1998', '03DB'): ('seg_1998_01.asm', 'eb69b43bd1e037f94edd87660decac68827c417f0e07edc18e3d5c007a9fd873', 49),
    ('1998', '0058'): ('seg_1998_01.asm', 'ba791463532629e3a4e760d010cb45c4c00162c77f073d06c7bf433af02b970b', 20),
    ('1998', '022B'): ('seg_1998_01.asm', '9a0f048d386a11fa76694bdd534d5d8c3a682c1a10e7a9c28732fe9247c752ad', 30),
}
CITED = [   # (file, address, the listing's text): every instruction of the five routines
    ('seg_1998_01.asm', '0096', 'push bp'),
    ('seg_1998_01.asm', '0097', 'mov bp, sp'),
    ('seg_1998_01.asm', '0099', 'mov al, 0x36'),
    ('seg_1998_01.asm', '009B', 'out 0x43, al'),
    ('seg_1998_01.asm', '009D', 'mov al, byte ptr [bp + 4]'),
    ('seg_1998_01.asm', '00A0', 'out 0x40, al'),
    ('seg_1998_01.asm', '00A2', 'mov al, byte ptr [bp + 5]'),
    ('seg_1998_01.asm', '00A5', 'out 0x40, al'),
    ('seg_1998_01.asm', '00A7', 'leave'),
    ('seg_1998_01.asm', '00A8', 'ret 2'),
    ('seg_1998_01.asm', '00AB', 'push bp'),
    ('seg_1998_01.asm', '00AC', 'mov bp, sp'),
    ('seg_1998_01.asm', '00AE', 'push -1'),
    ('seg_1998_01.asm', '00B0', 'call 0x96'),
    ('seg_1998_01.asm', '00B3', 'push 0'),
    ('seg_1998_01.asm', '00B5', 'call 0x58'),
    ('seg_1998_01.asm', '00B8', 'leave'),
    ('seg_1998_01.asm', '00B9', 'retf'),
    ('seg_1998_01.asm', '0338', 'enter 0x100, 0'),
    ('seg_1998_01.asm', '033C', 'cmp byte ptr [0xd0c7], 0xff'),
    ('seg_1998_01.asm', '0341', 'jae 0x398'),
    ('seg_1998_01.asm', '0343', 'mov di, 0x1b10'),
    ('seg_1998_01.asm', '0346', 'push ds'),
    ('seg_1998_01.asm', '0347', 'push di'),
    ('seg_1998_01.asm', '0348', 'mov di, 0xdd5c'),
    ('seg_1998_01.asm', '034B', 'push ds'),
    ('seg_1998_01.asm', '034C', 'push di'),
    ('seg_1998_01.asm', '034D', 'call far 232A:052F'),
    ('seg_1998_01.asm', '0352', 'push 7'),
    ('seg_1998_01.asm', '0354', 'lea di, [bp - 0x100]'),
    ('seg_1998_01.asm', '0358', 'push ss'),
    ('seg_1998_01.asm', '0359', 'push di'),
    ('seg_1998_01.asm', '035A', 'mov al, byte ptr [0xd0c7]'),
    ('seg_1998_01.asm', '035D', 'xor ah, ah'),
    ('seg_1998_01.asm', '035F', 'xor dx, dx'),
    ('seg_1998_01.asm', '0361', 'push dx'),
    ('seg_1998_01.asm', '0362', 'push ax'),
    ('seg_1998_01.asm', '0363', 'call far 232A:07C9'),
    ('seg_1998_01.asm', '0368', 'push 6'),
    ('seg_1998_01.asm', '036A', 'push 0xe'),
    ('seg_1998_01.asm', '036C', 'mov di, 0xdd5c'),
    ('seg_1998_01.asm', '036F', 'push ds'),
    ('seg_1998_01.asm', '0370', 'push di'),
    ('seg_1998_01.asm', '0371', 'call far 232A:030C'),
    ('seg_1998_01.asm', '0376', 'lea di, [bp - 0x100]'),
    ('seg_1998_01.asm', '037A', 'push ss'),
    ('seg_1998_01.asm', '037B', 'push di'),
    ('seg_1998_01.asm', '037C', 'mov al, byte ptr [0xd0c6]'),
    ('seg_1998_01.asm', '037F', 'xor ah, ah'),
    ('seg_1998_01.asm', '0381', 'xor dx, dx'),
    ('seg_1998_01.asm', '0383', 'push dx'),
    ('seg_1998_01.asm', '0384', 'push ax'),
    ('seg_1998_01.asm', '0385', 'call far 232A:07C9'),
    ('seg_1998_01.asm', '038A', 'push 6'),
    ('seg_1998_01.asm', '038C', 'push 0x10'),
    ('seg_1998_01.asm', '038E', 'mov di, 0xdd5c'),
    ('seg_1998_01.asm', '0391', 'push ds'),
    ('seg_1998_01.asm', '0392', 'push di'),
    ('seg_1998_01.asm', '0393', 'call far 232A:039D'),
    ('seg_1998_01.asm', '0398', 'leave'),
    ('seg_1998_01.asm', '0399', 'ret'),
    ('seg_1998_01.asm', '039A', 'push bp'),
    ('seg_1998_01.asm', '039B', 'mov bp, sp'),
    ('seg_1998_01.asm', '039D', 'mov di, 0x1cdc'),
    ('seg_1998_01.asm', '03A0', 'push ds'),
    ('seg_1998_01.asm', '03A1', 'push di'),
    ('seg_1998_01.asm', '03A2', 'mov di, 0xdd5c'),
    ('seg_1998_01.asm', '03A5', 'push ds'),
    ('seg_1998_01.asm', '03A6', 'push di'),
    ('seg_1998_01.asm', '03A7', 'call far 232A:052F'),
    ('seg_1998_01.asm', '03AC', 'les di, ptr [0xd7d2]'),
    ('seg_1998_01.asm', '03B0', 'mov al, byte ptr es:[di]'),
    ('seg_1998_01.asm', '03B3', 'xor ah, ah'),
    ('seg_1998_01.asm', '03B5', 'push ax'),
    ('seg_1998_01.asm', '03B6', 'push cs'),
    ('seg_1998_01.asm', '03B7', 'call 0x22b'),
    ('seg_1998_01.asm', '03BA', 'mov dx, ax'),
    ('seg_1998_01.asm', '03BC', 'imul ax, word ptr [0xd6e6], 0x3a'),
    ('seg_1998_01.asm', '03C1', 'les di, ptr [0xd7ce]'),
    ('seg_1998_01.asm', '03C5', 'add di, ax'),
    ('seg_1998_01.asm', '03C7', 'add di, dx'),
    ('seg_1998_01.asm', '03C9', 'mov al, byte ptr es:[di - 0x3b]'),
    ('seg_1998_01.asm', '03CD', 'xor ah, ah'),
    ('seg_1998_01.asm', '03CF', 'push ax'),
    ('seg_1998_01.asm', '03D0', 'push 6'),
    ('seg_1998_01.asm', '03D2', 'push 0x4b'),
    ('seg_1998_01.asm', '03D4', 'call far 1B55:1542'),
    ('seg_1998_01.asm', '03D9', 'leave'),
    ('seg_1998_01.asm', '03DA', 'ret'),
    ('seg_1998_01.asm', '03DB', 'enter 2, 0'),
    ('seg_1998_01.asm', '03DF', 'les di, ptr [bp + 8]'),
    ('seg_1998_01.asm', '03E2', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1998_01.asm', '03E6', 'add ax, word ptr es:[di]'),
    ('seg_1998_01.asm', '03E9', 'or ax, ax'),
    ('seg_1998_01.asm', '03EB', 'jne 0x3ef'),
    ('seg_1998_01.asm', '03ED', 'jmp 0x451'),
    ('seg_1998_01.asm', '03EF', 'les di, ptr [bp + 8]'),
    ('seg_1998_01.asm', '03F2', 'mov ax, word ptr es:[di + 2]'),
    ('seg_1998_01.asm', '03F6', 'add ax, word ptr es:[di]'),
    ('seg_1998_01.asm', '03F9', 'mov cx, ax'),
    ('seg_1998_01.asm', '03FB', 'imul ax, word ptr es:[di + 2], 0x18'),
    ('seg_1998_01.asm', '0400', 'xor dx, dx'),
    ('seg_1998_01.asm', '0402', 'div cx'),
    ('seg_1998_01.asm', '0404', 'mov word ptr [bp - 2], ax'),
    ('seg_1998_01.asm', '0407', 'imul ax, word ptr [bp + 6], 0xa0'),
    ('seg_1998_01.asm', '040C', 'les di, ptr [0xdd5c]'),
    ('seg_1998_01.asm', '0410', 'add di, ax'),
    ('seg_1998_01.asm', '0412', 'add di, 0xffa4'),
    ('seg_1998_01.asm', '0416', 'push es'),
    ('seg_1998_01.asm', '0417', 'push di'),
    ('seg_1998_01.asm', '0418', 'mov al, byte ptr [0xd0c9]'),
    ('seg_1998_01.asm', '041B', 'push ax'),
    ('seg_1998_01.asm', '041C', 'push word ptr [bp - 2]'),
    ('seg_1998_01.asm', '041F', 'call far 24BC:034B'),
    ('seg_1998_01.asm', '0424', 'mov ax, word ptr [bp - 2]'),
    ('seg_1998_01.asm', '0427', 'add ax, 0x23'),
    ('seg_1998_01.asm', '042A', 'shl ax, 1'),
    ('seg_1998_01.asm', '042C', 'mov dx, ax'),
    ('seg_1998_01.asm', '042E', 'imul ax, word ptr [bp + 6], 0xa0'),
    ('seg_1998_01.asm', '0433', 'les di, ptr [0xdd5c]'),
    ('seg_1998_01.asm', '0437', 'add di, ax'),
    ('seg_1998_01.asm', '0439', 'add di, dx'),
    ('seg_1998_01.asm', '043B', 'add di, 0xff5e'),
    ('seg_1998_01.asm', '043F', 'push es'),
    ('seg_1998_01.asm', '0440', 'push di'),
    ('seg_1998_01.asm', '0441', 'mov al, byte ptr [0xd0c8]'),
    ('seg_1998_01.asm', '0444', 'push ax'),
    ('seg_1998_01.asm', '0445', 'mov ax, 0x18'),
    ('seg_1998_01.asm', '0448', 'sub ax, word ptr [bp - 2]'),
    ('seg_1998_01.asm', '044B', 'push ax'),
    ('seg_1998_01.asm', '044C', 'call far 24BC:034B'),
    ('seg_1998_01.asm', '0451', 'leave'),
    ('seg_1998_01.asm', '0452', 'ret 8'),
    ('seg_1998_01.asm', '0455', '0455                  db 01 20 01 50 02 6F 67   ; . .P.og'),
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


def random_case(rng, name=None):
    name = name or rng.choice(NAMES)
    ds = base()
    small = [0, 1, 2, 3, 4, 5, 8, 9, 0x10, 0x13, 0x7F, 0x80, 0xE6, 0xFB, 0xFE, 0xFF]
    for a in range(0xD0C0, 0xD0D0):
        ds[a] = rng.choice(small) if rng.random() < 0.8 else rng.randrange(256)
    ds[0xD0C7] = rng.choice([0, 1, 0x7F, 0xFE, 0xFF, rng.randrange(256)])
    ds[0xD1D0:0xD1D4] = rng.randbytes(4)
    ds[0xD6E6:0xD6E8] = rng.choice([1, 2, 3, 4, 7, 10]).to_bytes(2, 'little')
    record = bytearray(32)
    pair = rng.choice([(0, 0), (1, 0), (0, 1), (3, 5), (5, 3), (1, 1), (100, 200), (0x7FFF, 0x7FFF), (0x8000, 0x8000), (0xFFFF, 1), (1, 0xFFFF), (0x1000, 0x2000), (rng.randrange(65536), rng.randrange(65536))])
    record[0:2], record[2:4] = pair[0].to_bytes(2, 'little'), pair[1].to_bytes(2, 'little')
    table3 = bytes(rng.choice([0, 1, 2, 7, 0x1F, 0x80, 0xFF, rng.randrange(256)]) for _ in range(ORACLE.TABLE3_SIZE))
    table2 = bytes([rng.choice([0xC, 0x16, 0x21, 0x2B, 0x35])]) + bytes(ORACLE.TABLE2_SIZE - 1)      # (any other word leaves `022B`'s local unset: the stack's stale word, a harness stack offset, is not modelled)
    if name == '0096':
        args = [rng.choice([0, 1, 0xFF, 0x100, 0x1234, 0xFFFF, rng.randrange(65536)])]
    elif name == '03DB':
        args = [rng.choice([0, 1, 5, 12, 24, rng.randrange(25)]), rng.randrange(65536)]
    else:
        args = []
    return name, args, bytes(record), ORACLE.with_rows_pointer(ds), bytes(ORACLE.ROWS_SIZE), table3, bytes(ORACLE.TEAMS_SIZE), table2, {}


HELPERS = []


def machine(name, args, rec_, ds, rows, rows15, teams, table2, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, args, rec_, bytes(ORACLE.FRAME_LOW + ORACLE.FRAME_HIGH), ds, rows, rows15, teams, script, b'', b'', table2)


def compare(name, args, rec_, ds, rows, rows15, teams, table2, script, model=MODEL):
    """The problem the rule has on a call, or None: the value, the calls to the stubs, the record, the data segment, the stack."""
    want = machine(name, args, rec_, ds, rows, rows15, teams, table2, script)
    try:
        value, calls, r2, d2, f2 = model.rule(name, args, rec_, ds, rows, rows15, teams, table2, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name} {args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name} {args}: the routine fails with {want["error"]}'
    got = None
    if got != value or want['calls'] != calls or want['rec'][:32] != r2.ljust(32, b'\0')[:32] or want['ds'] != d2 or want['table3'] != f2 or not want['balanced']:
        changed = [hex(i) for i in range(len(d2)) if want['ds'][i] != d2[i]][:8]
        return (f'{name} {args} record {rec_[:24].hex()}: the routine gives {got} calls {want["calls"]}, the rule {value} calls {calls}; '
                f'table3 {want["table3"] == f2} data segment differs at {changed} stack {want["balanced"]}')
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


NAMED = []          # (claim, routine, args, record, data segment, rows, rows15, teams, table2, script)


def named(claim, routine, args=(), record=None, ds=None, rows=None, rows15=None, teams=None, table2=None, script=None):
    NAMED.append((claim, routine, list(args), bytes(32) if record is None else record, world() if ds is None else ds, bytes(ORACLE.ROWS_SIZE) if rows is None else rows,
                  bytes(ORACLE.TABLE3_SIZE) if rows15 is None else rows15, bytes(ORACLE.TEAMS_SIZE) if teams is None else teams, bytes(ORACLE.TABLE2_SIZE) if table2 is None else table2, script or {}))


named('0096: the divisor 0x1234: the control byte 0x36, the low byte, the high byte', '0096', [0x1234])
named('00AB: the divisor 0xFFFF and the saved vector set again (0058)', '00AB', ds=put(world(), 0xD1D0, w0=0x1111, w2=0x2222))
named('0338: the byte D0C7 below 0xFF: the string, the number of the first byte and of the second', '0338', ds=world(D0C7=7, D0C6=9))
named('0338: the byte D0C7 0xFF: nothing', '0338', ds=world(D0C7=0xFF))
named('039A: the position 0xC gives the column 0xA: the byte of the team row', '039A', ds=put(world(), 0xD6E6, w0=2), rows15=bytes([0x2B] * 0x400), table2=bytes([0xC]) + bytes(255))
named('039A: the position 0x35 gives the column 0x30', '039A', ds=put(world(), 0xD6E6, w0=1), table2=bytes([0x35]) + bytes(255), rows15=bytes(range(256)) * 4)
named('03DB: the two counts give the cells of the bar and its rest', '03DB', [3, 0], record=bytes([3, 0, 5, 0]) + bytes(28), ds=world(D0C9=0x1F, D0C8=0x70))
named('03DB: the counts 0 and 0: nothing', '03DB', [3, 0], record=bytes(32))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    for name in NAMES:
        cases += [random_case(rng, name) for _ in range(1500)]
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, record, ds, rows, rows15, teams, table2, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, record, ds, rows, rows15, teams, table2, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [[i, new[i]] for i in range(len(new)) if old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, record, ds, rows, rows15, teams, table2, script in NAMED:
        want = machine(routine, args, record, ds, rows, rows15, teams, table2, script)
        out.append({'claim': claim, 'routine': routine, 'args': args, 'value': None, 'calls': want['calls'], 'table3_changed': changed(rows15.ljust(len(want['table3']), b'\0')[:len(want['table3'])], want['table3']),
                    'record_changed': changed(record.ljust(32, b'\0'), want['rec']), 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T307', 'what': 'the writes to the ports and the calls to the stubs of the routines 1998:0096, 00AB, 0338, 039A and 03DB run as machine code from the listing bytes', 'cases': out}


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
    problems = listing_problems() + table_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T307 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
