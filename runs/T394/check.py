#!/usr/bin/env python3
"""T394: the week graph's last uncited routines `0AB9:ADD0`, `1B55:0258` and `1B55:02A9`: the listings they are run from, the rules against the record.

    python3 runs/T394/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the parent's frame, the Pascal string and the 8-byte rows, the answers and the bytes the callees leave), the record
    python3 runs/T394/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't394_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'ADD0'): ('seg_0AB9_17.asm', '14660492e954a5700b71bb9d33562a0296ad7b6609d10532707b7d754f807d4a', 88),
    ('1B55', '0258'): ('seg_1B55_01.asm', '9cbd9cb9e32c6dd34e0d5a308ef8d16319faa5fc650d7830bd84c9308777d687', 33),
    ('1B55', '02A9'): ('seg_1B55_01.asm', 'c17e238b345a32bd2f6bd73e5fac0f8f848c082ed9a6b902fd5e727b06a7680a', 46),
}
CITED = [   # (file, address, the listing's text): every instruction of the routines and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_17.asm', 'ADD0', 'enter 0x1a0, 0'),
    ('seg_0AB9_17.asm', 'ADD4', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_17.asm', 'ADD8', 'add di, 0xf00'),
    ('seg_0AB9_17.asm', 'ADDC', 'push es'),
    ('seg_0AB9_17.asm', 'ADDD', 'push di'),
    ('seg_0AB9_17.asm', 'ADDE', 'lea di, [bp - 0xa0]'),
    ('seg_0AB9_17.asm', 'ADE2', 'push ss'),
    ('seg_0AB9_17.asm', 'ADE3', 'push di'),
    ('seg_0AB9_17.asm', 'ADE4', 'push 0xa0'),
    ('seg_0AB9_17.asm', 'ADE7', 'call far 24BC:01C2'),
    ('seg_0AB9_17.asm', 'ADEC', 'mov di, 0x2eb8'),
    ('seg_0AB9_17.asm', 'ADEF', 'push ds'),
    ('seg_0AB9_17.asm', 'ADF0', 'push di'),
    ('seg_0AB9_17.asm', 'ADF1', 'mov di, 0xdd5c'),
    ('seg_0AB9_17.asm', 'ADF4', 'push ds'),
    ('seg_0AB9_17.asm', 'ADF5', 'push di'),
    ('seg_0AB9_17.asm', 'ADF6', 'call far 232A:052F'),
    ('seg_0AB9_17.asm', 'ADFB', 'push word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'ADFE', 'mov ax, word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'AE01', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'AE04', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'AE08', 'add di, ax'),
    ('seg_0AB9_17.asm', 'AE0A', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_17.asm', 'AE0E', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'AE10', 'push ax'),
    ('seg_0AB9_17.asm', 'AE11', 'call far 1B55:724A'),
    ('seg_0AB9_17.asm', 'AE16', 'push ax'),
    ('seg_0AB9_17.asm', 'AE17', 'lea di, [bp - 0x1a0]'),
    ('seg_0AB9_17.asm', 'AE1B', 'push ss'),
    ('seg_0AB9_17.asm', 'AE1C', 'push di'),
    ('seg_0AB9_17.asm', 'AE1D', 'push word ptr [bp + 6]'),
    ('seg_0AB9_17.asm', 'AE20', 'call far 1B55:44DC'),
    ('seg_0AB9_17.asm', 'AE25', 'push 0x19'),
    ('seg_0AB9_17.asm', 'AE27', 'push 0x1d'),
    ('seg_0AB9_17.asm', 'AE29', 'mov di, 0xdd5c'),
    ('seg_0AB9_17.asm', 'AE2C', 'push ds'),
    ('seg_0AB9_17.asm', 'AE2D', 'push di'),
    ('seg_0AB9_17.asm', 'AE2E', 'call far 232A:030C'),
    ('seg_0AB9_17.asm', 'AE33', 'push word ptr [bp + 4]'),
    ('seg_0AB9_17.asm', 'AE36', 'mov ax, word ptr [bp + 4]'),
    ('seg_0AB9_17.asm', 'AE39', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'AE3C', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'AE40', 'add di, ax'),
    ('seg_0AB9_17.asm', 'AE42', 'mov al, byte ptr es:[di + 6]'),
    ('seg_0AB9_17.asm', 'AE46', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'AE48', 'push ax'),
    ('seg_0AB9_17.asm', 'AE49', 'call far 1B55:724A'),
    ('seg_0AB9_17.asm', 'AE4E', 'push ax'),
    ('seg_0AB9_17.asm', 'AE4F', 'lea di, [bp - 0x1a0]'),
    ('seg_0AB9_17.asm', 'AE53', 'push ss'),
    ('seg_0AB9_17.asm', 'AE54', 'push di'),
    ('seg_0AB9_17.asm', 'AE55', 'push word ptr [bp + 4]'),
    ('seg_0AB9_17.asm', 'AE58', 'call far 1B55:44DC'),
    ('seg_0AB9_17.asm', 'AE5D', 'push 0x19'),
    ('seg_0AB9_17.asm', 'AE5F', 'push 0x26'),
    ('seg_0AB9_17.asm', 'AE61', 'mov di, 0xdd5c'),
    ('seg_0AB9_17.asm', 'AE64', 'push ds'),
    ('seg_0AB9_17.asm', 'AE65', 'push di'),
    ('seg_0AB9_17.asm', 'AE66', 'call far 232A:041B'),
    ('seg_0AB9_17.asm', 'AE6B', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_17.asm', 'AE6F', 'add di, 0xf00'),
    ('seg_0AB9_17.asm', 'AE73', 'push es'),
    ('seg_0AB9_17.asm', 'AE74', 'push di'),
    ('seg_0AB9_17.asm', 'AE75', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_17.asm', 'AE79', 'add di, 0xf00'),
    ('seg_0AB9_17.asm', 'AE7D', 'push es'),
    ('seg_0AB9_17.asm', 'AE7E', 'push di'),
    ('seg_0AB9_17.asm', 'AE7F', 'push 0xa0'),
    ('seg_0AB9_17.asm', 'AE82', 'call far 24BC:01C2'),
    ('seg_0AB9_17.asm', 'AE87', 'push 2'),
    ('seg_0AB9_17.asm', 'AE89', 'call far 24BC:19A6'),
    ('seg_0AB9_17.asm', 'AE8E', 'call far 24BC:0C58'),
    ('seg_0AB9_17.asm', 'AE93', 'or al, al'),
    ('seg_0AB9_17.asm', 'AE95', 'je 0xae9c'),
    ('seg_0AB9_17.asm', 'AE97', 'call far 232A:099B'),
    ('seg_0AB9_17.asm', 'AE9C', 'lea di, [bp - 0xa0]'),
    ('seg_0AB9_17.asm', 'AEA0', 'push ss'),
    ('seg_0AB9_17.asm', 'AEA1', 'push di'),
    ('seg_0AB9_17.asm', 'AEA2', 'les di, ptr [0xdd58]'),
    ('seg_0AB9_17.asm', 'AEA6', 'add di, 0xf00'),
    ('seg_0AB9_17.asm', 'AEAA', 'push es'),
    ('seg_0AB9_17.asm', 'AEAB', 'push di'),
    ('seg_0AB9_17.asm', 'AEAC', 'push 0xa0'),
    ('seg_0AB9_17.asm', 'AEAF', 'call far 24BC:01C2'),
    ('seg_0AB9_17.asm', 'AEB4', 'leave'),
    ('seg_0AB9_17.asm', 'AEB5', 'ret 4'),
    ('seg_1B55_01.asm', '0258', 'enter 0x100, 0'),
    ('seg_1B55_01.asm', '025C', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '025F', 'inc word ptr ss:[di - 2]'),
    ('seg_1B55_01.asm', '0263', 'lea di, [bp - 0x100]'),
    ('seg_1B55_01.asm', '0267', 'push ss'),
    ('seg_1B55_01.asm', '0268', 'push di'),
    ('seg_1B55_01.asm', '0269', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '026C', 'add di, 0xffdc'),
    ('seg_1B55_01.asm', '0270', 'push ss'),
    ('seg_1B55_01.asm', '0271', 'push di'),
    ('seg_1B55_01.asm', '0272', 'push 1'),
    ('seg_1B55_01.asm', '0274', 'mov di, 0x256'),
    ('seg_1B55_01.asm', '0277', 'push cs'),
    ('seg_1B55_01.asm', '0278', 'push di'),
    ('seg_1B55_01.asm', '0279', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '027C', 'add di, 0xffdc'),
    ('seg_1B55_01.asm', '0280', 'push ss'),
    ('seg_1B55_01.asm', '0281', 'push di'),
    ('seg_1B55_01.asm', '0282', 'call far 26C9:0BFE'),
    ('seg_1B55_01.asm', '0287', 'dec ax'),
    ('seg_1B55_01.asm', '0288', 'push ax'),
    ('seg_1B55_01.asm', '0289', 'call far 26C9:0B91'),
    ('seg_1B55_01.asm', '028E', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '0291', 'imul ax, word ptr ss:[di - 2], 0xd'),
    ('seg_1B55_01.asm', '0296', 'add di, ax'),
    ('seg_1B55_01.asm', '0298', 'add di, 0xfda9'),
    ('seg_1B55_01.asm', '029C', 'push ss'),
    ('seg_1B55_01.asm', '029D', 'push di'),
    ('seg_1B55_01.asm', '029E', 'push 0xc'),
    ('seg_1B55_01.asm', '02A0', 'call far 26C9:0B6D'),
    ('seg_1B55_01.asm', '02A5', 'leave'),
    ('seg_1B55_01.asm', '02A6', 'ret 2'),
    ('seg_1B55_01.asm', '02A9', 'enter 0xe, 0'),
    ('seg_1B55_01.asm', '02AD', 'mov bx, ss'),
    ('seg_1B55_01.asm', '02AF', 'mov es, bx'),
    ('seg_1B55_01.asm', '02B1', 'mov bx, ds'),
    ('seg_1B55_01.asm', '02B3', 'cld'),
    ('seg_1B55_01.asm', '02B4', 'lea di, [bp - 0xe]'),
    ('seg_1B55_01.asm', '02B7', 'lds si, ptr [bp + 6]'),
    ('seg_1B55_01.asm', '02BA', 'lodsb al, byte ptr [si]'),
    ('seg_1B55_01.asm', '02BB', 'cmp al, 0xc'),
    ('seg_1B55_01.asm', '02BD', 'jb 0x2c1'),
    ('seg_1B55_01.asm', '02BF', 'mov al, 0xc'),
    ('seg_1B55_01.asm', '02C1', 'stosb byte ptr es:[di], al'),
    ('seg_1B55_01.asm', '02C2', 'xchg cx, ax'),
    ('seg_1B55_01.asm', '02C3', 'xor ch, ch'),
    ('seg_1B55_01.asm', '02C5', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_1B55_01.asm', '02C7', 'mov ds, bx'),
    ('seg_1B55_01.asm', '02C9', 'lea di, [bp - 0xe]'),
    ('seg_1B55_01.asm', '02CC', 'push ss'),
    ('seg_1B55_01.asm', '02CD', 'push di'),
    ('seg_1B55_01.asm', '02CE', 'push 0x20'),
    ('seg_1B55_01.asm', '02D0', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '02D3', 'add di, 0xffbe'),
    ('seg_1B55_01.asm', '02D7', 'push ss'),
    ('seg_1B55_01.asm', '02D8', 'push di'),
    ('seg_1B55_01.asm', '02D9', 'call far 26B8:0000'),
    ('seg_1B55_01.asm', '02DE', 'cmp word ptr [0xf924], 0'),
    ('seg_1B55_01.asm', '02E3', 'jne 0x303'),
    ('seg_1B55_01.asm', '02E5', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '02E8', 'cmp word ptr ss:[di - 2], 0x28'),
    ('seg_1B55_01.asm', '02ED', 'jae 0x303'),
    ('seg_1B55_01.asm', '02EF', 'push di'),
    ('seg_1B55_01.asm', '02F0', 'call 0x258'),
    ('seg_1B55_01.asm', '02F3', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_01.asm', '02F6', 'add di, 0xffbe'),
    ('seg_1B55_01.asm', '02FA', 'push ss'),
    ('seg_1B55_01.asm', '02FB', 'push di'),
    ('seg_1B55_01.asm', '02FC', 'call far 26B8:003E'),
    ('seg_1B55_01.asm', '0301', 'jmp 0x2de'),
    ('seg_1B55_01.asm', '0303', 'leave'),
    ('seg_1B55_01.asm', '0304', 'ret 6'),
    ('seg_24BC_01.asm', '0200', 'retf 0xa'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_1B55_11.asm', '72D3', 'retf 4'),
    ('seg_1B55_07.asm', '453A', 'retf 2'),
    ('seg_232A_01.asm', '039A', 'retf 0xe'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_24BC_03.asm', '19EA', 'retf 2'),
    ('seg_24BC_02.asm', '0C80', 'retf'),
    ('seg_232A_02.asm', '09BE', 'retf'),
    ('seg_26C9_02.asm', '0C41', 'retf 8'),
    ('seg_26C9_02.asm', '0BCF', 'retf 8'),
    ('seg_26C9_02.asm', '0B8E', 'retf 0xa'),
    ('seg_26B8_01.asm', '003B', 'retf 0xa'),
    ('seg_26B8_01.asm', '0055', 'retf 4'),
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


WORDS, FP = ORACLE.WORDS_SEG, 0x8000


def frame_of(counter=0, fill=0):
    """The parent's frame bytes (from the pointer - 0x42 up to + 2): `fill` everywhere, the word at the pointer - 2 (the line counter) `counter`."""
    raw = bytearray([fill]) * ORACLE.FRAME[1]
    raw[0x40], raw[0x41] = counter & 0xFF, counter >> 8
    return bytes(raw)


