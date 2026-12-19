#!/usr/bin/env python3
"""T337: the match engine's text builder `0AB9:03E4`: the listing it is run from (with the runtime's string routines), the rule the finding states (`model.py`) and the routine's machine code.

    python3 runs/T337/check.py --check       the listing (digests of the routine and of the runtime's three string routines, every instruction of `03E4`), the rule against the machine code on the named calls, on
                                             seeded random data segments and scripts and on the boundary calls (the calls to the stub, the data segment, the output string, the stack)
    python3 runs/T337/check.py --record      write text-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't337_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'text-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
FUZZ = [(1, 150), (2, 150), (3, 150), (4, 150)]       # (seed, calls)
NAMES = list(ORACLE.ENTRIES)


PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', '03E4'): ('seg_0AB9_01.asm', '684d4d655cd305c9845383207cbdb00a1bceb48abdb9b68fd547ff6941fa1f0a', 124),
    ('26C9', '0B6D'): ('seg_26C9_02.asm', 'bdd4c4329c47440d084d23df54e6fe57bea3636f2d59f009125c5d8432b9ff5c', 18),
    ('26C9', '0B53'): ('seg_26C9_02.asm', 'ded06905e65fb7e3b080b0103a84eef2e4b8586fc7accea19204524756f4d191', 13),
    ('26C9', '0BD2'): ('seg_26C9_02.asm', 'f99613e1967fff508407b186cd128d169edd22a64e92d35a3c8440b2e501793f', 21),
}
CITED = [   # (file, address, the listing's text): every instruction of the routine
    ('seg_0AB9_01.asm', '03E4', 'enter 0x228, 0'),
    ('seg_0AB9_01.asm', '03E8', 'mov di, word ptr [bp + 6]'),
    ('seg_0AB9_01.asm', '03EB', 'shl di, 1'),
    ('seg_0AB9_01.asm', '03ED', 'mov si, di'),
    ('seg_0AB9_01.asm', '03EF', 'shl di, 1'),
    ('seg_0AB9_01.asm', '03F1', 'add di, si'),
    ('seg_0AB9_01.asm', '03F3', 'add di, 0xa52a'),
    ('seg_0AB9_01.asm', '03F7', 'push ds'),
    ('seg_0AB9_01.asm', '03F8', 'pop es'),
    ('seg_0AB9_01.asm', '03F9', 'mov word ptr [bp - 0x28], di'),
    ('seg_0AB9_01.asm', '03FC', 'mov word ptr [bp - 0x26], es'),
    ('seg_0AB9_01.asm', '03FF', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_01.asm', '0402', 'cwde'),
    ('seg_0AB9_01.asm', '0403', 'imul di, ax, 0x15'),
    ('seg_0AB9_01.asm', '0406', 'add di, 0x382'),
    ('seg_0AB9_01.asm', '040A', 'push ds'),
    ('seg_0AB9_01.asm', '040B', 'push di'),
    ('seg_0AB9_01.asm', '040C', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '040F', 'push ss'),
    ('seg_0AB9_01.asm', '0410', 'push di'),
    ('seg_0AB9_01.asm', '0411', 'push 0x23'),
    ('seg_0AB9_01.asm', '0413', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '0418', 'cmp byte ptr [bp - 0x24], 0'),
    ('seg_0AB9_01.asm', '041C', 'jne 0x421'),
    ('seg_0AB9_01.asm', '041E', 'jmp 0x4ed'),
    ('seg_0AB9_01.asm', '0421', 'cmp byte ptr [bp - 0x23], 1'),
    ('seg_0AB9_01.asm', '0425', 'jne 0x453'),
    ('seg_0AB9_01.asm', '0427', 'mov byte ptr [bp - 0x23], 0x20'),
    ('seg_0AB9_01.asm', '042B', 'lea di, [bp - 0x128]'),
    ('seg_0AB9_01.asm', '042F', 'push ss'),
    ('seg_0AB9_01.asm', '0430', 'push di'),
    ('seg_0AB9_01.asm', '0431', 'les di, ptr [bp - 0x28]'),
    ('seg_0AB9_01.asm', '0434', 'push word ptr es:[di + 1]'),
    ('seg_0AB9_01.asm', '0438', 'call far 1B55:44DC'),
    ('seg_0AB9_01.asm', '043D', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '0440', 'push ss'),
    ('seg_0AB9_01.asm', '0441', 'push di'),
    ('seg_0AB9_01.asm', '0442', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0447', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '044A', 'push ss'),
    ('seg_0AB9_01.asm', '044B', 'push di'),
    ('seg_0AB9_01.asm', '044C', 'push 0x23'),
    ('seg_0AB9_01.asm', '044E', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '0453', 'mov al, byte ptr [bp - 0x24]'),
    ('seg_0AB9_01.asm', '0456', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '0458', 'mov di, ax'),
    ('seg_0AB9_01.asm', '045A', 'cmp byte ptr [bp + di - 0x24], 1'),
    ('seg_0AB9_01.asm', '045E', 'jne 0x4a0'),
    ('seg_0AB9_01.asm', '0460', 'dec byte ptr [bp - 0x24]'),
    ('seg_0AB9_01.asm', '0463', 'lea di, [bp - 0x128]'),
    ('seg_0AB9_01.asm', '0467', 'push ss'),
    ('seg_0AB9_01.asm', '0468', 'push di'),
    ('seg_0AB9_01.asm', '0469', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '046C', 'push ss'),
    ('seg_0AB9_01.asm', '046D', 'push di'),
    ('seg_0AB9_01.asm', '046E', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '0473', 'mov di, 0x3e2'),
    ('seg_0AB9_01.asm', '0476', 'push cs'),
    ('seg_0AB9_01.asm', '0477', 'push di'),
    ('seg_0AB9_01.asm', '0478', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '047D', 'lea di, [bp - 0x228]'),
    ('seg_0AB9_01.asm', '0481', 'push ss'),
    ('seg_0AB9_01.asm', '0482', 'push di'),
    ('seg_0AB9_01.asm', '0483', 'les di, ptr [bp - 0x28]'),
    ('seg_0AB9_01.asm', '0486', 'push word ptr es:[di + 1]'),
    ('seg_0AB9_01.asm', '048A', 'call far 1B55:44DC'),
    ('seg_0AB9_01.asm', '048F', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '0494', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '0497', 'push ss'),
    ('seg_0AB9_01.asm', '0498', 'push di'),
    ('seg_0AB9_01.asm', '0499', 'push 0x23'),
    ('seg_0AB9_01.asm', '049B', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '04A0', 'mov al, byte ptr [bp - 0x24]'),
    ('seg_0AB9_01.asm', '04A3', 'xor ah, ah'),
    ('seg_0AB9_01.asm', '04A5', 'mov di, ax'),
    ('seg_0AB9_01.asm', '04A7', 'cmp byte ptr [bp + di - 0x24], 2'),
    ('seg_0AB9_01.asm', '04AB', 'jne 0x4ed'),
    ('seg_0AB9_01.asm', '04AD', 'dec byte ptr [bp - 0x24]'),
    ('seg_0AB9_01.asm', '04B0', 'lea di, [bp - 0x128]'),
    ('seg_0AB9_01.asm', '04B4', 'push ss'),
    ('seg_0AB9_01.asm', '04B5', 'push di'),
    ('seg_0AB9_01.asm', '04B6', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '04B9', 'push ss'),
    ('seg_0AB9_01.asm', '04BA', 'push di'),
    ('seg_0AB9_01.asm', '04BB', 'call far 26C9:0B53'),
    ('seg_0AB9_01.asm', '04C0', 'mov di, 0x3e2'),
    ('seg_0AB9_01.asm', '04C3', 'push cs'),
    ('seg_0AB9_01.asm', '04C4', 'push di'),
    ('seg_0AB9_01.asm', '04C5', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '04CA', 'lea di, [bp - 0x228]'),
    ('seg_0AB9_01.asm', '04CE', 'push ss'),
    ('seg_0AB9_01.asm', '04CF', 'push di'),
    ('seg_0AB9_01.asm', '04D0', 'les di, ptr [bp - 0x28]'),
    ('seg_0AB9_01.asm', '04D3', 'push word ptr es:[di + 3]'),
    ('seg_0AB9_01.asm', '04D7', 'call far 1B55:44DC'),
    ('seg_0AB9_01.asm', '04DC', 'call far 26C9:0BD2'),
    ('seg_0AB9_01.asm', '04E1', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '04E4', 'push ss'),
    ('seg_0AB9_01.asm', '04E5', 'push di'),
    ('seg_0AB9_01.asm', '04E6', 'push 0x23'),
    ('seg_0AB9_01.asm', '04E8', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '04ED', 'lea di, [bp - 0x24]'),
    ('seg_0AB9_01.asm', '04F0', 'push ss'),
    ('seg_0AB9_01.asm', '04F1', 'push di'),
    ('seg_0AB9_01.asm', '04F2', 'les di, ptr [bp + 8]'),
    ('seg_0AB9_01.asm', '04F5', 'push es'),
    ('seg_0AB9_01.asm', '04F6', 'push di'),
    ('seg_0AB9_01.asm', '04F7', 'push 0x23'),
    ('seg_0AB9_01.asm', '04F9', 'call far 26C9:0B6D'),
    ('seg_0AB9_01.asm', '04FE', 'leave'),
    ('seg_0AB9_01.asm', '04FF', 'ret 4'),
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
        BASE.append(ORACLE.initial_data())
    return bytearray(BASE[0])


HELPERS = []


def machine(name, args, ds, out, script):
    if not HELPERS:
        HELPERS.append(ORACLE.Helpers())
    return HELPERS[0].run(name, list(args), ds, out, script)


def compare(name, args, ds, out, script, model=MODEL):
    """The problem the rule has on a call, or None: the calls to the stub, the data segment, the output string, the stack."""
    want = machine(name, args, ds, out, script)
    try:
        calls, d2, o2 = model.rule(name, list(args), ds, out, script)
    except Exception as e:            # a model that fails is a problem found
        return f'{name}{args}: the rule fails with {e!r}'
    if 'error' in want:
        return f'{name}{args}: the routine fails with {want["error"]}'
    if want['calls'] != calls or want['ds'] != d2 or want['out'] != o2 or not want['balanced']:
        return f'{name}{args}: the routine gives calls {want["calls"]} out {want["out"].hex()}, the rule {calls} out {o2.hex()}; data segment {want["ds"] == d2} stack {want["balanced"]}'
    return None


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code on random calls and on the named and boundary calls."""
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

