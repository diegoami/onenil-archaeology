#!/usr/bin/env python3
"""T342: the best-rated player picker `0AB9:B42E` (two sides of twenty words at `DS:D148`, the club row's word of the best one into `DS:D142`): the listing it is run from, the rule against the record.

    python3 runs/T342/check.py --check       the listing (digest of the routine, every instruction of it, the `ret` of the stubbed callee), the machine code on the named calls and on seeded random
                                             states (the data windows, the 8-byte rows and the club rows, the call to the routine outside the batch), the record
    python3 runs/T342/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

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
    spec = importlib.util.spec_from_file_location(f't342_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'

PINS = {    # (segment, routine): (listing file, sha256 of the routine's listing lines, number of lines)
    ('0AB9', 'B42E'): ('seg_0AB9_17.asm', '7168939027144db2fd4d1d7ce377d1fb086aa00d87ffad92d62f7b12695fd711', 104),
}
CITED = [   # (file, address, the listing's text): every instruction of `B42E` and the `ret` of the routine that is replaced by a stub
    ('seg_0AB9_17.asm', 'B42E', 'enter 0xa, 0'),
    ('seg_0AB9_17.asm', 'B432', 'mov word ptr [bp - 6], 0x3c'),
    ('seg_0AB9_17.asm', 'B437', 'mov byte ptr [bp - 1], 0'),
    ('seg_0AB9_17.asm', 'B43B', 'jmp 0xb440'),
    ('seg_0AB9_17.asm', 'B43D', 'inc byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B440', 'mov word ptr [bp - 4], 1'),
    ('seg_0AB9_17.asm', 'B445', 'jmp 0xb44a'),
    ('seg_0AB9_17.asm', 'B447', 'inc word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B44A', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B44D', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B44F', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B451', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B454', 'cwde'),
    ('seg_0AB9_17.asm', 'B455', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B458', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B45A', 'cmp word ptr [di - 0x2eba], 0x1388'),
    ('seg_0AB9_17.asm', 'B460', 'jle 0xb478'),
    ('seg_0AB9_17.asm', 'B462', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B465', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B467', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B469', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B46C', 'cwde'),
    ('seg_0AB9_17.asm', 'B46D', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B470', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B472', 'sub word ptr [di - 0x2eba], 0x2710'),
    ('seg_0AB9_17.asm', 'B478', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B47B', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B47D', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B47F', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B482', 'cwde'),
    ('seg_0AB9_17.asm', 'B483', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B486', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B488', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_0AB9_17.asm', 'B48C', 'cmp ax, word ptr [bp - 6]'),
    ('seg_0AB9_17.asm', 'B48F', 'jle 0xb4cb'),
    ('seg_0AB9_17.asm', 'B491', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B494', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B496', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B498', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B49B', 'cwde'),
    ('seg_0AB9_17.asm', 'B49C', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B49E', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B4A0', 'imul ax, word ptr [di - 0x291c], 0x3e'),
    ('seg_0AB9_17.asm', 'B4A5', 'les di, ptr [0xd7c2]'),
    ('seg_0AB9_17.asm', 'B4A9', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B4AB', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B4AD', 'mov ax, word ptr es:[di - 0x40]'),
    ('seg_0AB9_17.asm', 'B4B1', 'mov word ptr [0xd142], ax'),
    ('seg_0AB9_17.asm', 'B4B4', 'mov ax, word ptr [bp - 4]'),
    ('seg_0AB9_17.asm', 'B4B7', 'shl ax, 1'),
    ('seg_0AB9_17.asm', 'B4B9', 'mov dx, ax'),
    ('seg_0AB9_17.asm', 'B4BB', 'mov al, byte ptr [bp - 1]'),
    ('seg_0AB9_17.asm', 'B4BE', 'cwde'),
    ('seg_0AB9_17.asm', 'B4BF', 'imul di, ax, 0x28'),
    ('seg_0AB9_17.asm', 'B4C2', 'add di, dx'),
    ('seg_0AB9_17.asm', 'B4C4', 'mov ax, word ptr [di - 0x2eba]'),
    ('seg_0AB9_17.asm', 'B4C8', 'mov word ptr [bp - 6], ax'),
    ('seg_0AB9_17.asm', 'B4CB', 'cmp word ptr [bp - 4], 0x14'),
    ('seg_0AB9_17.asm', 'B4CF', 'je 0xb4d4'),
    ('seg_0AB9_17.asm', 'B4D1', 'jmp 0xb447'),
    ('seg_0AB9_17.asm', 'B4D4', 'cmp byte ptr [bp - 1], 1'),
    ('seg_0AB9_17.asm', 'B4D8', 'je 0xb4dd'),
    ('seg_0AB9_17.asm', 'B4DA', 'jmp 0xb43d'),
    ('seg_0AB9_17.asm', 'B4DD', 'cmp word ptr [0xd142], 0'),
    ('seg_0AB9_17.asm', 'B4E2', 'je 0xb52a'),
    ('seg_0AB9_17.asm', 'B4E4', 'mov ax, word ptr [0xd142]'),
    ('seg_0AB9_17.asm', 'B4E7', 'shl ax, 3'),
    ('seg_0AB9_17.asm', 'B4EA', 'les di, ptr [0xd7ba]'),
    ('seg_0AB9_17.asm', 'B4EE', 'add di, ax'),
    ('seg_0AB9_17.asm', 'B4F0', 'mov word ptr [bp - 0xa], di'),
    ('seg_0AB9_17.asm', 'B4F3', 'mov word ptr [bp - 8], es'),
    ('seg_0AB9_17.asm', 'B4F6', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_17.asm', 'B4F9', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B4FB', 'push ax'),
    ('seg_0AB9_17.asm', 'B4FC', 'call far 1B55:0E7A'),
    ('seg_0AB9_17.asm', 'B501', 'or al, al'),
    ('seg_0AB9_17.asm', 'B503', 'je 0xb52a'),
    ('seg_0AB9_17.asm', 'B505', 'les di, ptr [bp - 0xa]'),
    ('seg_0AB9_17.asm', 'B508', 'cmp byte ptr es:[di + 1], 0x11'),
    ('seg_0AB9_17.asm', 'B50D', 'jbe 0xb52a'),
    ('seg_0AB9_17.asm', 'B50F', 'mov dx, word ptr [0xd142]'),
    ('seg_0AB9_17.asm', 'B513', 'mov al, byte ptr es:[di]'),
    ('seg_0AB9_17.asm', 'B516', 'cmp al, byte ptr [0xdcba]'),
    ('seg_0AB9_17.asm', 'B51A', 'mov al, 0'),
    ('seg_0AB9_17.asm', 'B51C', 'je 0xb51f'),
    ('seg_0AB9_17.asm', 'B51E', 'inc ax'),
    ('seg_0AB9_17.asm', 'B51F', 'xor ah, ah'),
    ('seg_0AB9_17.asm', 'B521', 'inc ax'),
    ('seg_0AB9_17.asm', 'B522', 'mov di, ax'),
    ('seg_0AB9_17.asm', 'B524', 'shl di, 1'),
    ('seg_0AB9_17.asm', 'B526', 'mov word ptr [di - 0x2ebe], dx'),
    ('seg_0AB9_17.asm', 'B52A', 'leave'),
    ('seg_0AB9_17.asm', 'B52B', 'ret'),
    ('seg_1B55_02.asm', '0E9F', 'retf 2'),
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


def slot(side, i):
    """The data segment's address of the word `i` (1 ... 0x14) of side `side` (0 or 1)."""
    return 0xD146 + 0x28 * side + 2 * i