def random_case(rng):
    """(routine, args, regions, frame, words, rows8, rets, effects)."""
    which = rng.choice(['ADD0', '0258', '02A9', '02A9'])
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    rows8 = bytes(rng.choice([0, 1, rng.randrange(256)]) for _ in range(0x2000))
    words = bytes(rng.choice([0, 3, 0xB, 0xC, 0xD, 0x20, rng.randrange(256)]) if k == 0 else rng.randrange(256) for k in range(0x40))
    counter = rng.choice([0, 1, 5, 0x26, 0x27, 0x28, 0x29, 0xFFFF, rng.randrange(0x30)])
    frame = frame_of(counter, rng.randrange(256))
    frame = frame[:0x40] + bytes([counter & 0xFF, counter >> 8]) + frame[0x42:]
    rets, effects = {}, {}
    if which == 'ADD0':
        args = [rng.randrange(0x400), rng.randrange(0x400)]
        rets = {'724A': [rng.randrange(0x10000), rng.randrange(0x10000)], '0C58': [rng.choice([0, 1, 0x100])]}
    elif which == '0258':
        args = [rng.choice([FP, 0x9000])]
        rets = {'0BFE': [rng.choice([0, 1, 5, 0xFFFF, rng.randrange(0x10000)])]}
    else:
        args = [WORDS, rng.choice([0, 0, 0x20]), rng.choice([FP, 0x9000])]
        regions[0xF920][4] = rng.choice([0, 0, 0, 1, 0x80])           # DS:F924
        regions[0xF920][5] = 0
        rets = {'0BFE': [rng.choice([0, 1, 5, 0xFFFF, rng.randrange(0x10000)]) for _ in range(40)]}
        if rng.random() < 0.5:                                         # a key arrives (the word DS:F924 is set) at some call of 003E
            effects = {'26B8:003E': [[] for _ in range(rng.randrange(5))] + [[(0xF924, 1)]]}
    return which, args, {lo: bytes(raw) for lo, raw in regions.items()}, frame, words, rows8, rets, effects


