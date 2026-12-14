#!/usr/bin/env python3
"""T258: the Insert key, `1B55:3108` (with the stepper `232A:0EC4`, `24BC:048C`, `042B`): the listing it is run from, the rule the finding states (`model.py`) and the routine's own machine code run by Unicorn (`oracle.py`).

    python3 runs/T258/check.py --check       the listing (digests of the routines, the decisive instructions, the four places that take the key), the rule against the machine code on
                                             the named cases and on every starting value of the view byte with several key words
    python3 runs/T258/check.py --record      write insert-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
"""
import argparse
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't258_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'insert-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '3108'): ('seg_1B55_05.asm', 'f118bc77997ff50298117e6e66c29226d4b2e567047faf3c382f804841c9dacd', 11),
    ('232A', '0EC4'): ('seg_232A_02.asm', '35d965a4fddc6534759254df25363ec668958a0ee76bb90383aad54d6bb8aeac', 43),
    ('232A', '0E60'): ('seg_232A_02.asm', '71f1842805544a7ad3d1968cdc84c5551c59be317304e2845109e681d4e7bdea', 50),
    ('24BC', '048C'): ('seg_24BC_01.asm', '98b066eeb6e1f1a17508e8e6e64b48af62407cf7bbb68c57de7fe5315f54e183', 23),
    ('24BC', '042B'): ('seg_24BC_01.asm', '52cec5350fabdd9bc3ed59c7bb309b24a977dbefaf508f2f6ddd1a409a68ef7e', 43),
}
CITED = [   # (file, address, the listing's text): the sites the finding's rule rests on
    ('seg_1B55_05.asm', '3108', 'push bp'),
    ('seg_1B55_05.asm', '310B', 'mov byte ptr [0xde88], 6'),
    ('seg_1B55_05.asm', '3110', 'mov di, 0xd90'),
    ('seg_1B55_05.asm', '3117', 'call far 232A:0EC4'),
    ('seg_1B55_05.asm', '311C', 'leave'),
    ('seg_1B55_05.asm', '311D', 'retf'),
    ('seg_232A_02.asm', '0EC4', 'push bp'),
    ('seg_232A_02.asm', '0EC7', 'mov ax, word ptr [0xde88]'),
    ('seg_232A_02.asm', '0ECA', 'cmp ax, 5'),
    ('seg_232A_02.asm', '0ECD', 'je 0xed4'),
    ('seg_232A_02.asm', '0ED2', 'jne 0xee8'),
    ('seg_232A_02.asm', '0EE8', 'cmp ax, 6'),
    ('seg_232A_02.asm', '0EEB', 'je 0xef2'),
    ('seg_232A_02.asm', '0EF0', 'jne 0xf06'),
    ('seg_232A_02.asm', '0EF2', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0EF6', 'push di'),
    ('seg_232A_02.asm', '0EF9', 'mov al, byte ptr [bp + 6]'),
    ('seg_232A_02.asm', '0EFC', 'push ax'),
    ('seg_232A_02.asm', '0EFD', 'push 1'),
    ('seg_232A_02.asm', '0EFF', 'call far 24BC:048C'),
    ('seg_232A_02.asm', '0F06', 'les di, ptr [bp + 8]'),
    ('seg_232A_02.asm', '0F0F', 'call 0xe60'),
    ('seg_232A_02.asm', '0F13', 'retf 6'),
    ('seg_24BC_01.asm', '048C', 'enter 2, 0'),
    ('seg_24BC_01.asm', '0490', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0493', 'mov al, byte ptr es:[di]'),
    ('seg_24BC_01.asm', '0498', 'mov word ptr [bp - 2], ax'),
    ('seg_24BC_01.asm', '04A0', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '04A6', 'mov al, byte ptr [bp + 8]'),
    ('seg_24BC_01.asm', '04AC', 'push word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '04B0', 'call 0x42b'),
    ('seg_24BC_01.asm', '04B3', 'mov al, byte ptr [bp - 2]'),
    ('seg_24BC_01.asm', '04B6', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '04BC', 'leave'),
    ('seg_24BC_01.asm', '042B', 'push bp'),
    ('seg_24BC_01.asm', '042E', 'cmp word ptr [bp + 6], 0'),
    ('seg_24BC_01.asm', '0432', 'jle 0x45f'),
    ('seg_24BC_01.asm', '0434', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0437', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '043A', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '043D', 'cmp ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0440', 'jg 0x44a'),
    ('seg_24BC_01.asm', '0442', 'mov ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0445', 'add word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '044A', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '044D', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '0450', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0453', 'sub ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0456', 'add ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0459', 'dec ax'),
    ('seg_24BC_01.asm', '045A', 'mov word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '045F', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0462', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '0465', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '0468', 'cmp ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '046B', 'jl 0x475'),
    ('seg_24BC_01.asm', '0475', 'les di, ptr [bp + 0xc]'),
    ('seg_24BC_01.asm', '0478', 'mov ax, word ptr es:[di]'),
    ('seg_24BC_01.asm', '047B', 'add ax, word ptr [bp + 6]'),
    ('seg_24BC_01.asm', '047E', 'add ax, word ptr [bp + 8]'),
    ('seg_24BC_01.asm', '0481', 'sub ax, word ptr [bp + 0xa]'),
    ('seg_24BC_01.asm', '0484', 'inc ax'),
    ('seg_24BC_01.asm', '0485', 'mov word ptr es:[di], ax'),
    ('seg_24BC_01.asm', '0489', 'retf 0xa'),
    ('seg_0006_01.asm', '07C3', 'cmp byte ptr [bp + 6], 2'),
    ('seg_0006_01.asm', '07CD', 'mov al, byte ptr [bp + 6]'),
    ('seg_0006_01.asm', '07D0', 'cmp al, 1'),
    ('seg_0006_01.asm', '07D2', 'jbe 0x7e0'),
    ('seg_0006_01.asm', '07D4', 'cmp al, 4'),
    ('seg_0006_01.asm', '07D6', 'jb 0x7dc'),
    ('seg_0006_01.asm', '07D8', 'cmp al, 5'),
    ('seg_0006_01.asm', '07DA', 'jbe 0x7e0'),
    ('seg_0006_01.asm', '07DC', 'mov al, 0'),
    ('seg_0006_01.asm', '07E0', 'mov al, 1'),
    ('seg_0006_01.asm', '07E2', 'mov byte ptr [bp - 2], al'),
    ('seg_0006_01.asm', '086D', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0006_01.asm', '0871', 'je 0x895'),
    ('seg_0006_01.asm', '0A16', 'cmp al, 0xd'),
    ('seg_0006_01.asm', '0A18', 'jne 0xa27'),
    ('seg_0006_01.asm', '0A1A', 'cmp byte ptr [bp - 2], 0'),
    ('seg_0006_01.asm', '0A1E', 'je 0xa25'),
    ('seg_0006_01.asm', '0A20', 'call far 1B55:3108'),
    ('seg_0006_03.asm', '1CAD', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0006_03.asm', '1CB2', 'jne 0x1cbc'),
    ('seg_0006_03.asm', '1CB4', 'call far 1B55:3108'),
    ('seg_0006_02.asm', '1623', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0006_02.asm', '1628', 'jne 0x1631'),
    ('seg_0006_02.asm', '162A', 'call far 1B55:3108'),
    ('seg_0AB9_20.asm', 'D833', 'cmp byte ptr [0xde88], 0xd'),
    ('seg_0AB9_20.asm', 'D838', 'jne 0xd842'),
    ('seg_0AB9_20.asm', 'D83A', 'call far 1B55:3108'),
]
CLAIMS = [  # (name, the view byte before, the key word's high byte, the view byte after)
    ('view 1 goes to 2', 1, 0, 2),
    ('view 2 goes to 3', 2, 0, 3),
    ('view 3 wraps to 1', 3, 0, 1),
    ('0 (no view yet) goes to 1', 0, 0, 1),
    ('a value above 3 is not brought back to the cycle: 4 goes to 2', 4, 0, 2),
    ('5 goes to 3', 5, 0, 3),
    ('6 goes to 4, up to the byte', 6, 0, 4),
    ('255 goes to 253', 255, 0, 253),
    ('a key word with a high byte is none of the stepper\'s keys: nothing', 2, 1, 2),
    ('the wrap needs the word 6 too', 3, 0xFF, 3),
]
KEYS = [0, 1, 5, 6, 0xD, 0xFF]              # the byte `DS:DE88` before the call: the routine overwrites it with 6
HIGH = [0, 1, 2, 0x80, 0xFF]                # the byte after it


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


INSERT = []


def machine(view, key=0xD, high=0):
    if not INSERT:
        INSERT.append(ORACLE.Insert())
    return INSERT[0].press(view, key, high)


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on (view, key byte, key high byte)."""
    if cases is None:
        cases = [(v, k, h) for h in HIGH for k in KEYS for v in range(256)]
    problems = []
    for view, key, high in cases:
        r = machine(view, key, high)
        if 'error' in r:
            problems.append(f'view {view}: {r["error"]}')
            continue
        want = {'view': model.insert_view(view, high), 'key': model.KEY_AFTER, 'key_high': high, 'sp': 0xFFF0}
        if r != want:
            problems.append(f'view {view}, key {key:#x}, high {high:#x}: the routine leaves {r}, the rule {want}')
    return problems


def claim_problems(claims=None, model=MODEL):
    problems = []
    for name, view, high, after in (CLAIMS if claims is None else claims):
        for who, got in (('machine code', machine(view, 0xD, high).get('view')), ('rule', model.insert_view(view, high))):
            if got != after:
                problems.append(f'{name}: {who} gives {got}, the claim {after}')
    return problems


def build_record():
    rows = []
    for name, view, high, after in CLAIMS:
        r = machine(view, 0xD, high)
        rows.append({'claim': name, 'view_before': view, 'key_high_byte': high, 'view_after': r['view'], 'key_after': r['key']})
    return {'task': 'T258', 'what': 'DS:0D90 and DS:DE88 after 1B55:3108, run as machine code from the listing bytes', 'cases': rows}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = build_record()
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old}, the routine gives {new}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the claims differ in number')
    return problems


def check():
    problems = listing_problems() + claim_problems() + comparison_problems() + record_problems()
    for p in problems:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T258 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(CLAIMS)} claims, '
          f'{len(HIGH) * len(KEYS) * 256} runs against the rule, {len(json.loads(RECORD.read_text())["cases"])} recorded cases')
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
