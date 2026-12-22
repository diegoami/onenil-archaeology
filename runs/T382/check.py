#!/usr/bin/env python3
"""T382: the release pay-off `0AB9:A0A4(list, index)` (the part of the routine that T210/F207 read statically is run here in full as machine code): the listing it is run from, the rule against the record.

    python3 runs/T382/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees), the record
    python3 runs/T382/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't382_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'A0A4'): ('seg_0AB9_16.asm', 'f8eafe30c89ebbdbb09eba23447bf0cd7bc54a664fb0fd24b674ab04b36e272c', 155),
}
CITED = [   # (file, address, the listing's text): every instruction of `A0A4` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_16.asm', 'A0A4', 'enter 0x20a, 0'),
    ('seg_0AB9_16.asm', 'A0A8', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A0AB', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A0AD', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A0B0', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A0B2', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_0AB9_16.asm', 'A0B7', 'les di, ptr [0xd7be]'),
    ('seg_0AB9_16.asm', 'A0BB', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A0BD', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_16.asm', 'A0C0', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_16.asm', 'A0C3', 'cmp byte ptr es:[di + 0xd], 3'),
    ('seg_0AB9_16.asm', 'A0C8', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A0CA', 'jne 0xa0cd'),
    ('seg_0AB9_16.asm', 'A0CC', 'inc ax'),
    ('seg_0AB9_16.asm', 'A0CD', 'push ax'),
    ('seg_0AB9_16.asm', 'A0CE', 'mov di, 0xa068'),
    ('seg_0AB9_16.asm', 'A0D1', 'push cs'),
    ('seg_0AB9_16.asm', 'A0D2', 'push di'),
    ('seg_0AB9_16.asm', 'A0D3', 'call far 232A:0098'),
    ('seg_0AB9_16.asm', 'A0D8', 'or al, al'),
    ('seg_0AB9_16.asm', 'A0DA', 'jne 0xa113'),
    ('seg_0AB9_16.asm', 'A0DC', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_16.asm', 'A0E0', 'push ss'),
    ('seg_0AB9_16.asm', 'A0E1', 'push di'),
    ('seg_0AB9_16.asm', 'A0E2', 'mov di, 0xa081'),
    ('seg_0AB9_16.asm', 'A0E5', 'push cs'),
    ('seg_0AB9_16.asm', 'A0E6', 'push di'),
    ('seg_0AB9_16.asm', 'A0E7', 'call far 26C9:0B53'),
    ('seg_0AB9_16.asm', 'A0EC', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_16.asm', 'A0F0', 'push ss'),
    ('seg_0AB9_16.asm', 'A0F1', 'push di'),
    ('seg_0AB9_16.asm', 'A0F2', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A0F5', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A0F7', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A0FA', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A0FC', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A100', 'call far 1B55:44DC'),
    ('seg_0AB9_16.asm', 'A105', 'call far 26C9:0BD2'),
    ('seg_0AB9_16.asm', 'A10A', 'call far 232A:06E5'),
    ('seg_0AB9_16.asm', 'A10F', 'or al, al'),
    ('seg_0AB9_16.asm', 'A111', 'jne 0xa116'),
    ('seg_0AB9_16.asm', 'A113', 'jmp 0xa238'),
    ('seg_0AB9_16.asm', 'A116', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_16.asm', 'A119', 'cmp byte ptr es:[di + 0xc], 0'),
    ('seg_0AB9_16.asm', 'A11E', 'ja 0xa123'),
    ('seg_0AB9_16.asm', 'A120', 'jmp 0xa1df'),
    ('seg_0AB9_16.asm', 'A123', 'mov al, byte ptr es:[di + 9]'),
    ('seg_0AB9_16.asm', 'A127', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A129', 'push ax'),
    ('seg_0AB9_16.asm', 'A12A', 'call far 1B55:483C'),
    ('seg_0AB9_16.asm', 'A12F', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_16.asm', 'A132', 'mov word ptr [bp - 2], dx'),
    ('seg_0AB9_16.asm', 'A135', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_16.asm', 'A138', 'mov al, byte ptr es:[di + 0xc]'),
    ('seg_0AB9_16.asm', 'A13C', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A13E', 'xor dx, dx'),
    ('seg_0AB9_16.asm', 'A140', 'mov cx, word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A143', 'mov bx, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A146', 'call far 26C9:0A2A'),
    ('seg_0AB9_16.asm', 'A14B', 'mov word ptr [bp - 4], ax'),
    ('seg_0AB9_16.asm', 'A14E', 'mov word ptr [bp - 2], dx'),
    ('seg_0AB9_16.asm', 'A151', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A154', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A156', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A159', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A15B', 'mov ax, word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A15F', 'shl ax, 3'),
    ('seg_0AB9_16.asm', 'A162', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_16.asm', 'A166', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A168', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_16.asm', 'A16B', 'cmp al, byte ptr [0xdcba]'),
    ('seg_0AB9_16.asm', 'A16F', 'mov al, 0'),
    ('seg_0AB9_16.asm', 'A171', 'je 0xa174'),
    ('seg_0AB9_16.asm', 'A173', 'inc ax'),
    ('seg_0AB9_16.asm', 'A174', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A176', 'inc ax'),
    ('seg_0AB9_16.asm', 'A177', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_16.asm', 'A17A', 'lea di, [bp - 0x20a]'),
    ('seg_0AB9_16.asm', 'A17E', 'push ss'),
    ('seg_0AB9_16.asm', 'A17F', 'push di'),
    ('seg_0AB9_16.asm', 'A180', 'mov di, 0xa08d'),
    ('seg_0AB9_16.asm', 'A183', 'push cs'),
    ('seg_0AB9_16.asm', 'A184', 'push di'),
    ('seg_0AB9_16.asm', 'A185', 'call far 26C9:0B53'),
    ('seg_0AB9_16.asm', 'A18A', 'lea di, [bp - 0x10a]'),
    ('seg_0AB9_16.asm', 'A18E', 'push ss'),
    ('seg_0AB9_16.asm', 'A18F', 'push di'),
    ('seg_0AB9_16.asm', 'A190', 'push word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A193', 'push word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A196', 'call far 232A:07C9'),
    ('seg_0AB9_16.asm', 'A19B', 'call far 26C9:0BD2'),
    ('seg_0AB9_16.asm', 'A1A0', 'mov di, 0xa09f'),
    ('seg_0AB9_16.asm', 'A1A3', 'push cs'),
    ('seg_0AB9_16.asm', 'A1A4', 'push di'),
    ('seg_0AB9_16.asm', 'A1A5', 'call far 26C9:0BD2'),
    ('seg_0AB9_16.asm', 'A1AA', 'call far 232A:06E5'),
    ('seg_0AB9_16.asm', 'A1AF', 'or al, al'),
    ('seg_0AB9_16.asm', 'A1B1', 'je 0xa1c5'),
    ('seg_0AB9_16.asm', 'A1B3', 'push word ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A1B6', 'push word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A1B9', 'push word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A1BC', 'call far 1B55:3875'),
    ('seg_0AB9_16.asm', 'A1C1', 'or al, al'),
    ('seg_0AB9_16.asm', 'A1C3', 'je 0xa1c7'),
    ('seg_0AB9_16.asm', 'A1C5', 'jmp 0xa238'),
    ('seg_0AB9_16.asm', 'A1C7', 'mov cx, word ptr [bp - 4]'),
    ('seg_0AB9_16.asm', 'A1CA', 'mov bx, word ptr [bp - 2]'),
    ('seg_0AB9_16.asm', 'A1CD', 'imul ax, word ptr [bp - 6], 0x5e'),
    ('seg_0AB9_16.asm', 'A1D1', 'les di, ptr [0xdcc4]'),
    ('seg_0AB9_16.asm', 'A1D5', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A1D7', 'add word ptr es:[di - 0x24], cx'),
    ('seg_0AB9_16.asm', 'A1DB', 'adc word ptr es:[di - 0x22], bx'),
    ('seg_0AB9_16.asm', 'A1DF', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A1E2', 'shl ax, 1'),
    ('seg_0AB9_16.asm', 'A1E4', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A1E7', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A1E9', 'push word ptr es:[di - 2]'),
    ('seg_0AB9_16.asm', 'A1ED', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_16.asm', 'A1F1', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_16.asm', 'A1F5', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A1F7', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A1F9', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_16.asm', 'A1FD', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A1FF', 'push ax'),
    ('seg_0AB9_16.asm', 'A200', 'push 0'),
    ('seg_0AB9_16.asm', 'A202', 'push word ptr [bp - 6]'),
    ('seg_0AB9_16.asm', 'A205', 'push 0'),
    ('seg_0AB9_16.asm', 'A207', 'call far 1B55:6447'),
    ('seg_0AB9_16.asm', 'A20C', 'les di, ptr [bp + 6]'),
    ('seg_0AB9_16.asm', 'A20F', 'push es'),
    ('seg_0AB9_16.asm', 'A210', 'push di'),
    ('seg_0AB9_16.asm', 'A211', 'push word ptr [bp + 4]'),
    ('seg_0AB9_16.asm', 'A214', 'call far 1B55:67BD'),
    ('seg_0AB9_16.asm', 'A219', 'les di, ptr [0xd7d2]'),
    ('seg_0AB9_16.asm', 'A21D', 'mov al, byte ptr es:[di + 4]'),
    ('seg_0AB9_16.asm', 'A221', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A223', 'mov di, ax'),
    ('seg_0AB9_16.asm', 'A225', 'mov al, byte ptr [di - 0x2347]'),
    ('seg_0AB9_16.asm', 'A229', 'xor ah, ah'),
    ('seg_0AB9_16.asm', 'A22B', 'imul ax, ax, 0x3e'),
    ('seg_0AB9_16.asm', 'A22E', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_16.asm', 'A232', 'add di, ax'),
    ('seg_0AB9_16.asm', 'A234', 'dec byte ptr es:[di - 0xc]'),
    ('seg_0AB9_16.asm', 'A238', 'leave'),
    ('seg_0AB9_16.asm', 'A239', 'ret 6'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
    ('seg_26C9_02.asm', '0B6A', 'retf 4'),
    ('seg_1B55_07.asm', '453A', 'retf 2'),
    ('seg_26C9_02.asm', '0BFB', 'retf 4'),
    ('seg_232A_01.asm', '076A', 'retf 4'),
    ('seg_1B55_07.asm', '485A', 'retf 2'),
    ('seg_26C9_02.asm', '0A4B', 'retf'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
    ('seg_1B55_06.asm', '38C7', 'retf 6'),
    ('seg_1B55_10.asm', '6504', 'retf 0xa'),
    ('seg_1B55_10.asm', '67E3', 'retf 6'),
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


LIST, ROWS15, ROWS8, REC, CLUBS, PENDING = ORACLE.LIST_SEG, ORACLE.ROWS15_SEG, ORACLE.ROWS8_SEG, ORACLE.REC_SEG, ORACLE.CLUBS_SEG, ORACLE.PENDING_SEG


def random_case(rng):
    """(routine, args, regions, tables, rets)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    index, offset = rng.randrange(1, 0x15), rng.randrange(0x40)
    who = rng.choice([1, 2, rng.randrange(1, 0x200)])
    lst = bytearray(0x2000)
    lst[offset + 2 * index - 2], lst[offset + 2 * index - 1] = who & 0xFF, who >> 8
    rows15 = bytearray(rng.choice([0, 1, 3, 3, rng.randrange(256)]) for _ in range(0x2000))
    rows15[15 * who + 0xC] = rng.choice([0, 0, 1, 2, 0x80, 0xFF])
    rows8 = bytes(rng.choice([0, 1, rng.randrange(256)]) for _ in range(0x2000))
    rec = bytearray(rng.randrange(256) for _ in range(0x100))
    rec[4] = rng.choice(list(range(0xB)) + list(range(0xF, 0x20)))       # not the bytes DS:DCC4 ... DCC7 (the pointer to the pending contracts is the harness's)
    for lo in (0xDCB0, 0xDCC8):
        regions[lo] = bytearray(rng.randrange(0x20) if rng.random() < 0.8 else rng.randrange(256) for _ in range(len(regions[lo])))
    for k in range(0xDCB9 - 0xDCB0, 0xDCC4 - 0xDCB0):
        regions[0xDCB0][k] = rng.randrange(0x20)
    for k in range(0, 0xDCD9 - 0xDCC8):
        regions[0xDCC8][k] = rng.randrange(0x20)
    pending = bytes(rng.randrange(256) for _ in range(0x2000))
    clubs = bytes(rng.randrange(256) for _ in range(0x2000))
    rets = {'0098': [rng.choice([0, 0, 0, 1, 0x100])], '06E5': [rng.choice([1, 1, 0x100, 0]) for _ in range(2)], '483C': [rng.randrange(0x10000)], '483C.dx': [rng.choice([0, 1, rng.randrange(0x10000)])],
            '0A2A': [rng.choice([0, 1, 0xFFFF, rng.randrange(0x10000)])], '0A2A.dx': [rng.choice([0, 1, 0xFFFF, rng.randrange(0x10000)])], '3875': [rng.choice([0, 0, 0, 1, 0x100])]}
    tables = {LIST: bytes(lst), ROWS15: bytes(rows15), ROWS8: rows8, REC: bytes(rec), CLUBS: clubs, PENDING: pending}
    return 'A0A4', [LIST, offset, index], {lo: bytes(raw) for lo, raw in regions.items()}, tables, rets