def random_case(rng):
    """(routine, args, regions, rows8, clubs, rets)."""
    words = {}
    for side in (0, 1):
        for i in range(1, 0x15):
            words[slot(side, i)] = rng.choice([0, 0x3B, 0x3C, 0x3D, 0x1388, 0x1389, 0x2710, 0x2711, 0x3A98, rng.randrange(0x100), rng.randrange(0x4000), rng.randrange(0x10000), 0x8000, 0xFFFF])
    words[0xD142] = rng.choice([0, 0, 0x155, rng.randrange(1, 0x400)])
    words[0xD6E4] = rng.randrange(1, 0x80)
    words[0xD6E6] = rng.randrange(1, 0x80)
    clubs = bytearray(0x2000)
    for k in range(0, 0x2000, 2):
        v = rng.choice([0, 1, rng.randrange(1, 0x400)])
        clubs[k], clubs[k + 1] = v & 0xFF, v >> 8
    rows8 = bytes(rng.choice([0, 1, 0x10, 0x11, 0x12, 0x13, rng.randrange(256)]) for _ in range(0x2000))
    regions = state({0xDCBA: rng.choice([0, 1, 5, 0x11])}, words)
    rets = {'0E7A': [rng.choice([0, 1, 0x100, 0x101, 0x80])]}
    return 'B42E', [], regions, rows8, bytes(clubs), rets


