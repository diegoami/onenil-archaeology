#!/usr/bin/env python3
"""T481: the player-club gate `1B55:7B19` and the message routine `232A:0098`: the listings they are run from, the rules (`model.py`) and the routines' machine code.

    python3 runs/T481/check.py --check       the listing (digests of the routines, every instruction of both), the rules against the machine code on the named calls,
                                             on seeded random states and on the boundary calls (the answer, the calls to the stubs, the data segment, the regions, the stack)
    python3 runs/T481/check.py --record      write gate-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't481_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'gate-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('1B55', '7B19'): ('seg_1B55_12.asm', 'f9544d08f1f987391e1c07cfe5b48b8c2016a82aab63c80892df2bfcf6ae7f9e', 29),
    ('232A', '0098'): ('seg_232A_01.asm', '7ede5d1774ea0c58b162ddf15def4034dc1f85f0c2398edc0c597331e35ab642', 30),
}
CITED = [   # (file, address, the listing's text): every instruction of 7B19 and of 0098
    ('seg_1B55_12.asm', '7B19', 'enter 0xa, 0'),
    ('seg_1B55_12.asm', '7B1D', 'mov ax, word ptr [bp + 8]'),
    ('seg_1B55_12.asm', '7B20', 'shl ax, 3'),
    ('seg_1B55_12.asm', '7B23', 'les di, ptr [0xd7ba]'),
    ('seg_1B55_12.asm', '7B27', 'add di, ax'),
    ('seg_1B55_12.asm', '7B29', 'mov word ptr [bp - 6], di'),
    ('seg_1B55_12.asm', '7B2C', 'mov word ptr [bp - 4], es'),
    ('seg_1B55_12.asm', '7B2F', 'imul ax, word ptr [bp + 6], 0x3e'),
    ('seg_1B55_12.asm', '7B33', 'les di, ptr [0xd7c2]'),
    ('seg_1B55_12.asm', '7B37', 'add di, ax'),
    ('seg_1B55_12.asm', '7B39', 'add di, 0xffc2'),
    ('seg_1B55_12.asm', '7B3D', 'push word ptr [bp + 6]'),
    ('seg_1B55_12.asm', '7B40', 'push cs'),
    ('seg_1B55_12.asm', '7B41', 'call 0x265b'),
    ('seg_1B55_12.asm', '7B44', 'mov dx, ax'),
    ('seg_1B55_12.asm', '7B46', 'les di, ptr [bp - 6]'),
    ('seg_1B55_12.asm', '7B49', 'mov al, byte ptr es:[di + 4]'),
    ('seg_1B55_12.asm', '7B4D', 'xor ah, ah'),
    ('seg_1B55_12.asm', '7B4F', 'add ax, 0xffb0'),
    ('seg_1B55_12.asm', '7B52', 'cmp ax, dx'),
    ('seg_1B55_12.asm', '7B54', 'mov al, 0'),
    ('seg_1B55_12.asm', '7B56', 'jle 0x7b59'),
    ('seg_1B55_12.asm', '7B58', 'inc ax'),
    ('seg_1B55_12.asm', '7B59', 'mov byte ptr [bp - 1], al'),
    ('seg_1B55_12.asm', '7B5C', 'mov al, byte ptr [bp - 1]'),
    ('seg_1B55_12.asm', '7B5F', 'leave'),
    ('seg_1B55_12.asm', '7B60', 'retf 4'),
    ('seg_232A_01.asm', '0098', 'enter 0x52, 0'),
    ('seg_232A_01.asm', '009C', 'mov bx, ss'),
    ('seg_232A_01.asm', '009E', 'mov es, bx'),
    ('seg_232A_01.asm', '00A0', 'mov bx, ds'),
    ('seg_232A_01.asm', '00A2', 'cld'),
    ('seg_232A_01.asm', '00A3', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00A6', 'lds si, ptr [bp + 6]'),
    ('seg_232A_01.asm', '00A9', 'lodsb al, byte ptr [si]'),
    ('seg_232A_01.asm', '00AA', 'cmp al, 0x50'),
    ('seg_232A_01.asm', '00AC', 'jb 0xb0'),
    ('seg_232A_01.asm', '00AE', 'mov al, 0x50'),
    ('seg_232A_01.asm', '00B0', 'stosb byte ptr es:[di], al'),
    ('seg_232A_01.asm', '00B1', 'xchg cx, ax'),
    ('seg_232A_01.asm', '00B2', 'xor ch, ch'),
    ('seg_232A_01.asm', '00B4', 'rep movsb byte ptr es:[di], byte ptr [si]'),
    ('seg_232A_01.asm', '00B6', 'mov ds, bx'),
    ('seg_232A_01.asm', '00B8', 'mov al, byte ptr [bp + 0xa]'),
    ('seg_232A_01.asm', '00BB', 'mov byte ptr [bp - 1], al'),
    ('seg_232A_01.asm', '00BE', 'cmp byte ptr [bp + 0xa], 0'),
    ('seg_232A_01.asm', '00C2', 'je 0xce'),
    ('seg_232A_01.asm', '00C4', 'lea di, [bp - 0x52]'),
    ('seg_232A_01.asm', '00C7', 'push ss'),
    ('seg_232A_01.asm', '00C8', 'push di'),
    ('seg_232A_01.asm', '00C9', 'call far 24BC:0702'),
    ('seg_232A_01.asm', '00CE', 'mov al, byte ptr [bp - 1]'),
    ('seg_232A_01.asm', '00D1', 'leave'),
    ('seg_232A_01.asm', '00D2', 'retf 6'),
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
    if want['calls'] != calls or want['ds'] != d2 or want['regions'] != r2 or not want['balanced'] or want['ax'] & (0xFFFF if name == '7B19' else 0xFF) != answer:
        return f'{name}{args}: the routine gives calls {want["calls"]}, the rule {calls}; answer {want["ax"]:#x}, the rule {answer}; data segment {want["ds"] == d2} regions {want["regions"] == r2} stack {want["balanced"]}'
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

def make(name, args, players=None, message=None, script=None, put=None):
    ds = base_ds()
    for at, v in (put or {}).items():
        ds[at] = v
    regions = {'players': bytes(players or b''), 'message': bytes(message or b'')}
    return name, tuple(args), bytes(ds), regions, {k: list(v) for k, v in (script or {}).items()}


def gate(player, club, level, rank, **kw):
    players = bytearray(0x2000)
    players[player * 8 + 4] = level
    return make('7B19', [player, club], players, script={'265B': [rank]}, **kw)


def say(flag, offset, text, **kw):
    message = bytearray(0x400)
    message[offset] = len(text) if len(text) < 256 else 255
    message[offset + 1:offset + 1 + len(text)] = text
    return make('0098', [flag, 0x6000, offset], message=message, **kw)


def random_case(rng, name=None):
    if (name or rng.choice(['7B19', '0098'])) == '7B19':
        player = rng.choice([0, 1, 7, 255, 256, 1023, rng.randrange(1024)])
        level = rng.choice([0, 0x4F, 0x50, 0x51, 0x60, 0xFF, rng.randrange(256)])
        rank = rng.choice([0, 1, 0x10, 0x7FFF, 0x8000, 0xFFFF, rng.randrange(0x10000), (level - 0x50) & 0xFFFF, (level - 0x51) & 0xFFFF, (level - 0x4F) & 0xFFFF])
        return gate(player, rng.choice([0, 1, 5, 0x100, 0xFFFF, rng.randrange(0x10000)]), level, rank)
    text = rng.randbytes(rng.choice([0, 1, 5, 0x4F, 0x50, 0x51, 0x80, 0xFF, rng.randrange(256)]))
    return say(rng.choice([0, 1, 2, 0xFF, 0x100, 0x1FF, 0x8000, rng.randrange(0x10000)]), rng.choice([0, 1, 5, 0x100, 0x200, rng.randrange(0x300)]), text)


NAMED = []          # (claim, routine, args, ds, regions, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('7B19(player, club): 1 when the player\'s byte +4 less 0x50 is greater than 1B55:265B(club) (a signed word compare); 265B is asked with the club', *gate(3, 7, 0x60, 0x0F))
named('7B19: the answer is a word: AL is the test, AH is what the subtraction left (0xFF for a level below 0x50, else 0): the first library call of 0AB9:BAF6 (F345 item 1) pushes it', *gate(3, 7, 0x10, 0x0F))
named('7B19: equal is 0 (the test is strictly greater)', *gate(3, 7, 0x60, 0x10))
named('7B19: the compare is signed: a rank of 0xFFFF (-1) is below every level of 0x4F and over', *gate(3, 7, 0x60, 0xFFFF))
named('7B19: a level below 0x50 is negative and is above only a negative rank', *gate(3, 7, 0x10, 0xFFE0))
named('0098(flag, message): a flag whose low byte is not 0 shows the message (24BC:0702 with the far pointer of the routine\'s own copy and the Pascal string) and returns the low byte', *say(1, 5, b'abc'))
named('0098: a flag whose low byte is 0 shows nothing and returns 0, whatever the high byte', *say(0x100, 5, b'abc'))
named('0098: the message is cut to 0x50 characters', *say(1, 5, bytes(range(1, 0x60))))
named('0098: the answer is the flag\'s low byte, not 1', *say(0x1FF, 5, b'x'))


def boundary_cases():
    cases = []
    rng = random.Random(77)
    cases += [random_case(rng) for _ in range(300)]
    for level in (0, 0x4F, 0x50, 0x51, 0x7F, 0x80, 0xFF):
        for rank in (0, 1, 0x7FFF, 0x8000, 0xFFFF, (level - 0x50) & 0xFFFF, (level - 0x51) & 0xFFFF, (level - 0x4F) & 0xFFFF):
            cases.append(gate(1023, 9, level, rank))
    for size in (0, 1, 0x4F, 0x50, 0x51, 0xFF):
        for flag in (0, 1, 0x100):
            cases.append(say(flag, 0x100, bytes(range(1, 256))[:size]))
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
        out.append({'claim': claim, 'routine': name, 'args': list(args), 'answer': want['ax'] & (0xFFFF if name == '7B19' else 0xFF), 'calls': [list(c) if not isinstance(c[-1], tuple) else [*c[:-1], list(c[-1])] for c in want['calls']], 'data_changed': changed(ds, want['ds']), 'balanced': want['balanced']})
    return {'task': 'T481', 'what': 'the answers, the calls to the stubs and the bytes written by 1B55:7B19 and 232A:0098 run as machine code from the listing bytes', 'cases': out}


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
    print(f'T481 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
