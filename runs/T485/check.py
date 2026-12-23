#!/usr/bin/env python3
"""T485: four routines of the helper unit `232A` (`011D`, `07F6`, `0869`, `0F16`; with `00D5` and `00F8` run real by `011D`): the listings they are run from, the rules (`model.py`) and the routines' machine code.

    python3 runs/T485/check.py --check       the listing (digests of the routines, every instruction of each), the rules against the machine code on the named calls,
                                             on seeded random states and on the boundary calls (the answer, the calls to the stubs, the data segment, the regions, the stack)
    python3 runs/T485/check.py --record      write library-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't485_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'library-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('232A', '00F8'): ('seg_232A_01.asm', 'b6bfe161b2caa1f8b86d83509ef125b9d72681d59686d950f4b1f580b86ab686', 18),
    ('232A', '011D'): ('seg_232A_01.asm', 'ec5b0bbece00a06bdae3e2ea8e85b1bb1e94ea924e87f8d1d661d5c7257fea24', 22),
    ('232A', '07F6'): ('seg_232A_01.asm', 'edac5906c3abe8a1243e14a27d1d997f67078495adbca2fef9e05cbb71b30ab9', 27),
    ('232A', '0869'): ('seg_232A_01.asm', 'f34e3c4a41cd74db01b847d0274b20c096f60b8ffca379049eb41b4c82f92ccf', 125),
    ('232A', '0F16'): ('seg_232A_02.asm', '83f59969e0b41c20ef455b7f3c22c6f5d059d60ff3b6dcc2669d7fd3c7ac3d97', 59),
}
CITED = [   # (file, address, the listing's text): every instruction of the six routines
    ('seg_232A_01.asm', '00D5', 'push bp'),
    ('seg_232A_01.asm', '00D6', 'mov bp, sp'),
    ('seg_232A_01.asm', '00D8', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00DB', 'dec ax'),
    ('seg_232A_01.asm', '00DC', 'mov dx, ax'),
    ('seg_232A_01.asm', '00DE', 'mov ax, 1'),
    ('seg_232A_01.asm', '00E1', 'mov cx, dx'),
    ('seg_232A_01.asm', '00E3', 'shl ax, cl'),
    ('seg_232A_01.asm', '00E5', 'mov dx, ax'),
    ('seg_232A_01.asm', '00E7', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00EA', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '00ED', 'xor ah, ah'),
    ('seg_232A_01.asm', '00EF', 'or ax, dx'),
    ('seg_232A_01.asm', '00F1', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00F4', 'leave'),
    ('seg_232A_01.asm', '00F5', 'retf 6'),
    ('seg_232A_01.asm', '00F8', 'push bp'),
    ('seg_232A_01.asm', '00F9', 'mov bp, sp'),
    ('seg_232A_01.asm', '00FB', 'mov ax, word ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00FE', 'dec ax'),
    ('seg_232A_01.asm', '00FF', 'mov dx, ax'),
    ('seg_232A_01.asm', '0101', 'mov ax, 1'),
    ('seg_232A_01.asm', '0104', 'mov cx, dx'),
    ('seg_232A_01.asm', '0106', 'shl ax, cl'),
    ('seg_232A_01.asm', '0108', 'not ax'),
    ('seg_232A_01.asm', '010A', 'mov dx, ax'),
    ('seg_232A_01.asm', '010C', 'les di, ptr [bp + 6]'),
    ('seg_232A_01.asm', '010F', 'mov al, byte ptr es:[di]'),
    ('seg_232A_01.asm', '0112', 'xor ah, ah'),
    ('seg_232A_01.asm', '0114', 'and ax, dx'),
    ('seg_232A_01.asm', '0116', 'mov byte ptr es:[di], al'),
    ('seg_232A_01.asm', '0119', 'leave'),
    ('seg_232A_01.asm', '011A', 'retf 6'),
    ('seg_232A_01.asm', '011D', 'push bp'),
    ('seg_232A_01.asm', '011E', 'mov bp, sp'),
    ('seg_232A_01.asm', '0120', 'cmp byte ptr [bp + 6], 0'),
    ('seg_232A_01.asm', '0124', 'je 0x134'),
    ('seg_232A_01.asm', '0126', 'push word ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0129', 'les di, ptr [bp + 8]'),
    ('seg_232A_01.asm', '012C', 'push es'),
    ('seg_232A_01.asm', '012D', 'push di'),
    ('seg_232A_01.asm', '012E', 'push cs'),
    ('seg_232A_01.asm', '012F', 'call 0xd5'),
    ('seg_232A_01.asm', '0132', 'jmp 0x140'),
    ('seg_232A_01.asm', '0134', 'push word ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '0137', 'les di, ptr [bp + 8]'),
    ('seg_232A_01.asm', '013A', 'push es'),
    ('seg_232A_01.asm', '013B', 'push di'),
    ('seg_232A_01.asm', '013C', 'push cs'),
    ('seg_232A_01.asm', '013D', 'call 0xf8'),
    ('seg_232A_01.asm', '0140', 'leave'),
    ('seg_232A_01.asm', '0141', 'retf 8'),
    ('seg_232A_01.asm', '07F6', 'enter 0x52, 0'),
    ('seg_232A_01.asm', '07FA', 'mov bx, ss'),
    ('seg_232A_01.asm', '07FC', 'mov es, bx'),
    ('seg_232A_01.asm', '07FE', 'mov bx, ds'),
    ('seg_232A_01.asm', '0800', 'cld'),
    ('seg_232A_01.asm', '0801', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0804', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '0807', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '0808', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '080A', 'jb 0x80e'),
    ('seg_232A_01.asm', '080C', 'mov al, 0x50'),
    ('seg_232A_01.asm', '080E', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '080F', 'xchg cx, ax'),
    ('seg_232A_01.asm', '0810', 'xor ch, ch'),
    ('seg_232A_01.asm', '0812', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '0814', 'mov ds, bx'),
    ('seg_232A_01.asm', '0816', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '0819', 'push ss'),
    ('seg_232A_01.asm', '081A', 'push di'),
    ('seg_232A_01.asm', '081B', 'call far 24BC:06BE'),
    ('seg_232A_01.asm', '0820', 'leave'),
    ('seg_232A_01.asm', '0821', 'retf 4'),
    ('seg_232A_01.asm', '0869', 'enter 0x8c, 0'),
    ('seg_232A_01.asm', '086D', 'cmp word ptr [0xf872], 0xc8'),
    ('seg_232A_01.asm', '0873', 'je 0x88b'),
    ('seg_232A_01.asm', '0875', 'call far 24BC:126D'),
    ('seg_232A_01.asm', '087A', 'or al, al'),
    ('seg_232A_01.asm', '087C', 'je 0x88b'),
    ('seg_232A_01.asm', '087E', 'mov di, 0x824'),
    ('seg_232A_01.asm', '0881', 'push cs'),
    ('seg_232A_01.asm', '0882', 'push di'),
    ('seg_232A_01.asm', '0883', 'push cs'),
    ('seg_232A_01.asm', '0884', 'call 0x6e5'),
    ('seg_232A_01.asm', '0887', 'or al, al'),
    ('seg_232A_01.asm', '0889', 'jne 0x88e'),
    ('seg_232A_01.asm', '088B', 'jmp 0x997'),
    ('seg_232A_01.asm', '088E', 'call far 24BC:0568'),
    ('seg_232A_01.asm', '0893', 'xor ax, ax'),
    ('seg_232A_01.asm', '0895', 'mov word ptr [0xdf02], ax'),
    ('seg_232A_01.asm', '0898', 'mov ax, word ptr [0xdf04]'),
    ('seg_232A_01.asm', '089B', 'mov word ptr [bp - 2], ax'),
    ('seg_232A_01.asm', '089E', 'mov word ptr [0xdf04], 4'),
    ('seg_232A_01.asm', '08A4', 'mov di, 0xa32e'),
    ('seg_232A_01.asm', '08A7', 'push ds'),
    ('seg_232A_01.asm', '08A8', 'push di'),
    ('seg_232A_01.asm', '08A9', 'push 2'),
    ('seg_232A_01.asm', '08AB', 'push cs'),
    ('seg_232A_01.asm', '08AC', 'call 0x11e3'),
    ('seg_232A_01.asm', '08AF', 'mov byte ptr [bp - 0x88], al'),
    ('seg_232A_01.asm', '08B3', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_01.asm', '08B6', 'xor ah, ah'),
    ('seg_232A_01.asm', '08B8', 'mov word ptr [bp - 0x8a], ax'),
    ('seg_232A_01.asm', '08BC', 'mov al, byte ptr [bp + 8]'),
    ('seg_232A_01.asm', '08BF', 'xor ah, ah'),
    ('seg_232A_01.asm', '08C1', 'cmp ax, word ptr [bp - 0x8a]'),
    ('seg_232A_01.asm', '08C5', 'jbe 0x8ca'),
    ('seg_232A_01.asm', '08C7', 'jmp 0x960'),
    ('seg_232A_01.asm', '08CA', 'mov word ptr [bp - 6], ax'),
    ('seg_232A_01.asm', '08CD', 'jmp 0x8d2'),
    ('seg_232A_01.asm', '08CF', 'inc word ptr [bp - 6]'),
    ('seg_232A_01.asm', '08D2', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '08D5', 'xor ah, ah'),
    ('seg_232A_01.asm', '08D7', 'mov word ptr [bp - 0x8c], ax'),
    ('seg_232A_01.asm', '08DB', 'mov al, byte ptr [bp + 0xc]'),
    ('seg_232A_01.asm', '08DE', 'xor ah, ah'),
    ('seg_232A_01.asm', '08E0', 'cmp ax, word ptr [bp - 0x8c]'),
    ('seg_232A_01.asm', '08E4', 'ja 0x93e'),
    ('seg_232A_01.asm', '08E6', 'mov word ptr [bp - 4], ax'),
    ('seg_232A_01.asm', '08E9', 'jmp 0x8ee'),
    ('seg_232A_01.asm', '08EB', 'inc word ptr [bp - 4]'),
    ('seg_232A_01.asm', '08EE', 'mov ax, word ptr [bp - 4]'),
    ('seg_232A_01.asm', '08F1', 'shl ax, 1'),
    ('seg_232A_01.asm', '08F3', 'mov dx, ax'),
    ('seg_232A_01.asm', '08F5', 'imul ax, word ptr [bp - 6], 0xa0'),
    ('seg_232A_01.asm', '08FA', 'les di, ptr [0xdd5c]'),
    ('seg_232A_01.asm', '08FE', 'add di, ax'),
    ('seg_232A_01.asm', '0900', 'add di, dx'),
    ('seg_232A_01.asm', '0902', 'mov al, byte ptr es:[di - 0xa2]'),
    ('seg_232A_01.asm', '0907', 'mov byte ptr [bp - 0x87], al'),
    ('seg_232A_01.asm', '090B', 'cmp byte ptr [bp - 0x87], 0x20'),
    ('seg_232A_01.asm', '0910', 'jb 0x919'),
    ('seg_232A_01.asm', '0912', 'cmp byte ptr [bp - 0x87], 0x80'),
    ('seg_232A_01.asm', '0917', 'jbe 0x91e'),
    ('seg_232A_01.asm', '0919', 'mov byte ptr [bp - 0x87], 0x20'),
    ('seg_232A_01.asm', '091E', 'cmp byte ptr [bp - 0x88], 0'),
    ('seg_232A_01.asm', '0923', 'je 0x935'),
    ('seg_232A_01.asm', '0925', 'lea di, [bp - 0x87]'),
    ('seg_232A_01.asm', '0929', 'push ss'),
    ('seg_232A_01.asm', '092A', 'push di'),
    ('seg_232A_01.asm', '092B', 'push 1'),
    ('seg_232A_01.asm', '092D', 'push cs'),
    ('seg_232A_01.asm', '092E', 'call 0x11e3'),
    ('seg_232A_01.asm', '0931', 'mov byte ptr [bp - 0x88], al'),
    ('seg_232A_01.asm', '0935', 'mov ax, word ptr [bp - 4]'),
    ('seg_232A_01.asm', '0938', 'cmp ax, word ptr [bp - 0x8c]'),
    ('seg_232A_01.asm', '093C', 'jne 0x8eb'),
    ('seg_232A_01.asm', '093E', 'cmp byte ptr [bp - 0x88], 0'),
    ('seg_232A_01.asm', '0943', 'je 0x954'),
    ('seg_232A_01.asm', '0945', 'mov di, 0xa32e'),
    ('seg_232A_01.asm', '0948', 'push ds'),
    ('seg_232A_01.asm', '0949', 'push di'),
    ('seg_232A_01.asm', '094A', 'push 2'),
    ('seg_232A_01.asm', '094C', 'push cs'),
    ('seg_232A_01.asm', '094D', 'call 0x11e3'),
    ('seg_232A_01.asm', '0950', 'mov byte ptr [bp - 0x88], al'),
    ('seg_232A_01.asm', '0954', 'mov ax, word ptr [bp - 6]'),
    ('seg_232A_01.asm', '0957', 'cmp ax, word ptr [bp - 0x8a]'),
    ('seg_232A_01.asm', '095B', 'je 0x960'),
    ('seg_232A_01.asm', '095D', 'jmp 0x8cf'),
    ('seg_232A_01.asm', '0960', 'cmp byte ptr [bp - 0x88], 0'),
    ('seg_232A_01.asm', '0965', 'je 0x976'),
    ('seg_232A_01.asm', '0967', 'mov di, 0xa330'),
    ('seg_232A_01.asm', '096A', 'push ds'),
    ('seg_232A_01.asm', '096B', 'push di'),
    ('seg_232A_01.asm', '096C', 'push 1'),
    ('seg_232A_01.asm', '096E', 'push cs'),
    ('seg_232A_01.asm', '096F', 'call 0x11e3'),
    ('seg_232A_01.asm', '0972', 'mov byte ptr [bp - 0x88], al'),
    ('seg_232A_01.asm', '0976', 'cmp byte ptr [bp - 0x88], 0'),
    ('seg_232A_01.asm', '097B', 'jne 0x987'),
    ('seg_232A_01.asm', '097D', 'mov di, 0x849'),
    ('seg_232A_01.asm', '0980', 'push cs'),
    ('seg_232A_01.asm', '0981', 'push di'),
    ('seg_232A_01.asm', '0982', 'call far 24BC:0702'),
    ('seg_232A_01.asm', '0987', 'mov ax, word ptr [bp - 2]'),
    ('seg_232A_01.asm', '098A', 'mov word ptr [0xdf04], ax'),
    ('seg_232A_01.asm', '098D', 'call far 24BC:0598'),
    ('seg_232A_01.asm', '0992', 'mov byte ptr [0xde88], 0xcd'),
    ('seg_232A_01.asm', '0997', 'leave'),
    ('seg_232A_01.asm', '0998', 'retf 8'),
    ('seg_232A_02.asm', '0F16', 'push bp'),
    ('seg_232A_02.asm', '0F17', 'mov bp, sp'),
    ('seg_232A_02.asm', '0F19', 'mov ax, word ptr [0xde88]'),
    ('seg_232A_02.asm', '0F1C', 'cmp ax, 5'),
    ('seg_232A_02.asm', '0F1F', 'je 0xf26'),
    ('seg_232A_02.asm', '0F21', 'cmp ax, 7'),
    ('seg_232A_02.asm', '0F24', 'jne 0xf34'),
    ('seg_232A_02.asm', '0F26', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F29', 'cmp word ptr es:[di], 1'),
    ('seg_232A_02.asm', '0F2D', 'jle 0xf32'),
    ('seg_232A_02.asm', '0F2F', 'dec word ptr es:[di]'),
    ('seg_232A_02.asm', '0F32', 'jmp 0xf87'),
    ('seg_232A_02.asm', '0F34', 'cmp ax, 6'),
    ('seg_232A_02.asm', '0F37', 'je 0xf3e'),
    ('seg_232A_02.asm', '0F39', 'cmp ax, 8'),
    ('seg_232A_02.asm', '0F3C', 'jne 0xf60'),
    ('seg_232A_02.asm', '0F3E', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0F41', 'xor dx, dx'),
    ('seg_232A_02.asm', '0F43', 'mov cx, ax'),
    ('seg_232A_02.asm', '0F45', 'mov bx, dx'),
    ('seg_232A_02.asm', '0F47', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F4A', 'mov ax, word ptr es:[di]'),
    ('seg_232A_02.asm', '0F4D', 'cdq'),
    ('seg_232A_02.asm', '0F4E', 'cmp dx, bx'),
    ('seg_232A_02.asm', '0F50', 'jl 0xf58'),
    ('seg_232A_02.asm', '0F52', 'jg 0xf5e'),
    ('seg_232A_02.asm', '0F54', 'cmp ax, cx'),
    ('seg_232A_02.asm', '0F56', 'jae 0xf5e'),
    ('seg_232A_02.asm', '0F58', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F5B', 'inc word ptr es:[di]'),
    ('seg_232A_02.asm', '0F5E', 'jmp 0xf87'),
    ('seg_232A_02.asm', '0F60', 'cmp ax, 9'),
    ('seg_232A_02.asm', '0F63', 'je 0xf6a'),
    ('seg_232A_02.asm', '0F65', 'cmp ax, 0xb'),
    ('seg_232A_02.asm', '0F68', 'jne 0xf74'),
    ('seg_232A_02.asm', '0F6A', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F6D', 'mov word ptr es:[di], 1'),
    ('seg_232A_02.asm', '0F72', 'jmp 0xf87'),
    ('seg_232A_02.asm', '0F74', 'cmp ax, 0xa'),
    ('seg_232A_02.asm', '0F77', 'je 0xf7e'),
    ('seg_232A_02.asm', '0F79', 'cmp ax, 0xc'),
    ('seg_232A_02.asm', '0F7C', 'jne 0xf87'),
    ('seg_232A_02.asm', '0F7E', 'mov ax, word ptr [bp + 6]'),
    ('seg_232A_02.asm', '0F81', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F84', 'mov word ptr es:[di], ax'),
    ('seg_232A_02.asm', '0F87', 'leave'),
    ('seg_232A_02.asm', '0F88', 'retf 6'),
]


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


BASE = []


def base_ds():
    if not BASE:
        BASE.append(ORACLE.with_pointers(ORACLE.initial_data()))
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, regions, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, regions, script)


def compare(name, args, ds, regions, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stubs (with the strings), the data segment, the regions and the stack."""
    want = machine(name, args, ds, regions, script)
    try:
        answer, calls, d2, r2 = model.rule(name, list(args), ds, regions, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['regions'] != r2 or not want['balanced'] or (answer is not None and want['ax'] & 0xFF != answer):
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; data segment {want["ds"] == d2} regions {want["regions"] == r2} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [n[1:] for n in NAMED] + boundary_cases()
    problems = []
    for case in cases:
        p = compare(*case, model=model)
        if p:
            problems.append(p)
            if len(problems) >= 5:
                break
    return problems


# ---------------------------------------------------------------- the generators

def make(name, args, memory=None, screen=None, script=None, put=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    regions = {'memory': bytes(memory or b''), 'screen': bytes(screen or b'')}
    return name, tuple(args), bytes(ds), regions, {k: list(v) for k, v in (script or {}).items()}


def bits(n, offset, flag, byte):
    memory = bytearray(0x400)
    memory[offset] = byte
    return make('011D', [n, 0x6000, offset, flag], memory)


def say(offset, text):
    memory = bytearray(0x400)
    memory[offset] = len(text) if len(text) < 256 else 255
    memory[offset + 1:offset + 1 + len(text)] = text
    return make('07F6', [0x6000, offset], memory)


def move(key, value, maximum, offset=4, high=0, above=0):
    memory = bytearray(0x400)
    memory[offset:offset + 2] = (value & 0xFFFF).to_bytes(2, 'little')
    return make('0F16', [0x6000, offset, maximum], memory, put={0xDE88: key & 0xFF, 0xDE89: high, 0xDE8A: above})


def screen_bytes(rng, kind=0):
    if kind == 0:
        return rng.randbytes(0x1000)
    return bytes((0x20 + i % 0x70) if i % 3 else (i % 0x20) for i in range(0x1000))


def printing(columns, rows, answers, rng=None, screen=None, put=None):
    script = {'126D': [answers[0]], '06E5': [answers[1]], '11E3': list(answers[2])}
    return make('0869', [columns[0], columns[1], rows[0], rows[1]], screen=screen if screen is not None else screen_bytes(rng or random.Random(5), 1), script=script, put=put)


def random_case(rng, name=None):
    kind = name or rng.choice(['011D', '011D', '07F6', '0F16', '0F16', '0869', '0869'])
    if kind == '011D':
        return bits(rng.choice([0, 1, 2, 8, 9, 15, 16, 17, 31, 32, 33, 0x100, 0x101, 0xFFFF, rng.randrange(0x10000)]), rng.randrange(0x400), rng.choice([0, 1, 0x100, 0xFF, 0x8000, rng.randrange(0x10000)]), rng.randrange(256))
    if kind == '07F6':
        return say(rng.randrange(0x300), rng.randbytes(rng.choice([0, 1, 5, 0x4F, 0x50, 0x51, 0x80, 0xFF, rng.randrange(256)])))
    if kind == '0F16':
        return move(rng.choice([0, 1, 4, 5, 6, 7, 8, 9, 0xA, 0xB, 0xC, 0xD, 0x105, 0x106, rng.randrange(256)]), rng.choice([0, 1, 2, 7, 8, 9, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x10000)]),
                    rng.choice([0, 1, 3, 8, 9, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x10000)]), rng.randrange(0x3FE), rng.choice([0, 0, 0, 1, rng.randrange(256)]), rng.randrange(256))
    c0, c1 = sorted(rng.sample(range(1, 6), 2)) if rng.random() < 0.8 else (rng.randrange(1, 6), rng.randrange(1, 6))
    r0, r1 = sorted(rng.sample(range(1, 4), 2)) if rng.random() < 0.8 else (rng.randrange(1, 4), rng.randrange(1, 4))
    put = {0xF872: rng.choice([0xC8, 0, 0, 0xC9]), 0xF873: rng.choice([0, 0, 0, 1]), 0xF874: rng.randrange(256)}
    answers = (rng.choice([0, 1, 1, 1]), rng.choice([0, 1, 1, 1]), [rng.choice([1, 1, 1, 0, 2]) for _ in range(80)])
    noise = [rng.choice([0, 0, 0x100, 0xFF00]) for _ in range(4)]                  # the routine reads the low bytes of the words pushed
    return printing((c0 | noise[0], c1 | noise[1]), (r0 | noise[2], r1 | noise[3]), answers, screen=screen_bytes(rng, rng.randrange(2)), put=put)


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('011D(n, pointer, flag): a flag whose low byte is not 0 sets bit n - 1 of the byte there (00D5)', *bits(3, 10, 1, 0x00))
named('011D: a flag whose low byte is 0 clears bit n - 1 (00F8)', *bits(3, 10, 0, 0xFF))
named('011D: a flag with only its high byte set clears', *bits(1, 10, 0x100, 0xFF))
named('011D: n above 8 changes nothing (the bit is above the byte)', *bits(9, 10, 1, 0x00))
named('07F6(string): the Pascal string cut to 0x50 characters goes to 24BC:06BE as a copy on the stack', *say(5, bytes(range(1, 0x60))))
named('07F6: a short string goes whole', *say(5, b'abc'))
named('0F16(pointer, maximum): keys 5 and 7 lower the selection while it is above 1', *move(5, 3, 8))
named('0F16: key 5 stops at 1', *move(7, 1, 8))
named('0F16: keys 6 and 8 raise it while it is below the maximum', *move(6, 3, 8))
named('0F16: key 8 stops at the maximum', *move(8, 8, 8))
named('0F16: keys 9 and 0xB give 1, keys 0xA and 0xC the maximum, other keys nothing', *move(9, 5, 8))
named('0F16: key 0xA gives the maximum', *move(0xA, 5, 8))
named('0F16: key 0xC gives the maximum', *move(0xC, 5, 8))
named('0F16: key 0xB gives 1', *move(0xB, 5, 8))
named('0F16: other keys change nothing', *move(1, 5, 8))
named('0F16: the key is the word DS:DE88: a high byte makes it another key', *move(5, 5, 8, high=1))
named('0869(first column, last column, first row, last row): the printer is asked ready (126D), the question put (06E5), the line end written (11E3 with DS:A32E, 2 bytes), then each cell of the rectangle as one byte (a byte outside 0x20 to 0x80 is a blank), each row ended by the line end, then DS:A330 (the page end); 0598 closes; the key word DS:DE88 is set to 0xCD',
      *printing((1, 2), (1, 2), (1, 1, [1] * 20)))
