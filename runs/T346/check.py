#!/usr/bin/env python3
"""T346: the screen-header routine `0AB9:BBE2` (a nested routine that reads its parent's frame: the pointer is its one argument): the listing it is run from, the rule against the record.

    python3 runs/T346/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the parent's frame, the tables, the answers of the callees), the record
    python3 runs/T346/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't346_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'BBE2'): ('seg_0AB9_18.asm', '275178d6d656cd8206d20e4ba167a5ee0426f8924511a9028ec9410e799260c3', 153),
}
CITED = [   # (file, address, the listing's text): every instruction of `BBE2` and the `ret` of each routine that is replaced by a stub
    ('seg_0AB9_18.asm', 'BBE2', 'enter 0x100, 0'),
    ('seg_0AB9_18.asm', 'BBE6', 'mov di, 0x14a0'),
    ('seg_0AB9_18.asm', 'BBE9', 'push ds'),
    ('seg_0AB9_18.asm', 'BBEA', 'push di'),
    ('seg_0AB9_18.asm', 'BBEB', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BBEE', 'push ds'),
    ('seg_0AB9_18.asm', 'BBEF', 'push di'),
    ('seg_0AB9_18.asm', 'BBF0', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'BBF5', 'mov di, 0x145e'),
    ('seg_0AB9_18.asm', 'BBF8', 'push ds'),
    ('seg_0AB9_18.asm', 'BBF9', 'push di'),
    ('seg_0AB9_18.asm', 'BBFA', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BBFD', 'push ds'),
    ('seg_0AB9_18.asm', 'BBFE', 'push di'),
    ('seg_0AB9_18.asm', 'BBFF', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'BC04', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BC07', 'cmp byte ptr ss:[di - 0xd], 5'),
    ('seg_0AB9_18.asm', 'BC0C', 'jne 0xbc1d'),
    ('seg_0AB9_18.asm', 'BC0E', 'mov di, 0x1600'),
    ('seg_0AB9_18.asm', 'BC11', 'push ds'),
    ('seg_0AB9_18.asm', 'BC12', 'push di'),
    ('seg_0AB9_18.asm', 'BC13', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BC16', 'push ds'),
    ('seg_0AB9_18.asm', 'BC17', 'push di'),
    ('seg_0AB9_18.asm', 'BC18', 'call far 232A:052F'),
    ('seg_0AB9_18.asm', 'BC1D', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BC20', 'mov ax, word ptr ss:[di + 0xa]'),
    ('seg_0AB9_18.asm', 'BC24', 'shl ax, 3'),
    ('seg_0AB9_18.asm', 'BC27', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_18.asm', 'BC2B', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BC2D', 'mov al, byte ptr es:[di + 7]'),
    ('seg_0AB9_18.asm', 'BC31', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BC33', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BC35', 'mov al, byte ptr [di - 0x78f8]'),
    ('seg_0AB9_18.asm', 'BC39', 'push ax'),
    ('seg_0AB9_18.asm', 'BC3A', 'lea di, [bp - 0x100]'),
    ('seg_0AB9_18.asm', 'BC3E', 'push ss'),
    ('seg_0AB9_18.asm', 'BC3F', 'push di'),
    ('seg_0AB9_18.asm', 'BC40', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BC43', 'mov ax, word ptr ss:[di + 0xa]'),
    ('seg_0AB9_18.asm', 'BC47', 'les di, ptr [0xd7aa]'),
    ('seg_0AB9_18.asm', 'BC4B', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BC4D', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_18.asm', 'BC50', 'push ax'),
    ('seg_0AB9_18.asm', 'BC51', 'call far 26C9:0C6F'),
    ('seg_0AB9_18.asm', 'BC56', 'push 4'),
    ('seg_0AB9_18.asm', 'BC58', 'push 0x3b'),
    ('seg_0AB9_18.asm', 'BC5A', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BC5D', 'push ds'),
    ('seg_0AB9_18.asm', 'BC5E', 'push di'),
    ('seg_0AB9_18.asm', 'BC5F', 'call far 232A:041B'),
    ('seg_0AB9_18.asm', 'BC64', 'lea di, [bp - 0x100]'),
    ('seg_0AB9_18.asm', 'BC68', 'push ss'),
    ('seg_0AB9_18.asm', 'BC69', 'push di'),
    ('seg_0AB9_18.asm', 'BC6A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BC6D', 'push word ptr ss:[di + 0xa]'),
    ('seg_0AB9_18.asm', 'BC71', 'call far 1B55:44DC'),
    ('seg_0AB9_18.asm', 'BC76', 'push 4'),
    ('seg_0AB9_18.asm', 'BC78', 'push 0x3d'),
    ('seg_0AB9_18.asm', 'BC7A', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BC7D', 'push ds'),
    ('seg_0AB9_18.asm', 'BC7E', 'push di'),
    ('seg_0AB9_18.asm', 'BC7F', 'call far 232A:039D'),
    ('seg_0AB9_18.asm', 'BC84', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BC87', 'push di'),
    ('seg_0AB9_18.asm', 'BC88', 'call 0xbb79'),
    ('seg_0AB9_18.asm', 'BC8B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BC8E', 'cmp byte ptr ss:[di - 0xd], 2'),
    ('seg_0AB9_18.asm', 'BC93', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BC95', 'jne 0xbc98'),
    ('seg_0AB9_18.asm', 'BC97', 'inc ax'),
    ('seg_0AB9_18.asm', 'BC98', 'cwde'),
    ('seg_0AB9_18.asm', 'BC99', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BC9B', 'mov al, byte ptr [di + 0xcb2]'),
    ('seg_0AB9_18.asm', 'BC9F', 'push ax'),
    ('seg_0AB9_18.asm', 'BCA0', 'lea di, [bp - 0x100]'),
    ('seg_0AB9_18.asm', 'BCA4', 'push ss'),
    ('seg_0AB9_18.asm', 'BCA5', 'push di'),
    ('seg_0AB9_18.asm', 'BCA6', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BCA9', 'mov al, byte ptr ss:[di - 0xf]'),
    ('seg_0AB9_18.asm', 'BCAD', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BCAF', 'push ax'),
    ('seg_0AB9_18.asm', 'BCB0', 'call far 1B55:483C'),
    ('seg_0AB9_18.asm', 'BCB5', 'push dx'),
    ('seg_0AB9_18.asm', 'BCB6', 'push ax'),
    ('seg_0AB9_18.asm', 'BCB7', 'call far 232A:07C9'),
    ('seg_0AB9_18.asm', 'BCBC', 'push 0xa'),
    ('seg_0AB9_18.asm', 'BCBE', 'push 0x3b'),
    ('seg_0AB9_18.asm', 'BCC0', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BCC3', 'push ds'),
    ('seg_0AB9_18.asm', 'BCC4', 'push di'),
    ('seg_0AB9_18.asm', 'BCC5', 'call far 232A:041B'),
    ('seg_0AB9_18.asm', 'BCCA', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BCCD', 'push di'),
    ('seg_0AB9_18.asm', 'BCCE', 'call 0xbba8'),
    ('seg_0AB9_18.asm', 'BCD1', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BCD4', 'cmp byte ptr ss:[di - 0xd], 4'),
    ('seg_0AB9_18.asm', 'BCD9', 'mov al, 0'),
    ('seg_0AB9_18.asm', 'BCDB', 'jne 0xbcde'),
    ('seg_0AB9_18.asm', 'BCDD', 'inc ax'),
    ('seg_0AB9_18.asm', 'BCDE', 'cwde'),
    ('seg_0AB9_18.asm', 'BCDF', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BCE1', 'mov al, byte ptr [di + 0xcb2]'),
    ('seg_0AB9_18.asm', 'BCE5', 'push ax'),
    ('seg_0AB9_18.asm', 'BCE6', 'lea di, [bp - 0x100]'),
    ('seg_0AB9_18.asm', 'BCEA', 'push ss'),
    ('seg_0AB9_18.asm', 'BCEB', 'push di'),
    ('seg_0AB9_18.asm', 'BCEC', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BCEF', 'push word ptr ss:[di - 6]'),
    ('seg_0AB9_18.asm', 'BCF3', 'push word ptr ss:[di - 8]'),
    ('seg_0AB9_18.asm', 'BCF7', 'call far 232A:07C9'),
    ('seg_0AB9_18.asm', 'BCFC', 'push 0x10'),
    ('seg_0AB9_18.asm', 'BCFE', 'push 0x3b'),
    ('seg_0AB9_18.asm', 'BD00', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BD03', 'push ds'),
    ('seg_0AB9_18.asm', 'BD04', 'push di'),
    ('seg_0AB9_18.asm', 'BD05', 'call far 232A:041B'),
    ('seg_0AB9_18.asm', 'BD0A', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BD0D', 'mov al, byte ptr ss:[di - 0xd]'),
    ('seg_0AB9_18.asm', 'BD11', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BD13', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BD15', 'mov al, byte ptr [di + 0xcb5]'),
    ('seg_0AB9_18.asm', 'BD19', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BD1B', 'imul ax, ax, 0xa0'),
    ('seg_0AB9_18.asm', 'BD1F', 'les di, ptr [0xdd5c]'),
    ('seg_0AB9_18.asm', 'BD23', 'add di, ax'),
    ('seg_0AB9_18.asm', 'BD25', 'add di, 0xffd2'),
    ('seg_0AB9_18.asm', 'BD29', 'push es'),
    ('seg_0AB9_18.asm', 'BD2A', 'push di'),
    ('seg_0AB9_18.asm', 'BD2B', 'push 0xe'),
    ('seg_0AB9_18.asm', 'BD2D', 'push 0x16'),
    ('seg_0AB9_18.asm', 'BD2F', 'call far 24BC:034B'),
    ('seg_0AB9_18.asm', 'BD34', 'push 0xe'),
    ('seg_0AB9_18.asm', 'BD36', 'mov di, 0xbbe0'),
    ('seg_0AB9_18.asm', 'BD39', 'push cs'),
    ('seg_0AB9_18.asm', 'BD3A', 'push di'),
    ('seg_0AB9_18.asm', 'BD3B', 'mov di, word ptr [bp + 4]'),
    ('seg_0AB9_18.asm', 'BD3E', 'mov al, byte ptr ss:[di - 0xd]'),
    ('seg_0AB9_18.asm', 'BD42', 'xor ah, ah'),
    ('seg_0AB9_18.asm', 'BD44', 'mov di, ax'),
    ('seg_0AB9_18.asm', 'BD46', 'mov al, byte ptr [di + 0xcb5]'),
    ('seg_0AB9_18.asm', 'BD4A', 'push ax'),
    ('seg_0AB9_18.asm', 'BD4B', 'push 0x38'),
    ('seg_0AB9_18.asm', 'BD4D', 'mov di, 0xdd5c'),
    ('seg_0AB9_18.asm', 'BD50', 'push ds'),
    ('seg_0AB9_18.asm', 'BD51', 'push di'),
    ('seg_0AB9_18.asm', 'BD52', 'call far 232A:041B'),
    ('seg_0AB9_18.asm', 'BD57', 'leave'),
    ('seg_0AB9_18.asm', 'BD58', 'ret 2'),
    ('seg_232A_01.asm', '0545', 'retf 8'),
    ('seg_26C9_02.asm', '0C7E', 'retf 2'),
    ('seg_232A_01.asm', '049E', 'retf 0xe'),
    ('seg_1B55_07.asm', '453A', 'retf 2'),
    ('seg_232A_01.asm', '0418', 'retf 0xc'),
    ('seg_0AB9_18.asm', 'BBA5', 'ret 2'),
    ('seg_1B55_07.asm', '485A', 'retf 2'),
    ('seg_232A_01.asm', '07F3', 'retf 4'),
    ('seg_0AB9_18.asm', 'BBDD', 'ret 2'),
    ('seg_24BC_01.asm', '036A', 'retf 8'),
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


FP = 0x8000                  # the frame pointer the named calls give (the parent's frame is the harness's)
FRAME_SIZE = sum(ORACLE.FRAME)


def frame_of(bytes_=None, words=None):
    """The parent's frame bytes (FRAME_SIZE of them, from the pointer - 0x10) with the given bytes {offset from the pointer: value} and words."""
    raw = bytearray(FRAME_SIZE)
    for off, v in (bytes_ or {}).items():
        raw[off + 0x10] = v
    for off, v in (words or {}).items():
        raw[off + 0x10], raw[off + 0x11] = v & 0xFF, v >> 8
    return bytes(raw)