CHARS = [1, 2, 3, 0x20, 0x41, 0x61, 0xFF, 0]
ENTRY_AT, TEXT_AT = 0xA52A, 0x382


def pstring(rng, longest, marks=True):
    n = rng.choice([0, 1, 2, 5, 0x1E, 0x22, 0x23, 0x24, 0xFF, rng.randrange(0, longest + 1)])
    body = [rng.choice(CHARS) if marks and rng.random() < 0.3 else rng.randrange(0x20, 0x7F) for _ in range(n)]
    return bytes([n] + body)


def case(name='03E4', args=(0,), text=b'', first=(), put=None, script=None, entry=0):
    """The entry `args[0]` names the text `entry` (a signed byte); `text` is the Pascal string at DS:0382 + 0x15 entry; the entry's two name words are `first`."""
    ds = base_ds()
    n = args[0]
    ds[ENTRY_AT + 6 * n] = entry & 0xFF
    for i, v in enumerate(first):
        ds[ENTRY_AT + 6 * n + 1 + 2 * i], ds[ENTRY_AT + 6 * n + 2 + 2 * i] = v & 0xFF, v >> 8
    at = (TEXT_AT + 0x15 * (entry - 256 if entry >= 128 else entry)) & 0xFFFF
    for i, b in enumerate(text):
        ds[(at + i) & 0xFFFF] = b
    for k, v in (put or {}).items():
        ds[k] = v
    return name, tuple(args), bytes(ds), bytes(0x30), {k: [bytes(x) for x in v] for k, v in (script or {}).items()}