SCENE = []


def machine(name, args, regions, frame, words, rows8, rets, effects):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, frame, words, rows8, rets, effects)


def differs(want, got, name, model=MODEL):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    return want['regions'] != got['regions'] or want['frame'] != got['frame'] or want['calls'] != got['calls'] or not want['balanced']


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
    for name, args, regions, frame, words, rows8, rets, effects in cases:
        want = machine(name, args, regions, frame, words, rows8, rets, effects)
        try:
            got = model.rule(name, args, regions, frame, words, rows8, rets, effects)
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


def N(claim, which, args, b=None, w=None, counter=0, string=b'\x00', rows8=None, rets=None, effects=None):
    return (claim, which, args, state(b, w), frame_of(counter), string.ljust(0x40, b'\0'), table(rows8 or {}), rets or {}, effects or {})


NAMED = [   # (claim, routine, args, regions, frame, words, rows8, rets, effects)
    N('ADD0: 01C2 (the screen buffer to a local), the string 052F(DS:2EB8), then for each of the two players 724A(player, the byte +6 of the 8-byte row), 44DC(player) and 030C / 041B(the answer, the buffer, 0x19, 0x1D / 0x26); 01C2 again; 19A6(2); the key reader only when 0C58 answers non-zero; a last 01C2', 'ADD0', [3, 4], rows8={3 * 8 + 6: 5, 4 * 8 + 6: 6}, rets={'724A': [0x111, 0x222], '0C58': [1]}),
    N('ADD0: 0C58 answering 0 skips 099B', 'ADD0', [3, 4], rets={'0C58': [0x100]}),
    N('0258: the line counter DS... the frame word at the pointer - 2 is incremented; 0BFE(CS, 0x256, the frame\'s field), 0B91(.., 1, the answer - 1), 0B6D(the buffer, the line 0xD x counter above the pointer, 0xC)', '0258', [FP], counter=4, rets={'0BFE': [7]}),
    N('0258: the answer 0 gives 0xFFFF to 0B91', '0258', [FP], rets={'0BFE': [0]}),
    N('02A9: the Pascal string (length at most 0xC) is copied to a local and given to 26B8:0000; then lines until the counter reaches 0x28', '02A9', [WORDS, 0, FP], string=b'\x05hello', counter=0x25, rets={'0BFE': [2] * 8}),
    N('02A9: a string longer than 0xC is cut to 0xC', '02A9', [WORDS, 0, FP], string=b'\x0fabcdefghijklmn', counter=0x28),
    N('02A9: a counter of 0x28 or more draws no line', '02A9', [WORDS, 0, FP], string=b'\x01x', counter=0x28),
    N('02A9: DS:F924 non-zero ends the loop at once', '02A9', [WORDS, 0, FP], string=b'\x01x', counter=0, w={0xF924: 1}),
    N('02A9: a key (F924 set by 26B8:003E) ends the loop after that line', '02A9', [WORDS, 0, FP], string=b'\x01x', counter=0x10, effects={'26B8:003E': [[], [(0xF924, 1)]]}),
]