named('0869: DS:F872 equal to 0xC8 does nothing at all', *printing((1, 2), (1, 2), (1, 1, [1] * 20), put={0xF872: 0xC8, 0xF873: 0}))
named('0869: a printer that is not ready (126D answers 0) stops before the question', *printing((1, 2), (1, 2), (0, 1, [1] * 20)))
named('0869: a question answered 0 stops before anything is written', *printing((1, 2), (1, 2), (1, 0, [1] * 20)))
named('0869: a write that fails stops the writing and the failure message is shown (0702)', *printing((1, 3), (1, 3), (1, 1, [1, 1, 1, 0, 1, 1, 1])))
named('0869: a first column above the last writes no cells, a first row above the last writes no rows', *printing((3, 1), (1, 2), (1, 1, [1] * 20)))
named('0869: a first row above the last prints only the header and the page end', *printing((1, 2), (3, 1), (1, 1, [1] * 20)))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [random_case(rng) for _ in range(500)]
    edge = bytearray(0x1000)
    for i, v in enumerate((0x1F, 0x20, 0x21, 0x7F, 0x80, 0x81, 0xFF, 0)):
        edge[2 * i] = v                                                          # row 1, columns 1 to 8
    cases.append(printing((1, 8), (1, 1), (1, 1, [1] * 20), screen=bytes(edge)))
    for n in range(0, 20):
        for flag in (0, 1):
            cases.append(bits(n, 5, flag, 0xA5))
    for key in range(0, 14):
        for value, maximum in ((0, 5), (1, 5), (2, 5), (5, 5), (4, 5), (0x8000, 5), (0xFFFF, 5), (0x7FFF, 0xFFFF), (3, 0x8000), (0x8000, 0x8001)):
            cases.append(move(key, value, maximum))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, *c in (NAMED if named_ is None else named_):
        p = compare(*c, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, name, args, ds, regions, script in NAMED:
        want = machine(name, args, ds, regions, script)
        out.append({'claim': claim, 'routine': name, 'args': list(args),  'calls': [list(c) if not isinstance(c[-1], tuple) else [*c[:-1], list(c[-1])] for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T485', 'what': 'the calls to the stubs and the bytes written by 232A:011D, 07F6, 0869 and 0F16 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"][:2]}, the routine gives {new["calls"][:2]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p[:700])
    if problems:
        return 1
    print(f'T485 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
        RECORD.write_text(json.dumps(build_record(), separators=(',', ':')) + '\n')
        print('wrote', RECORD.name)
        return 0
    return check()


if __name__ == '__main__':
    sys.exit(main())