SCENE = []


def machine(name, args, regions, rows8, clubs, rets):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    return SCENE[0].run(name, args, regions, rows8, clubs, rets)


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
    for name, args, regions, rows8, clubs, rets in cases:
        want = machine(name, args, regions, rows8, clubs, rets)
        try:
            got = model.rule(regions, rows8, clubs, rets)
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


def club_table(words):
    """The club rows `DS:D7C2` points at (0x2000 bytes) with the given words {offset: value}."""
    raw = bytearray(0x2000)
    for k, v in words.items():
        raw[k], raw[k + 1] = v & 0xFF, v >> 8
    return bytes(raw)


def club_at(club, i):
    """The offset in the club rows of the word the routine reads for club `club`'s slot `i` (62 bytes a club row, the slots from byte 2 - 0x40)."""
    return 62 * club + 2 * i - 0x40


ROW = 0x155 * 8          # the 8-byte row of the player 0x155 (the word D142 says)


def N(claim, words=None, d142=0, clubs=(1, 2), dcba=0, rows=None, clubwords=None, rets=None):
    """The named call: `words` {address: the rating word}, `d142` the word `DS:D142` before, `clubs` the words `DS:D6E4` / `D6E6`, `dcba` the byte `DS:DCBA`, `rows` {offset: byte} of the 8-byte rows,
    `clubwords` {offset in the club rows: word}."""
    regions = state({0xDCBA: dcba}, {**(words or {}), 0xD142: d142, 0xD6E4: clubs[0], 0xD6E6: clubs[1]})
    return (claim, 'B42E', [], regions, table(0x2000, rows or {}), club_table(clubwords or {}), rets or {})