def B(*a, **kw):
    return N('b', *a, **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for counter in (0, 0x26, 0x27, 0x28, 0x29, 0xFFFF):
        cases.append(B('02A9', [WORDS, 0, FP], string=b'\x02ab', counter=counter, rets={'0BFE': [3] * 8}))
    for length in (0, 1, 0xB, 0xC, 0xD, 0x1F):
        cases.append(B('02A9', [WORDS, 0, FP], string=bytes([length]) + bytes(range(65, 65 + 0x20)), counter=0x28))
    for answer in (0, 1, 2, 0x7FFF, 0xFFFF):
        cases.append(B('0258', [FP], counter=7, rets={'0BFE': [answer]}))
    for counter in (0, 1, 0xFF, 0x100, 0xFFFE, 0xFFFF):
        cases.append(B('0258', [FP], counter=counter))
    for key in (0, 1, 0x80, 0x100):
        for flag in (0, 1, 0x100):
            cases.append(B('ADD0', [5, 6], rets={'0C58': [flag], '724A': [key, key + 1]}, rows8={5 * 8 + 6: 1, 6 * 8 + 6: 2}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, frame, words, rows8, rets, effects in (NAMED if named is None else named):
        want = machine(name, args, regions, frame, words, rows8, rets, effects)
        got = model.rule(name, args, regions, frame, words, rows8, rets, effects)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, frame, words, rows8, rets, effects in NAMED:
        out = machine(name, args, regions, frame, words, rows8, rets, effects)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']], 'frame': digest(out['frame']),
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T394', 'what': 'the effects of the routine 0AB9:8663, 9FD0 and A8A0 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T394 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