def random_case(rng):
    """(routine, args, regions, frame, rows8, tab, rets)."""
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    kind = rng.choice([0, 1, 2, 3, 4, 5, 5, rng.randrange(256)])
    frame = frame_of({-0xD: kind, -0xF: rng.randrange(256)}, {0xA: rng.choice([0, 1, 5, rng.randrange(0x100), rng.randrange(0x400)]), -6: rng.randrange(0x10000), -8: rng.randrange(0x10000)})
    rows8 = bytes(rng.randrange(256) for _ in range(0x2000))
    tab = bytes(rng.randrange(256) for _ in range(0x2000))
    rets = {'052F': [rng.randrange(0x10000)], '483C': [rng.randrange(0x10000)], '483C.dx': [rng.randrange(0x10000)]}
    return 'BBE2', [rng.choice([FP, rng.randrange(0x1000, 0xF000)])], {lo: bytes(raw) for lo, raw in regions.items()}, frame, rows8, tab, rets


SCENE = []


def machine(name, args, regions, frame, rows8, tab, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, frame, rows8, tab, rets)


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
    for name, args, regions, frame, rows8, tab, rets in cases:
        want = machine(name, args, regions, frame, rows8, tab, rets)
        try:
            got = model.rule(args, regions, frame, rows8, tab, rets)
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


