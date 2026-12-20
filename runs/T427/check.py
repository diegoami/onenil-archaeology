#!/usr/bin/env python3
"""T427: the squad shuffle `1B55:6DE4`, the pick `1B55:6D04` and their wrapper `1B55:6E40`: the listing they are run from, the rule the finding states (`model.py`) and their machine code run by Unicorn (`pick_oracle.py`);
`232A:076D` (the random number) and `24BC:0259` (a chance of a byte) are stubbed and their answers scripted."""
import argparse
import hashlib
import importlib.util
import json
import random
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.dont_write_bytecode = True


def _load(name):
    spec = importlib.util.spec_from_file_location(f't427_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('pick_oracle')
WEEKS = _load('weeks')
MODEL = _load('model')
RECORD = HERE / 'pick-r0001.json'
WEEK_RECORD = HERE / 'weeks-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines); 232A:076D and 24BC:0259 are stubbed, the others run for real
    ('1B55', '6D04'): ('seg_1B55_10.asm', '4a74622efad1fd8061527659f5a730c195bee436801467ed8734dd60c8ad2924', 84),
    ('1B55', '6DE4'): ('seg_1B55_11.asm', 'ed253ce19c6517e7388fcbfa55a4872972d326dedff7707bedc50366d1dd8522', 38),
    ('1B55', '6E40'): ('seg_1B55_11.asm', '8ba6173773fbbadbf87ee2516d70a3bb43f8f6acf8d15165c23ff5ba6c726108', 26),
    ('232A', '00D5'): ('seg_232A_01.asm', '8303a230b77646efee3c5ff94bd762f57021d149001fcdaa6342ab1718d11f0e', 17),
    ('24BC', '01C2'): ('seg_24BC_01.asm', '9546986efc5bf9b8f7debc8f1ba67ffe3343121dbafcafcfe1b2b19eeb76738a', 36),
    ('24BC', '0203'): ('seg_24BC_01.asm', '1dcdffc96c9558704fe1a9a668a38237d25b99bb6ebbceda6302bec7cd5063da', 16),
}
CITED = [   # (file, address, the listing's text): every instruction of 1B55:6D04 and 6DE4
    ('seg_1B55_10.asm', '6D04', 'enter 0xa, 0'),
    ('seg_1B55_10.asm', '6D08', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_10.asm', '6D0D', 'jmp 0x6d12'),
    ('seg_1B55_10.asm', '6D0F', 'inc word ptr [bp - 2]'),
    ('seg_1B55_10.asm', '6D12', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_10.asm', '6D15', 'shl ax, 1'),
    ('seg_1B55_10.asm', '6D17', 'les di, ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6D1A', 'add di, ax'),
    ('seg_1B55_10.asm', '6D1C', 'cmp word ptr es:[di - 2], 0'),
    ('seg_1B55_10.asm', '6D21', 'jne 0x6d26'),
    ('seg_1B55_10.asm', '6D23', 'jmp 0x6dd7'),
    ('seg_1B55_10.asm', '6D26', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_10.asm', '6D29', 'cmp word ptr ss:[di - 2], 5'),
    ('seg_1B55_10.asm', '6D2E', 'jb 0x6d33'),
    ('seg_1B55_10.asm', '6D30', 'jmp 0x6dd7'),
    ('seg_1B55_10.asm', '6D33', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_10.asm', '6D36', 'shl ax, 1'),
    ('seg_1B55_10.asm', '6D38', 'les di, ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6D3B', 'add di, ax'),
    ('seg_1B55_10.asm', '6D3D', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_10.asm', '6D41', 'shl ax, 3'),
    ('seg_1B55_10.asm', '6D44', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_10.asm', '6D48', 'add di, ax'),
    ('seg_1B55_10.asm', '6D4A', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_10.asm', '6D4D', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_10.asm', '6D50', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_10.asm', '6D53', 'shl ax, 1'),
    ('seg_1B55_10.asm', '6D55', 'les di, ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6D58', 'add di, ax'),
    ('seg_1B55_10.asm', '6D5A', 'imul ax, word ptr es:[di - 2], 0xf'),
    ('seg_1B55_10.asm', '6D5F', 'les di, ptr [0xd7be]'),
    ('seg_1B55_10.asm', '6D63', 'add di, ax'),
    ('seg_1B55_10.asm', '6D65', 'mov word ptr [bp - 0xa], di'),
    ('seg_1B55_10.asm', '6D68', 'mov word ptr [bp - 8], es'),
    ('seg_1B55_10.asm', '6D6B', 'mov ax, word ptr [bp - 2]'),
    ('seg_1B55_10.asm', '6D6E', 'shl ax, 1'),
    ('seg_1B55_10.asm', '6D70', 'les di, ptr [bp + 6]'),
    ('seg_1B55_10.asm', '6D73', 'add di, ax'),
    ('seg_1B55_10.asm', '6D75', 'mov ax, word ptr es:[di - 2]'),
    ('seg_1B55_10.asm', '6D79', 'les di, ptr [0xd7ae]'),
    ('seg_1B55_10.asm', '6D7D', 'add di, ax'),
    ('seg_1B55_10.asm', '6D7F', 'mov al, byte ptr es:[di]'),
    ('seg_1B55_10.asm', '6D82', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_10.asm', '6D85', 'cmp al, byte ptr ss:[di - 5]'),
    ('seg_1B55_10.asm', '6D89', 'je 0x6dd7'),
    ('seg_1B55_10.asm', '6D8B', 'push 0x64'),
    ('seg_1B55_10.asm', '6D8D', 'call far 232A:076D'),
    ('seg_1B55_10.asm', '6D92', 'add ax, 0xb4'),
    ('seg_1B55_10.asm', '6D95', 'mov dx, ax'),
    ('seg_1B55_10.asm', '6D97', 'les di, ptr [bp - 6]'),
    ('seg_1B55_10.asm', '6D9A', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_10.asm', '6D9E', 'xor ah, ah'),
    ('seg_1B55_10.asm', '6DA0', 'cmp ax, dx'),
    ('seg_1B55_10.asm', '6DA2', 'jle 0x6dd7'),
    ('seg_1B55_10.asm', '6DA4', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_10.asm', '6DA7', 'cmp byte ptr es:[di + 8], 0'),
    ('seg_1B55_10.asm', '6DAC', 'jle 0x6dd7'),
    ('seg_1B55_10.asm', '6DAE', 'push 1'),
    ('seg_1B55_10.asm', '6DB0', 'mov al, byte ptr es:[di + 0xb]'),
    ('seg_1B55_10.asm', '6DB4', 'xor ah, ah'),
    ('seg_1B55_10.asm', '6DB6', 'push ax'),
    ('seg_1B55_10.asm', '6DB7', 'call far 24BC:0259'),
    ('seg_1B55_10.asm', '6DBC', 'or al, al'),
    ('seg_1B55_10.asm', '6DBE', 'je 0x6dd7'),
    ('seg_1B55_10.asm', '6DC0', 'push 2'),
    ('seg_1B55_10.asm', '6DC2', 'les di, ptr [bp - 0xa]'),
    ('seg_1B55_10.asm', '6DC5', 'add di, 0xb'),
    ('seg_1B55_10.asm', '6DC9', 'push es'),
    ('seg_1B55_10.asm', '6DCA', 'push di'),
    ('seg_1B55_10.asm', '6DCB', 'call far 232A:00D5'),
    ('seg_1B55_10.asm', '6DD0', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_10.asm', '6DD3', 'inc word ptr ss:[di - 2]'),
    ('seg_1B55_10.asm', '6DD7', 'cmp word ptr [bp - 2], 0x14'),
    ('seg_1B55_10.asm', '6DDB', 'je 0x6de0'),
    ('seg_1B55_10.asm', '6DDD', 'jmp 0x6d0f'),
    ('seg_1B55_10.asm', '6DE0', 'leave'),
    ('seg_1B55_10.asm', '6DE1', 'ret 6'),
    ('seg_1B55_11.asm', '6DE4', 'enter 2, 0'),
    ('seg_1B55_11.asm', '6DE8', 'les di, ptr [bp + 6]'),
    ('seg_1B55_11.asm', '6DEB', 'push es'),
    ('seg_1B55_11.asm', '6DEC', 'push di'),
    ('seg_1B55_11.asm', '6DED', 'mov di, word ptr [bp + 4]'),
    ('seg_1B55_11.asm', '6DF0', 'add di, 0xffd2'),
    ('seg_1B55_11.asm', '6DF4', 'push ss'),
    ('seg_1B55_11.asm', '6DF5', 'push di'),
    ('seg_1B55_11.asm', '6DF6', 'push 0x28'),
    ('seg_1B55_11.asm', '6DF8', 'call far 24BC:01C2'),
    ('seg_1B55_11.asm', '6DFD', 'mov word ptr [bp - 2], 1'),
    ('seg_1B55_11.asm', '6E02', 'jmp 0x6e07'),
    ('seg_1B55_11.asm', '6E04', 'inc word ptr [bp - 2]'),
    ('seg_1B55_11.asm', '6E07', 'push 0x14'),
    ('seg_1B55_11.asm', '6E09', 'call far 232A:076D'),
    ('seg_1B55_11.asm', '6E0E', 'shl ax, 1'),
    ('seg_1B55_11.asm', '6E10', 'les di, ptr [bp + 6]'),
    ('seg_1B55_11.asm', '6E13', 'add di, ax'),
    ('seg_1B55_11.asm', '6E15', 'add di, 0xfffe'),
    ('seg_1B55_11.asm', '6E19', 'push es'),
    ('seg_1B55_11.asm', '6E1A', 'push di'),
    ('seg_1B55_11.asm', '6E1B', 'push 0x14'),
    ('seg_1B55_11.asm', '6E1D', 'call far 232A:076D'),
    ('seg_1B55_11.asm', '6E22', 'shl ax, 1'),
    ('seg_1B55_11.asm', '6E24', 'les di, ptr [bp + 6]'),
    ('seg_1B55_11.asm', '6E27', 'add di, ax'),
    ('seg_1B55_11.asm', '6E29', 'add di, 0xfffe'),
    ('seg_1B55_11.asm', '6E2D', 'push es'),
    ('seg_1B55_11.asm', '6E2E', 'push di'),
    ('seg_1B55_11.asm', '6E2F', 'push 2'),
    ('seg_1B55_11.asm', '6E31', 'call far 24BC:0203'),
    ('seg_1B55_11.asm', '6E36', 'cmp word ptr [bp - 2], 0xa'),
    ('seg_1B55_11.asm', '6E3A', 'jne 0x6e04'),
    ('seg_1B55_11.asm', '6E3C', 'leave'),
    ('seg_1B55_11.asm', '6E3D', 'ret 6'),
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


CALL_SITES = {      # the pattern of the operand (a near call to a target below the caller's offset is listed wrapped), the call sites
    '6D04': ('call 0x(?:6d04|16d04|ffff6d04)\\b', [('seg_1B55_11.asm', '6E58')]),
    '6DE4': ('call 0x(?:6de4|16de4|ffff6de4)\\b', [('seg_1B55_11.asm', '6E4C')]),
    '6E40': ('call 0x(?:6e40|16e40|ffff6e40)\\b', [('seg_1B55_11.asm', '6EC0'), ('seg_1B55_11.asm', '6ED4')]),
    '6E74': ('call far 1B55:6E74\\b', [('seg_01EF_07.asm', '4E70')]),
}
OPERAND = re.compile(r'^([0-9A-F]{4})  (?:[0-9A-F]{2} )+\s*(.*)$')


def caller_problems(sites=None):
    """Every instruction of the listing whose operand names the routine: exactly the call sites the finding states (none is a jump or a pointer)."""
    problems = []
    for name, (pattern, expected) in (CALL_SITES if sites is None else sites).items():
        found = []
        for path in sorted(CODE.glob('seg_*.asm')):
            for line in path.read_text().splitlines():
                m = OPERAND.match(line)
                if m and re.search(pattern, m.group(2)):
                    found.append((path.name, m.group(1)))
        if sorted(found) != sorted(expected):
            problems.append(f'{name}: the call sites are {found}, the finding says {expected}')
    return problems


FUZZ = [(1, 200)]
IDS = [j | h for j in range(0, 26) for h in (0, 0x100)]
KINDS = ('shuffle', 'pick', 'wrapper')


def case(kind, rng):
    ids = IDS[1:]
    arr = b''.join((rng.choice([0, 0] + ids) | rng.choice([0, 0, 0, 0x100])).to_bytes(2, 'little') for _ in range(20))
    p8 = {k: bytes([3, 20, 0, 0, rng.choice([0, 100, 200, 250, 255, rng.randrange(256)]), 0, 0, 0]) for k in IDS}
    p15 = {k: bytes(rng.randrange(256) if i != 8 else rng.choice([0, 1, 5, 0x7F, 0x80, 0xFF]) for i in range(15)) for k in IDS}
    tab = {k: bytes([rng.choice([1, 2, 3])]) for k in IDS}
    state = {'array': arr, 'p8': p8, 'p15': p15, 'bytes': tab, 'key': rng.choice([1, 2, 3]), 'count': rng.choice([0, 0, 0, 1, 3, 4, 5, 6])}
    values = {'random': [rng.randrange(1, 21) for _ in range(20)] + [rng.randrange(1, 101) for _ in range(60)], 'count': [rng.choice([0, 1, 2, 0x100, 0xFF01]) for _ in range(60)]}
    return kind, state, values


def machine_values(kind, values):
    """The queue the machine code reads: 232A:076D and 24BC:0259 in the order asked (one queue per stub)."""
    return {k: list(v) for k, v in values.items()}


def run_machine(kind, state, values):
    v = machine_values(kind, values)
    return getattr(ORACLE, kind if kind != 'pick' else 'pick')(state, v)


def run_model(kind, state, values, model=MODEL):
    v = machine_values(kind, values)
    return getattr(model, kind)(state, v)


def problems_of(kind, state, values, model=MODEL, label='', out=None):
    out = run_machine(kind, state, values) if out is None else out
    if 'error' in out:
        return [f'{label}: the machine stopped: {out["error"]}']
    try:
        events, arr, count, p15, backup = run_model(kind, state, values, model)
    except Exception as error:
        return [f'{label}: the model failed: {error!r}']
    problems = []
    got = [(n, (w[0] & 0xFF, w[1]) if n == 'count' else tuple(w)) for n, w in out['events']]
    if got != events:
        problems.append(f'{label}: events {got[:4]}... != model {events[:4]}...')
    if out['array'] != arr:
        problems.append(f'{label}: the array is {out["array"].hex()}, the model says {arr.hex()}')
    if out['count'] != count:
        problems.append(f'{label}: the count is {out["count"]}, the model says {count}')
    for k, rec in p15.items():
        if out['p15'][15 * k:15 * k + 15] != rec:
            problems.append(f'{label}: p15[{k}] is {out["p15"][15 * k:15 * k + 15].hex()}, the model says {rec.hex()}')
            break
    if backup is not None and out['saved'] != backup:
        problems.append(f'{label}: the backup is {out["saved"].hex()}, the model says {backup.hex()}')
    return problems


_MACHINE = {}


def all_problems(model=MODEL, cases=None):
    problems = []
    given = cases is not None
    cases = cases if given else [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    for n, (kind, state, values) in enumerate(cases):
        if not given and n not in _MACHINE:
            _MACHINE[n] = run_machine(kind, state, values)
        problems += problems_of(kind, state, values, model, f'case {n} ({kind})', None if given else _MACHINE[n])
    return problems


def named(kind, **kw):
    """A hand-made state: the array of the players 1..20, every one of age 20 with p8[4] `s4`, p15[8] `p8`, the set byte 0x10, the byte table 1 and the caller's byte `key`."""
    _, state, values = case(kind, random.Random(1))
    state['array'] = b''.join(k.to_bytes(2, 'little') for k in range(1, 21)) if not kw.get('zero') else bytes(40)
    for k in IDS:
        state['p8'][k] = bytes([3, 20, 0, 0, kw.get('s4', 255), 0, 0, 0])
        state['p15'][k] = bytes([0] * 8 + [kw.get('s8', 5), 0, 0, 0x10, 0, 0, 0])
        state['bytes'][k] = bytes([kw.get('club', 1)])
    state['key'] = kw.get('key', 2)
    state['count'] = kw.get('count', 0)
    values['random'] = [kw.get('rand', 1)] * 80
    values['count'] = [kw.get('chance', 1)] * 60
    return kind, state, values


CLAIMS = [      # (name, kind, the arguments of `named`, the number of calls by name)
    ('the shuffle makes 20 random calls and no count call', 'shuffle', {}, {'random': 20, 'count': 0}),
    ('the pick of a full 20-player array whose players all pass makes 5 picks: 5 random and 5 count calls', 'pick', {}, {'random': 5, 'count': 5}),
    ('a player whose byte is the caller\'s key is not drawn for', 'pick', {'club': 2, 'key': 2}, {'random': 0, 'count': 0}),
    ('a player with p8[4] at most 180 + the draw fails the first test: one draw each, no chance call', 'pick', {'s4': 0}, {'random': 20, 'count': 0}),
    ('a player with p15[8] not above 0 (signed) makes no chance call', 'pick', {'s8': 0x80}, {'random': 20, 'count': 0}),
    ('a chance 0 picks nobody: 20 draws and 20 chance calls', 'pick', {'chance': 0}, {'random': 20, 'count': 20}),
    ('with the caller\'s count at 5 the pick draws nothing', 'pick', {'count': 5}, {'random': 0, 'count': 0}),
    ('an empty array draws nothing', 'pick', {'zero': 1}, {'random': 0, 'count': 0}),
    ('the wrapper is 20 shuffle draws, then the pick', 'wrapper', {}, {'random': 25, 'count': 5}),
]


def claim_problems(model=MODEL):
    problems = []
    for name, kind, kw, expect in CLAIMS:
        kind, state, values = named(kind, **kw)
        out = run_machine(kind, state, values)
        got = [e[0] for e in out['events']]
        for what, n in expect.items():
            if got.count(what) != n:
                problems.append(f'{name}: the machine code makes {got.count(what)} {what} calls, the claim is {n}')
        events = run_model(kind, state, values, model)[0]
        if [e[0] for e in events] != got:
            problems.append(f'{name}: the model calls differ from the machine code')
        problems += problems_of(kind, state, values, model, name)
    return problems


# ---- the weeks: why a week of class 3 draws less (the guard `0AB9:ECDB`) -------------------------------------------------------------------------------------------------------------------

WEEK_CITED = [  # (file, address, the listing's text): the week advance calls the matchday loop with the week; the matchday loop's rest block is skipped when the week's class is not 0
    ('seg_01EF_07.asm', '4D2D', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_01EF_07.asm', '4D5B', 'mov al, byte ptr es:[di]'),
    ('seg_01EF_07.asm', '4D61', 'call far 0AB9:EAB6'),
    ('seg_0AB9_22.asm', 'ECD8', 'mov di, word ptr [bp + 6]'),
    ('seg_0AB9_22.asm', 'ECDB', 'cmp byte ptr [di - 0x5d96], 0'),
    ('seg_0AB9_22.asm', 'ECE0', 'je 0xece5'),
    ('seg_0AB9_22.asm', 'ECE2', 'jmp 0xed62'),
    ('seg_0AB9_22.asm', 'ECE5', 'call 0x9840'),
    ('seg_0AB9_22.asm', 'ECE8', 'mov word ptr [bp - 2], 0x51'),
    ('seg_0AB9_22.asm', 'ED16', 'cmp byte ptr es:[di + 1], 0'),
    ('seg_0AB9_22.asm', 'ED1B', 'jne 0xed5b'),
    ('seg_0AB9_22.asm', 'ED1F', 'call far 232A:076D'),
    ('seg_0AB9_22.asm', 'ED2A', 'call far 232A:076D'),
    ('seg_0AB9_22.asm', 'ED56', 'call far 1998:1897'),
    ('seg_0AB9_22.asm', 'ED5B', 'cmp word ptr [bp - 2], 0xb0'),
    ('seg_0AB9_22.asm', 'ED60', 'jne 0xecef'),
    ('seg_0AB9_22.asm', 'ED62', 'cmp byte ptr [0xd084], 0'),
    ('seg_01EF_07.asm', '4E69', 'idiv cx'),
    ('seg_01EF_07.asm', '4E6E', 'jne 0x4e75'),
    ('seg_01EF_07.asm', '4E70', 'call far 1B55:6E74'),
]
WEEK_SITES = {
    '9840': ('call 0x(?:9840|19840|ffff9840)\\b', [('seg_0AB9_22.asm', 'ECE5')]),
    'EAB6': ('call far 0AB9:EAB6\\b', [('seg_01EF_07.asm', '4D61')]),
}
WEEK_RECORDED = tuple(range(1, 12))


def week_row_problems(rows, classes=None):
    """The claims over the weeks' rows (`weeks.week_rows`): the class is the table's; the rest block (the squad pass over the clubs without a match, the events pass) runs in the weeks of class 0 and in no other;
    the shuffle draws 40 times (two 20-player lists of the one human club) in the weeks that are multiples of 6 and never otherwise, the pick at most 40."""
    classes = WEEKS.classes() if classes is None else classes
    problems = []
    for w, row in rows.items():
        w = int(w)
        if row['class'] != classes[w]:
            problems.append(f'week {w}: the class {row["class"]} is not the table\'s {classes[w]}')
        if (row['class'] == 0) != (row['rest'] > 0):
            problems.append(f'week {w}: class {row["class"]} and {row["rest"]} rest-block draws')
        if (row['class'] == 0) != (row['events'] > 0):
            problems.append(f'week {w}: class {row["class"]} and {row["events"]} events-pass draws')
        if row['shuffle'] != (40 if w % 6 == 0 else 0):
            problems.append(f'week {w}: {row["shuffle"]} shuffle draws')
        if not 0 <= row['pick'] <= (40 if w % 6 == 0 else 0):
            problems.append(f'week {w}: {row["pick"]} pick draws')
    return problems


def week_problems(record=None, derive=True):
    record = json.loads(WEEK_RECORD.read_text()) if record is None else record
    problems = listing_problems(pins={}, cited=WEEK_CITED) + caller_problems(WEEK_SITES)
    if record['classes'] != WEEKS.classes() or sorted(record['rows'], key=int) != [str(w) for w in WEEK_RECORDED]:
        problems.append('the record\'s class table or weeks are not the code\'s')
    problems += week_row_problems(record['rows'])
    if derive and all((WEEKS.CAPTURES / f'week-{w:02d}.json.gz').exists() for w in WEEK_RECORDED):
        fresh = WEEKS.week_rows(WEEK_RECORDED)
        if fresh != record['rows']:
            problems.append('the capture gives other rows than the record')
    return problems


def build_week_record():
    rows = WEEKS.week_rows(WEEK_RECORDED)
    return {'schema': 'pick-weeks/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(), 'source': 'T431 captures (weeks 1-11, Watch match off)',
            'classes': WEEKS.classes(), 'rows': rows}


def build_record():
    cases = [case(kind, random.Random(seed * 7919 + i * 3 + n)) for seed, count in FUZZ for i in range(count) for n, kind in enumerate(KINDS)]
    counts = {k: 0 for k in KINDS}
    hist = {'picks made': 0, 'cases with a pick': 0, 'cases that stopped at 5': 0, 'shuffles that moved a word': 0}
    for kind, state, values in cases:
        counts[kind] += 1
        events, arr, count, p15, backup = run_model(kind, state, values)
        if kind != 'shuffle':
            made = count - state['count']
            hist['picks made'] += made
            hist['cases with a pick'] += int(made > 0)
            hist['cases that stopped at 5'] += int(count == 5 and state['count'] < 5)
        else:
            hist['shuffles that moved a word'] += int(arr != state['array'])
    return {'schema': 'pick/1', 'code_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'routines': [f'{seg}:{addr}' for seg, addr in PINS], 'fuzz': [list(f) for f in FUZZ], 'cases': counts, 'reached': hist,
            'call_sites': {k: [f'{n} {a}' for n, a in v[1]] for k, v in CALL_SITES.items()}}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    fresh = build_record()
    return [f'{k}: {record.get(k)!r} != {fresh[k]!r}' for k in fresh if k != 'code_commit' and record.get(k) != fresh[k]]


def check():
    problems = listing_problems() + caller_problems() + all_problems() + claim_problems() + record_problems() + week_problems()
    if problems:
        raise SystemExit('T427 FAILED:\n' + '\n'.join(problems[:20]))
    rec = json.loads(RECORD.read_text())
    print(f'T427 ok: {len(PINS)} routines pinned, {len(CITED)} instructions cited, the call sites as stated, random cases against the machine code {rec["cases"]} (reached {rec["reached"]}), {len(CLAIMS)} named claims, the record; {len(WEEK_CITED)} instructions of the week guard cited, weeks {WEEK_RECORDED[0]}-{WEEK_RECORDED[-1]} by their class')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    p.add_argument('--record', action='store_true')
    p.add_argument('--record-weeks', action='store_true')
    a = p.parse_args()
    if a.record_weeks:
        if WEEK_RECORD.exists():
            raise SystemExit(f'{WEEK_RECORD} exists: records are never overwritten')
        WEEK_RECORD.write_text(json.dumps(build_week_record(), indent=1) + '\n')
    if a.record:
        if RECORD.exists():
            raise SystemExit(f'{RECORD} exists: records are never overwritten')
        RECORD.write_text(json.dumps(build_record(), indent=1) + '\n')
    if a.check:
        check()


if __name__ == '__main__':
    main()