SCENE = []


def machine(name, args, regions, tables, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, tables, rets)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['clubs'] != got['clubs'] or want['pending'] != got['pending'] or want['calls'] != got['calls'] or not want['balanced']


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
    for name, args, regions, tables, rets in cases:
        want = machine(name, args, regions, tables, rets)
        try:
            got = model.rule(args, regions, tables, rets)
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
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


WHO = 7                       # the player the named calls release (the list's word `index`)


def N(claim, index=2, offset=0x10, rows15=None, rows8=None, rec=None, b=None, clubs=None, pending=None, rets=None):
    """The named call: `index` and the list's `offset`, `rows15` / `rows8` / `rec` / `clubs` / `pending` {offset: byte} of the tables, `b` the bytes of the data window."""
    lst = table({offset + 2 * index - 2: WHO})
    return (claim, 'A0A4', [LIST, offset, index], state(b), {LIST: lst, ROWS15: table(rows15 or {}), ROWS8: table(rows8 or {}), REC: table(rec or {}, 0x100), CLUBS: table(clubs or {}), PENDING: table(pending or {})}, rets or {})


NAMED = [   # (claim, routine, args, regions, tables, rets)
    N('A0A4: the 15-byte row\'s byte +0xD = 3 gives the first word 1; 0098 answering non-zero ends the routine at once', rows15={WHO * 15 + 0xD: 3}, rets={'0098': [1]}),
    N('A0A4: 0098 false: 0B53, 44DC(player), 0BD2; 06E5 false ends the routine', rets={'06E5': [0]}),
    N('A0A4: no amount (the byte +0xC of the row is 0): 6447(player, the club byte DS:DCB9 + the record byte +4, 0, 0, 0), 67BD(list, index) and the club row\'s byte -0xC decremented', rec={4: 3}, b={0xDCB9 + 3: 5}, clubs={0x3E * 5 - 0xC: 9}, rets={'06E5': [1]}),
    N('A0A4: an amount: 483C(the byte +9), the product by 0A2A (AX = byte +0xC, BX:CX = the amount, DX = 0), 0B53, 07C9, 0BD2 twice, 06E5, 3875(1 or 2, amount)',
      rows15={WHO * 15 + 0xC: 4, WHO * 15 + 9: 6}, rets={'06E5': [1, 1], '483C': [0x0102], '483C.dx': [0x0003], '0A2A': [0x0408], '0A2A.dx': [0x0001]}),
    N('A0A4: the pay-off\'s kind is 1 when the 8-byte row byte 0 equals DS:DCBA, else 2', rows15={WHO * 15 + 0xC: 4}, rows8={WHO * 8: 7}, b={0xDCBA: 7}, rets={'06E5': [1, 1], '3875': [1]}),
    N('A0A4: 3875 false: the amount is added into the pending contract 0x5E kind - 0x24 (32 bits, with the carry)', rows15={WHO * 15 + 0xC: 4}, rows8={WHO * 8: 7}, b={0xDCBA: 8}, pending={0x5E * 2 - 0x24: 0xFF, 0x5E * 2 - 0x23: 0xFF},
      rets={'06E5': [1, 1], '0A2A': [0x0001], '0A2A.dx': [0x0002], '3875': [0]}),
    N('A0A4: 3875 true ends the routine before the posting and the club row\'s decrement', rows15={WHO * 15 + 0xC: 4}, rets={'06E5': [1, 1], '3875': [1]}),
    N('A0A4: the second 06E5 false ends it', rows15={WHO * 15 + 0xC: 4}, rets={'06E5': [1, 0]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for byte in (0, 1, 2, 3, 4, 0xFF):
        for first in (0, 1, 0x100):
            cases.append(B(rows15={WHO * 15 + 0xD: byte}, rets={'0098': [first]}))
    for amount in (0, 1, 2, 0x7F, 0x80, 0xFF):
        for answer in (0, 1, 0x100):
            cases.append(B(rows15={WHO * 15 + 0xC: amount}, rets={'06E5': [answer, 1], '3875': [1]}))
    for lo, hi in ((0xFFFF, 0), (0xFFFF, 0xFFFF), (1, 0xFFFF), (0, 0)):
        for old in (0, 0xFF, 0xFFFF):
            cases.append(B(rows15={WHO * 15 + 0xC: 4}, rows8={WHO * 8: 7}, b={0xDCBA: 7}, pending={0x5E - 0x24: old & 0xFF, 0x5E - 0x23: old >> 8, 0x5E - 0x22: old & 0xFF, 0x5E - 0x21: old >> 8},
                           rets={'06E5': [1, 1], '3875': [0], '0A2A': [lo], '0A2A.dx': [hi]}))
    for byte in (0, 1, 0x1F):
        cases.append(B(rec={4: byte}, b={0xDCB9 + byte: 3}, clubs={0x3E * 3 - 0xC: 0}, rets={'06E5': [1]}))
    for index, offset in ((1, 0), (2, 0x10), (0x14, 0x20)):
        cases.append(B(index=index, offset=offset, rets={'06E5': [1]}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, tables, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, tables, rets)
        got = model.rule(args, regions, tables, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, tables, rets in NAMED:
        out = machine(name, args, regions, tables, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'clubs': digest(out['clubs']), 'pending': digest(out['pending']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T382', 'what': 'the effects of the routine 0AB9:A0A4 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T382 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