def table(size, items):
    """A table of `size` bytes with the given {offset: value}."""
    raw = bytearray(size)
    for k, v in items.items():
        raw[k] = v
    return bytes(raw)


def W(b=None):
    """The data windows: zero everywhere, the screen pointer DS:DD5C = 0x1234:0x5678, and the given bytes {DS offset: value}."""
    regions = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}
    regions[0xDD58][4:8] = bytes([0x78, 0x56, 0x34, 0x12])
    for a, v in (b or {}).items():
        for lo, raw in regions.items():
            if lo <= a < lo + len(raw):
                raw[a - lo] = v
    return {lo: bytes(raw) for lo, raw in regions.items()}


def N(claim, kind=1, who=0, low=0, tail=(0, 0), b=None, rows=None, tab=None, rets=None, fp=FP):
    """The named call: `kind` the byte -0xD of the parent's frame, `who` its word +0xA, `low` its byte -0xF, `tail` its words (-6, -8), `b` {DS offset: byte}, `rows` / `tab` {offset: byte}."""
    return (claim, 'BBE2', [fp], W(b), frame_of({-0xD: kind, -0xF: low}, {0xA: who, -6: tail[0], -8: tail[1]}), table(0x2000, rows or {}), table(0x2000, tab or {}), rets or {})