def random_case(rng, name=None):
    n = rng.choice([0, 1, 2, 3, 0x20, 0x7F, 0xFF])
    entry = rng.choice([0, 1, 2, 5, 0x7F, 0x80, 0xFF, rng.randrange(256)])
    text = pstring(rng, 0x30)
    if rng.random() < 0.3 and text[0]:
        text = bytes([text[0], 1]) + text[2:]
    if rng.random() < 0.3 and text[0]:
        text = text[:text[0]] + bytes([rng.choice([1, 2])]) + text[text[0] + 1:]
    names = [pstring(rng, 0x40, marks=False) for _ in range(rng.choice([0, 1, 3]))]
    names = [n + b'\x07\x08' if n[0] < 0xF0 and rng.random() < 0.3 else n for n in names]       # (bytes after the string's length are ignored)
    if rng.random() < 0.1:
        names = [bytes([0xFE]) + bytes(rng.randrange(0x20, 0x7F) for _ in range(0xFE))] + names
    return case('03E4', (n,), text, (rng.randrange(0x10000), rng.randrange(0x10000)), None, {'44DC': names}, entry)


NAMED = []          # (claim, routine, args, ds, out, script)


def named(claim, *c):
    NAMED.append((claim, *c))


named('03E4: an empty text: the output is the empty string, 44DC is not asked', *case(text=bytes([0])))
named('03E4: a plain text is copied (cut to 0x23 characters)', *case(text=bytes([5]) + b'Hello'))
named('03E4: a text longer than 0x23: cut to 0x23', *case(text=bytes([0x30]) + bytes(range(0x41, 0x41 + 0x30))))
named('03E4: the first character 1 is replaced by a space and the first name (the word at +1) goes before the text', *case(text=bytes([4, 1]) + b'abc', first=(0x1234, 0x5678), script={'44DC': [b'\x03Joe']}))
named('03E4: the last character 1: removed, a space and the first name (the word at +1) are appended', *case(text=bytes([4]) + b'abc\x01', first=(0x1234, 0x5678), script={'44DC': [b'\x03Joe']}))
named('03E4: the last character 2: removed, a space and the second name (the word at +3) are appended', *case(text=bytes([4]) + b'abc\x02', first=(0x1234, 0x5678), script={'44DC': [b'\x03Joe']}))
named('03E4: the first and the last characters marked: the first name before, the second after', *case(text=bytes([4, 1]) + b'bc\x02', first=(0x1111, 0x2222), script={'44DC': [b'\x02Al', b'\x03Bob']}))
named('03E4: the entry byte as a signed byte: 0xFF selects the text 0x15 bytes below DS:0382', *case(text=bytes([2]) + b'ok', entry=0xFF))
named('03E4: the names push the total past 0x23: cut to 0x23', *case(text=bytes([4, 1]) + b'abc', first=(1, 2), script={'44DC': [bytes([0x30]) + b'N' * 0x30]}))