NAMED = [   # (claim, routine, args, regions, rows8, clubs, rets)
    N('B42E: no word above 0x3C and DS:D142 0 leaves everything and calls nothing'),
    N('B42E: a word above 0x3C on side 0 slot 5 puts the club row word of side 0 (62 * D6E4 + 2 * slot - 0x40) into DS:D142; the 8-byte row of that player is checked by 1B55:0E7A(row byte 0)',
      words={slot(0, 5): 0x50}, clubs=(3, 4), clubwords={club_at(3, 5): 0x155}),
    N('B42E: side 1 reads its club word through DS:D6E6', words={slot(1, 7): 0x50}, clubs=(3, 4), clubwords={club_at(4, 7): 0x155, club_at(3, 7): 0x99}),
    N('B42E: a word of 0x3C is not above the start; 0x3D is', words={slot(0, 1): 0x3C, slot(1, 1): 0x3D}, clubs=(3, 4), clubwords={club_at(3, 1): 0x111, club_at(4, 1): 0x155}),
    N('B42E: an equal later word does not replace the best (the first stays)', words={slot(0, 2): 0x50, slot(0, 9): 0x50}, clubs=(3, 4), clubwords={club_at(3, 2): 0x155, club_at(3, 9): 0x99}),
    N('B42E: the best carries across the sides: a lower word on side 1 leaves side 0\'s', words={slot(0, 2): 0x60, slot(1, 3): 0x50}, clubs=(3, 4),
      clubwords={club_at(3, 2): 0x155, club_at(4, 3): 0x99}),
    N('B42E: a word above 0x1388 has 0x2710 taken off in place (and is then compared)', words={slot(0, 4): 0x3A98}, clubs=(3, 4), clubwords={club_at(3, 4): 0x155}),
    N('B42E: a word of exactly 0x1388 is left as it is (and is the best)', words={slot(0, 4): 0x1388}, clubs=(3, 4), clubwords={club_at(3, 4): 0x155}),
    N('B42E: a word of 0x1389 has 0x2710 taken off, leaving a negative: not the best', words={slot(0, 4): 0x1389}, clubs=(3, 4), clubwords={club_at(3, 4): 0x155}),
    N('B42E: the compare is signed (0x8000 is negative)', words={slot(0, 4): 0x8000}, clubs=(3, 4), clubwords={club_at(3, 4): 0x155}),
    N('B42E: DS:D142 set before and no best found: the old word is used for the row check', d142=0x155, rows={ROW: 7}),
    N('B42E: the row check 1B55:0E7A answers 0: nothing is written', words={slot(0, 5): 0x50}, d142=0x155, rows={ROW: 7, ROW + 1: 0x40}, rets={'0E7A': [0]}),
    N('B42E: the row byte +1 of 0x11 is not above 0x11: nothing is written', d142=0x155, rows={ROW: 7, ROW + 1: 0x11}, rets={'0E7A': [1]}),
    N('B42E: the row byte +1 of 0x12 and a row byte 0 other than DS:DCBA: the word goes to DS:D146', d142=0x155, rows={ROW: 7, ROW + 1: 0x12}, dcba=2, rets={'0E7A': [1]}),
    N('B42E: the row byte 0 equal to DS:DCBA: the word goes to DS:D144', d142=0x155, rows={ROW: 7, ROW + 1: 0x12}, dcba=7, rets={'0E7A': [1]}),
]


def B(**kw):
    return N('b', **kw)[1:]


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for value in (0x3B, 0x3C, 0x3D, 0x1387, 0x1388, 0x1389, 0x2710, 0x2711, 0x3A97, 0x3A98, 0x7FFF, 0x8000, 0xFFFF):
        for side, i in ((0, 1), (0, 0x14), (1, 1), (1, 0x14)):
            cases.append(B(words={slot(side, i): value}, clubs=(5, 6), clubwords={club_at(5, i): 0x155, club_at(6, i): 0x156}))
    for reply in (0, 1, 0x100, 0x101):
        for plus1 in (0, 0x10, 0x11, 0x12, 0xFF):
            for first in (6, 7, 8):
                cases.append(B(d142=0x155, rows={ROW: first, ROW + 1: plus1}, dcba=7, rets={'0E7A': [reply]}))
    for first in (6, 7):
        cases.append(B(d142=0x155, rows={ROW: first, ROW + 1: 0x40}, dcba=7))      # the callee's answer is out: 0
    for club in (1, 2, 0x7F):
        cases.append(B(words={slot(1, 2): 0x50}, clubs=(club, club), clubwords={club_at(club, 2): 0x155}))
    return cases


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, rows8, clubs, rets in (NAMED if named is None else named):
        want = machine(name, args, regions, rows8, clubs, rets)
        got = model.rule(regions, rows8, clubs, rets)
        if differs(want, got, name, model) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, rows8, clubs, rets in NAMED:
        out = machine(name, args, regions, rows8, clubs, rets)
        cases.append({'claim': claim, 'routine': name, 'calls': [list(c) for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'balanced': out['balanced']})
    return {'task': 'T342', 'what': 'the effects of the routine 0AB9:B42E run as machine code from the listing bytes (the call to the stubbed routine with the word it pops, digests of the data windows after)', 'cases': cases}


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
    print(f'T342 ok: {len(PINS)} routine pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