NAMED = [   # (claim, routine, args, regions, frame, rows8, tab, rets)
    N('BBE2: kind 1: the three strings (052F twice), the player byte, the line of text (041B with the byte DS:8708 + row byte +7, the buffer, 4, 0x3B), the name call 44DC(who)'),
    N('BBE2: kind 5 adds the third string 052F(DS, 0x1600, DS, DD5C)', kind=5),
    N('BBE2: the row byte +7 of the player\'s 8-byte row (D7BA, 8 who + 7) indexes DS:8708 ...', who=3, rows={3 * 8 + 7: 9}, b={0x8708 + 9: 0x42}),
    N('BBE2: ... and the player\'s byte of the table DS:D7AA (who) goes to 0C6F', who=3, tab={3: 0x77}),
    N('BBE2: BB79(frame pointer) and BBA8(frame pointer) are called with the pointer', fp=0x7000),
    N('BBE2: kind 2 takes the byte DS:0CB3 for the first line, any other the byte DS:0CB2', kind=2, b={0xCB2: 0x11, 0xCB3: 0x22}),
    N('BBE2: kind 4 takes the byte DS:0CB3 for the second line, any other the byte DS:0CB2', kind=4, b={0xCB2: 0x11, 0xCB3: 0x22}),
    N('BBE2: the byte -0xF of the frame goes to 483C, its answer (DX:AX) to 07C9; the words -6 and -8 go to the second 07C9', low=0x5A, tail=(0x1111, 0x2222),
      rets={'483C': [0x3333], '483C.dx': [0x4444]}),
    N('BBE2: the shade byte DS:0CB5 + kind picks the screen offset DD5C + 0xA0 * shade - 0x2E for 034B and the last call', kind=3, b={0xCB5 + 3: 4}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for kind in (0, 1, 2, 3, 4, 5, 6, 0xFF):
        for shade in (0, 1, 0x20, 0xFF):
            cases.append(B(kind=kind, b={0xCB5 + kind: shade, 0xCB2: 3, 0xCB3: 5}))
    for who in (0, 1, 0x3FF):
        for row in (0, 1, 0xFF):
            cases.append(B(who=who, rows={who * 8 + 7: row}, tab={who: row ^ 0x55}, b={0x8708 + row: 0x66}))
    for fp in (0x1000, 0x8000, 0xF000):
        cases.append(B(fp=fp, low=7))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, frame, rows8, tab, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, frame, rows8, tab, rets)
        got = model.rule(args, regions, frame, rows8, tab, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, frame, rows8, tab, rets in NAMED:
        out = machine(name, args, regions, frame, rows8, tab, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T346', 'what': 'the effects of the routine 0AB9:BBE2 run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T346 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