def boundary_cases():
    cases = []
    rng = random.Random(99)
    cases += [random_case(rng) for _ in range(300)]
    for length in (0, 1, 2, 0x21, 0x22, 0x23, 0x24, 0x25):
        for first_mark in (False, True):
            for last in (0, 1, 2):
                body = bytes([0x41] * length)
                if first_mark and length:
                    body = bytes([1]) + body[1:]
                if last and length:
                    body = body[:-1] + bytes([last])
                cases.append(case(text=bytes([length]) + body, first=(3, 4), script={'44DC': [b'\x04Name', b'\x04Nome']}))
    for entry in range(0, 256, 5):
        cases.append(case(text=bytes([3, 0x41, 0x42, 0x43]), entry=entry))
    for total in (0xF0, 0xFC, 0xFD, 0xFE, 0xFF):     # the concatenation's overflow: the name's length against the text's
        for length in (1, 2, 3, 4):
            for marks in ((1, 0), (0, 1), (0, 2), (1, 2)):
                body = bytes([marks[0] or 0x41] + [0x41] * (length - 2) + [marks[1] or 0x41]) if length >= 2 else bytes([marks[0] or 0x41])
                cases.append(case(text=bytes([len(body)]) + body, first=(1, 2), script={'44DC': [bytes([total]) + b'N' * total, bytes([total]) + b'M' * total]}))
    return cases


def named_problems(named_=None, model=MODEL):
    problems = []
    for claim, routine, args, ds, out, script in (NAMED if named_ is None else named_):
        p = compare(routine, args, ds, out, script, model=model)
        if p:
            problems.append(f'{claim}: {p}')
    return problems


def changed(old, new):
    return [(i, new[i]) for i in range(len(new)) if i >= len(old) or old[i] != new[i]]


def build_record():
    out = []
    for claim, routine, args, ds, o, script in NAMED:
        want = machine(routine, args, ds, o, script)
        out.append({'claim': claim, 'routine': routine, 'args': list(args), 'calls': want['calls'], 'data_changed': changed(ds, want['ds']), 'out': want['out'].hex(), 'balanced': want['balanced']})
    return {'task': 'T337', 'what': 'the calls to the stub, the bytes written and the output string of the routine 0AB9:03E4 run as machine code from the listing bytes', 'cases': out}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["calls"]} {old["data_changed"]}, the routine gives {new["calls"]} {new["data_changed"]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T337 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, {len(boundary_cases())} boundary calls, '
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
