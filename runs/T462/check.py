#!/usr/bin/env python3
"""T462: five routines of segment 0AB9 that no finding reads whole, `E479`, `00D6`, `09BD`, `D29E` and `EAB6`: the listings they are run from, the rules against the machine code.

    python3 runs/T462/check.py --check       the listings (digests of the routines, every instruction of them, the `ret` of the stubbed callees), the machine code on the named calls and on seeded random
                                             states (the data windows, the tables, the answers of the callees), the record
    python3 runs/T462/check.py --record      write record-r0001.json (append-only: refuses to overwrite)

Nothing of the executable is read: the bytes come from the committed listings (static/1-0-exe/code), as rule 14 allows (the loader is T256's).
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
    spec = importlib.util.spec_from_file_location(f't462_{name}', HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


ORACLE = _load('oracle')
MODEL = _load('model')
PINS = _load('pins').PINS
CITED = _load('pins').CITED
RECORD = HERE / 'record-r0001.json'
CODE = ROOT / 'static/1-0-exe/code'
DS = ORACLE.DS_SEG
stub = ORACLE.stub

ORACLE.configure(
    regions={0xA52A: 0x20, 0x0340: 0x180, 0x1850: 0x40, 0xD0B0: 0x30, 0xD1C0: 0x10, 0xD6E4: 4, 0x0D18: 1, 0x8724: 0x10A,
             0xD084: 4, 0xD144: 4, 0xD686: 2, 0xD4FB: 0x30, 0xD826: 0x60, 0xA26A: 0x30},      # the data segment's bytes the routines read or write
    tables={0x4000: 0x2000, 0x3A00: 0x2000, 0x3C00: 0x2000, 0x3E00: 0x2000},
    pointers={0xD7CA: 0x4000, 0xDD58: 0x4800, 0xD7C2: 0x3E00, 0xD7BA: 0x3C00, 0xD7B2: 0x3A00, 0xDD5C: 0x4900},
    stubs={
        '232A:052F': stub(0x232A, 0x052F, True, 'wwww'), '232A:07C9': stub(0x232A, 0x07C9, True, 'wwww', pop=2), '0AB9:0060': stub(0x0AB9, 0x0060, False, 'bww'),
        '1B55:44DC': stub(0x1B55, 0x44DC, True, 'www', pop=1), '232A:041B': stub(0x232A, 0x041B, True, 'bwwbbww', peeks=[(1, 2)]),
        '1B55:0E7A': stub(0x1B55, 0x0E7A, True, 'w'), '1B55:4F89': stub(0x1B55, 0x4F89, True, 'w'), '232A:0098': stub(0x232A, 0x0098, True, 'bww', peeks=[(1, 2)]),
        '1B55:421A': stub(0x1B55, 0x421A, True, 'w'), '1998:1B99': stub(0x1998, 0x1B99, True, 'ww'), '0AB9:E5EF': stub(0x0AB9, 0xE5EF, False, 'ww'), '0AB9:E1F2': stub(0x0AB9, 0xE1F2, False, 'ww'),
        '0AB9:E679': stub(0x0AB9, 0xE679, False, 'w'), '0AB9:E8F3': stub(0x0AB9, 0xE8F3, False, 'w'), '0AB9:E87A': stub(0x0AB9, 0xE87A, False, 'w'), '0AB9:9CAC': stub(0x0AB9, 0x9CAC, False, 'w'),
        '0AB9:9840': stub(0x0AB9, 0x9840, False, ''), '24BC:034B': stub(0x24BC, 0x034B, True, 'wwww'), '26C9:0A12': stub(0x26C9, 0x0A12, True, 'wwwww'), '24BC:0C58': stub(0x24BC, 0x0C58, True, ''),
        '232A:099B': stub(0x232A, 0x099B, True, ''), '232A:076D': stub(0x232A, 0x076D, True, 'w'), '1998:1897': stub(0x1998, 0x1897, True, 'www'),
    },
    entries={'E479': (0xE479, 2, False), '00D6': (0x00D6, 2, False), '09BD': (0x09BD, 3, False), 'D29E': (0xD29E, 1, False), 'EAB6': (0xEAB6, 1, True)},
    frames={'00D6': ((0xFEDC, 0x10C),), '09BD': ((0xFDBE, 0x228),), 'D29E': ((0xFDD2, 0x218), (0xFBF0, 0x20)), 'EAB6': ((0xFFDA, 0xE),)},
)
WIDTHS = {'E479': 8, '00D6': 0, '09BD': 0, 'D29E': 8, 'EAB6': 0}      # the bits of the answer the callers read (AL: the high byte of AX is whatever the routine left)
FUZZ = [(1, 150), (2, 150), (3, 150)]
POINTER_BASE = 0xB1       # `DS:D7CA`'s offset word the harness gives: the routines add 0xFF4F (-0xB1) to it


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


def table(items=None, size=0x2000, fill=0):
    raw = bytearray([fill]) * size
    for k, v in (items or {}).items():
        raw[k] = v
    return bytes(raw)


DEFAULT_POINTERS = {0xD7CA: POINTER_BASE, 0xDD58: 0, 0xD7C2: 0x3E, 0xD7BA: 0, 0xD7B2: 0x10, 0xDD5C: 0}      # the far pointers' offset words: the harness's tables start at their first byte


def case(name, args=(), b=None, w=None, rows=None, rets=None, pointers=None, frame=b'', tables=None):
    """(routine, args, regions, tables, pointers, frame, rets, entry): the state is zero except for what is given; `entry` is (the words pushed, whether the routine returns near), from which the rule finds `bp`."""
    return (name, tuple(args), state(b, w), {0x4000: table(rows), **(tables or {})}, {**DEFAULT_POINTERS, **(pointers or {})}, bytes(frame), rets or {},
            (ORACLE.ENTRIES[name][1], not ORACLE.ENTRIES[name][2]))


def random_case(rng):
    which = rng.choice(list(RANDOM))
    return RANDOM[which](rng)


def random_e479(rng):
    k = rng.randrange(0x100)
    b, a = rng.randrange(0, 12), rng.randrange(0, 26)
    values = [0, 1, 0x10, 0x11, 0x21, 0x0F, 0xF0, 0x1F, rng.randrange(256)]
    rows = bytearray(rng.choice(values) for _ in range(0x2000))
    return case('E479', (b, a), rows=None, tables={0x4000: bytes(rows)}, pointers={0xD7CA: POINTER_BASE + k})


def pascal(rng, longest=9):
    n = rng.choice([0, 1, 2, 2, 3, 5, 6, rng.randrange(longest + 1)])
    return bytes([n]) + bytes(rng.choice([0x30 + rng.randrange(10), 0x2D, rng.randrange(256)]) for _ in range(n))


def random_00d6(rng):
    return case('00D6', (rng.randrange(0x10000), rng.randrange(0x10000)), pointers={0xD7CA: POINTER_BASE, 0xDD58: rng.randrange(0x10000)},
                rets={'232A:07C9': [{'mem': [(0, 1, pascal(rng))]}]})


def random_09bd(rng):
    entry_at = lambda a: 0xA52A + 6 * a
    regions = {lo: bytearray(rng.randrange(256) for _ in range(size)) for lo, size in ORACLE.REGIONS.items()}
    rows = regions[0xA52A]
    for a in range(4):
        rows[6 * a] = rng.choice([0, 1, 2, 3, 5, 0xFE, 0xFF, 0xFF])
        rows[6 * a + 5] = rng.choice([0, 1, 2, 5, 7, 0xFE, 0xFF])
    for lo, first, last in ((0x0340, 0x358, 0x3EB), (0x1850, 0x1858, 0x186D)):          # the strings at DS:0382 + 21 x index (the index -2 to 5, and 0xFE, 0xFF unsigned)
        for at in range(first, last + 1, 0x15):
            regions[lo][at - lo:at - lo + 0x15] = pascal_at(rng)
    scripts = [{'mem': [(0, 1, pascal(rng, 12))]} for _ in range(4)]
    return ('09BD', (rng.randrange(4), rng.randrange(8), rng.randrange(0x10000)), {lo: bytes(raw) for lo, raw in regions.items()}, {0x4000: bytes(0x2000)}, {0xD7CA: POINTER_BASE},
            bytes(0x228), {'1B55:44DC': scripts}, (3, True))


def random_d29e(rng):
    ds = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}
    clubs = [rng.randrange(0, 100) for _ in range(2)]
    for i in range(2):
        ds[0xD6E4][2 * i] = clubs[i]
        ds[0xD6E4][2 * i + 1] = rng.choice([0, 0, rng.randrange(256)])
    ds[0x0D18][0] = rng.choice([0, 0, 1])
    for at in range(0, 0x10A - 0x13, 0x13):
        ds[0x8724][at:at + 0x13] = pascal_at(rng, 0x12)
    names = bytearray(0x2000)
    for club in range(0, 100):
        names[16 * club:16 * club + 16] = pascal_at(rng, 0xF)
    spread = rng.choice([[0], [1, 2], [0, 1, 2, 3], [0xE, 0xF, 7, 0], list(range(16))])
    players = bytearray(rng.choice(spread) for _ in range(0x2000))
    rows = bytearray(0x2000)
    for club in clubs:
        for slot in range(11):
            at = 0x3E * club + 2 * slot
            rows[at:at + 2] = rng.choice([0, rng.randrange(1, 0x3FF), rng.randrange(1, 0x3FF), rng.randrange(1, 0x3FF)] if rng.random() < 0.85 else [0]).to_bytes(2, 'little')
    answers = lambda options: [rng.choice(options) for _ in range(60)]
    rets = {'1B55:0E7A': answers([1, 1, 5, 0x100, 0x203]), '1B55:4F89': answers(rng.choice([[0], [0, 0, 0, 1], [0, 0x100, 0x5, 0]])),
            '232A:0098': answers(rng.choice([[0], [0, 0, 0, 1], [0, 0x100, 1, 2], [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 7]]))}
    frame = bytearray(0x238)
    frame[0x218 + 0xC] = rng.randrange(256)
    return ('D29E', (0xFC00,), {lo: bytes(raw) for lo, raw in ds.items()}, {0x3A00: bytes(names), 0x3C00: bytes(players), 0x3E00: bytes(rows)},
            {0xD7CA: POINTER_BASE, 0xDD58: 0, 0xD7C2: 0x3E, 0xD7BA: 0, 0xD7B2: 0x10}, bytes(frame), rets, (1, True))


def pascal_at(rng, longest=0x14):
    """A string of a name: a length of 0 to `longest` and characters that are often 1 or 2 (the markers), in `longest + 1` bytes."""
    n = rng.choice([0, 1, 2, 5, longest, rng.randrange(longest + 1)])
    return bytes([n]) + bytes(rng.choice([1, 2, 0x41, 0x20, rng.randrange(256)]) for _ in range(n)) + bytes(longest - n)


def random_eab6(rng):
    ds = {lo: bytearray(size) for lo, size in ORACLE.REGIONS.items()}
    ds[0xD686][0:2] = rng.choice([0, 1, 2, 3, 5, 0x2F]).to_bytes(2, 'little')
    for lo in (0xD084, 0xD144):
        ds[lo][:] = bytes(rng.choice([0, 1, rng.randrange(256)]) for _ in range(4))
    for lo in (0xD4FB, 0xD826):
        for k in range(len(ds[lo])):
            ds[lo][k] = rng.randrange(0, 40)
    for k in range(0x30):
        ds[0xA26A][k] = rng.choice([0, 0, 1, rng.randrange(256)])
    x = rng.randrange(0, 0x20)
    values = [0, 1, 0x10, 0x11, 0x21, 0x0F, 0xF0, 0x1F, 0x13, rng.randrange(256)]
    rows = bytearray(rng.choice(values) for _ in range(0x2000))
    answers = lambda options, count=80: [rng.choice(options) for _ in range(count)]
    rets = {'1998:1B99': answers([0, 1, 1, 0x100]), '24BC:0C58': answers([0, 0, 1, 0x100]), '232A:076D': answers([0, 1, 2, 3, 4, 5]),
            '0AB9:E5EF': [{'ssrel': [(1, -7, bytes([rng.choice([0, 1, 5])]))]} for _ in range(80)]}
    return ('EAB6', (x,), {lo: bytes(raw) for lo, raw in ds.items()}, {0x4000: bytes(rows)}, {0xD7CA: POINTER_BASE + rng.randrange(0x100), 0xDD58: rng.randrange(0x10000), 0xDD5C: rng.randrange(0x10000)},
            bytes(0xE), rets, (1, False))


RANDOM = {'E479': random_e479, '00D6': random_00d6, '09BD': random_09bd, 'D29E': random_d29e, 'EAB6': random_eab6}


SCENE = []


def machine(name, args, regions, tables, pointers, frame, rets, entry):
    if not SCENE:
        SCENE.append(ORACLE.Scene())
    out = SCENE[0].run(name, args, regions, tables, pointers, frame, rets)
    if 'tables' in out:
        out['tables'] = {seg: raw for seg, raw in out['tables'].items() if seg in tables}      # the tables the case gives
    return out


def differs(want, got, name):
    if 'error' in want or 'error' in got:
        return ('error' in want) != ('error' in got)
    mask = (1 << WIDTHS.get(name, 16)) - 1
    return (mask and want['ax'] & mask != got['value'] & mask or want['regions'] != got['regions'] or want['calls'] != got['calls']
            or want['tables'] != got['tables'] or want['frame'] != got['frame'] or not want['balanced'])


CALL_LIMIT = 3000      # a rule that loops forever is stopped here, not by the memory of the machine


def guarded(model):
    """The model's `Machine.stub` with a limit on the calls one run may make (set once, outside the rule's source)."""
    stub_ = model.Machine.stub
    if not getattr(stub_, 'guarded', False):
        def limited(self, *args, **kwargs):
            if len(self.calls) > CALL_LIMIT:
                raise RuntimeError('too many calls')
            return stub_(self, *args, **kwargs)
        limited.guarded = True
        model.Machine.stub = limited
    return model


def comparison_problems(model=MODEL, cases=None):
    """The rule (`model`) against the machine code: every data window, the calls to the routines outside the batch, the stack balanced."""
    if cases is None:
        cases = []
        for seed, count in FUZZ:
            rng = random.Random(seed)
            cases += [random_case(rng) for _ in range(count)]
        cases += [named[1:] for named in NAMED] + boundary_cases()
    problems = []
    guarded(model)
    for name, args, regions, tables, pointers, frame, rets, entry in cases:
        want = machine(name, args, regions, tables, pointers, frame, rets, entry)
        try:
            got = model.rule(name, args, regions, tables, pointers, frame, rets, entry)
        except RuntimeError as e:
            got = {'error': str(e)}
        except Exception as e:            # a model that fails is a problem found
            problems.append(f'{name}: the rule fails with {e!r}')
            continue
        if differs(want, got, name):
            problems.append(f'{name} {args}: the routine gave {want.get("ax", want)} and made {want.get("calls", want)}, the rule {got.get("value", got)} and {got.get("calls", got)}')
            if len(problems) >= 5:
                break
    return problems


def pstr(text):
    return MODEL.pstring(text)


def said(text):
    """The script of the callee 232A:07C9 (a string written at the pointer it is given)."""
    return {'mem': [(0, 1, text)]}


def row_at(record, row):
    """The offset in the harness's table of the row `row` of the record `record` (DS:D7CA's pointer is 0xB1)."""
    return 0xAE * record + 3 * row


def e479(record, row, *, flag=1, low=1, high=0):
    at = row_at(record, row)
    return case('E479', (record, row), rows={at + 1: flag, at + 2: high << 4 | low})


def draw00d6(text, argument=0, **kw):
    return case('00D6', (0x1234, argument), pointers={0xDD58: 0x5678}, rets={'232A:07C9': [said(text)]}, **kw)


def entry09bd(index=0, flag_word=0, words=(), colour=0, strings=None):
    """The state for 09BD: the entry 0 of the table DS:A52A (index, words +1 and +3, the colour index +5) and the strings at DS:0382 + 21 x index."""
    b = {0xA52A: index, 0xA52A + 5: colour}
    w = {0xA52A + 1: flag_word, 0xA52A + 3: 0x0202}
    for at, text in (strings or {}).items():
        for i, v in enumerate(text):
            b[at + i] = v
    return b, w


def run09bd(index=0, strings=None, args=(0, 0, 0), numbers=(), colour=0, words=(0x0101, 0x0202), colours=None):
    b, w = entry09bd(index, 0, (), colour, strings)
    if args[0]:
        b = {at + 6 * args[0] if 0xA52A <= at < 0xA52A + 6 else at: v for at, v in b.items()}
        w = {at + 6 * args[0] if 0xA52A <= at < 0xA52A + 6 else at: v for at, v in w.items()}
    w[0xA52A + 1], w[0xA52A + 3] = words
    for at, v in (colours or {}).items():
        b[at] = v
    return case('09BD', args, b=b, w=w, rets={'1B55:44DC': [said(n) for n in numbers]})


def name_at(index, text):
    return {0x382 + 0x15 * index: pstr(text)}


def d29e(clubs=(10, 20), alive=(1, 1), rows=None, positions=None, names=None, entries=None, refuse=(), fp_byte=0x55, ds=None, answers=None, d18=0, empty=()):
    """The state for D29E: the clubs DS:D6E4, D6E6, whether 0E7A keeps them, the rows of players `rows` {club: [11 ids]}, the position byte +6 of each player, the names of the clubs, the answers of 4F89 (by call), of 0098."""
    b = {0xD6E4: clubs[0], 0xD6E6: clubs[1], 0xD18: d18}
    for k, text in (ds or {}).items():
        for i, v in enumerate(text):
            b[k + i] = v
    table_rows, table_players, table_names = bytearray(0x2000), bytearray(0x2000), bytearray(0x2000)
    for club, ids in (rows or {}).items():
        for slot, player in enumerate(ids):
            table_rows[0x3E * club + 2 * slot:0x3E * club + 2 * slot + 2] = player.to_bytes(2, 'little')
    for player, position in (positions or {}).items():
        table_players[8 * player + 6] = position
    for club, text in (names or {}).items():
        table_names[16 * club:16 * club + len(text)] = text
    rets = {'1B55:0E7A': [int(bool(a)) for a in alive] * 2, '1B55:4F89': list((answers or {}).get('4F89', [])), '232A:0098': list((answers or {}).get('0098', []))}
    frame = bytearray(0x238)
    frame[0x218 + 0xC] = fp_byte
    return ('D29E', (0xFC00,), state(b), {0x4000: bytes(0x2000), 0x3A00: bytes(table_names), 0x3C00: bytes(table_players), 0x3E00: bytes(table_rows)},
            {**DEFAULT_POINTERS, 0xD7C2: 0x3E, 0xD7BA: 0, 0xD7B2: 0x10}, bytes(frame), rets, (1, True))


def eab6(x=3, available=2, clubs=(5, 6), good=(1, 1), rets=None, rowbytes=None, flag_byte=0, unlisted=None, pointers=None, extra=None):
    """The state for EAB6: `available` places (the clubs DS:D4FC ...), the table of the rows (byte +1, byte +2) of each club at the row x; `flag_byte` DS:(x + 0xA26A); `unlisted` the clubs of the loop D (DS:D826 ...)."""
    b = {0xD686: available, x + 0xA26A: flag_byte}
    for i, club in enumerate(clubs):
        b[0xD4FC + i] = club
    for i, club in enumerate(unlisted or ()):
        b[0xD826 + i] = club
    rows = bytearray(0x2000)
    for club in set(clubs) | set(unlisted or ()):
        at = row_at(club, x)
        rows[at + 1], rows[at + 2] = 0, 0
    for club, ok in zip(clubs, good):
        at = row_at(club, x)
        rows[at + 1], rows[at + 2] = (1, 1) if ok else (0, 0)
    for at, v in (rowbytes or {}).items():
        rows[at] = v
    return case('EAB6', (x,), b=b, w=extra, tables={0x4000: bytes(rows)}, rets=rets, pointers=pointers)


def E5EF(*values):
    return [{'ssrel': [(1, -7, bytes([v]))]} for v in values]


NAMED = [   # (claim, routine, args, regions, tables, pointers, frame, rets, entry)
    ('E479: the answer is 1 when the byte +1 of the row (the record 1, row 2 at DS:D7CA - 0xB1 + 0xAE x record + 3 x row) is set and the low nibble of the byte +2 is not 0 and the high nibble is 1 or less',) + e479(1, 2),
    ('E479: a row of the record 0 and of a later record (the record number is multiplied by 0xAE, the row by 3)',) + e479(3, 5, high=1),
    ('E479: the byte +1 zero gives 0',) + e479(1, 2, flag=0),
    ('E479: the low nibble zero gives 0',) + e479(1, 2, low=0),
    ('E479: a high nibble of 2 gives 0 (the nibble is taken from the byte +2 shifted by 4, a high nibble of 1 or less is accepted)',) + e479(1, 2, high=2),
    ('00D6: the number the 07C9 writes is cut to 5 characters; its last character is drawn at 0x23 of the scene (232A:052F first, with DS:19DE and DS:DD58)',) + draw00d6(pstr('1234567')),
    ('00D6: a number of 2 characters draws its first character at 0x1D too',) + draw00d6(pstr('45')),
    ('00D6: 1 character, and the empty string (the byte read is the length byte)',) + draw00d6(pstr('7')),
    ('00D6: the empty string',) + draw00d6(pstr('')),
    ('09BD: the first byte 0xFF of the entry (DS:A52A + 6 x entry) draws nothing',) + run09bd(index=0xFF),
    ('09BD: a name is blank-filled to 32 characters, drawn with the colour DS:D0C8 + the byte +5 at the places (b, c), twice when b is 4 or less (the second with DS:DD60)',) + run09bd(0, name_at(0, 'Ab'), (0, 4, 9), colour=1, colours={0xD0C9: 0x33}),
    ('09BD: only once when b is 5 or more',) + run09bd(0, name_at(0, 'Ab'), (0, 5, 9)),
    ('09BD: a name starting with the character 1 gets the number of the entry\'s word +1 in front of it',) + run09bd(0, name_at(0, '\x01Xy'), numbers=[pstr('17')]),
    ('09BD: a name ending with the character 1 loses it and gets a space and the number of the word +1',) + run09bd(0, name_at(0, 'Ab\x01'), numbers=[pstr('3')], words=(0x0101, 0x0202)),
    ('09BD: a name ending with the character 2 gets a space and the number of the word +3',) + run09bd(0, name_at(0, 'Ab\x02'), numbers=[pstr('44')]),
    ('09BD: both, and a name of 0x14 characters cut at 0x23',) + run09bd(0, name_at(0, '\x01' + 'z' * 18 + '\x02'), numbers=[pstr('5' * 9), pstr('6' * 9)]),
    ('09BD: the index is a signed byte (0xFE reads the string 42 bytes before DS:0382) and so is the colour byte (0xFE reads DS:D0C6)',) + run09bd(0xFE, name_at(-2, 'Neg'), colour=0xFE, colours={0xD0C6: 0x44, 0xD1C6: 0x55}),
    ('09BD: an empty name is blank-filled',) + run09bd(0, name_at(0, '')),
    ('09BD: the entry of the second row of the table (a = 1)',) + run09bd(0, name_at(0, 'Ab'), (1, 0, 0)),
] + [(claim,) + c for claim, c in [
    ('D29E: a club 0E7A refuses (answer with a low byte of 0) is kept, passed over; the answer is 1 and the byte at fp - 4 is given back', d29e(alive=(0, 0))),
    ('D29E: a club kept (0E7A non-zero): its 11 places are read (the words of the 62-byte row DS:D7C2 points at), 4F89 asked twice for each, a player 4F89 does not refuse is counted by his position (the byte +6 of his 8-byte row)',
     d29e(alive=(1, 0), rows={10: list(range(1, 12))}, positions={k: k % 3 for k in range(1, 12)}, answers={'0098': [0] * 20})),
    ('D29E: a free place (word 0) is counted in the last counter, and a player 4F89 refuses (with DS:D18 at 0) takes the club out: the message "insufficient players" (1: a place is free) and, answered 0, "ineligible player" (1)',
     d29e(alive=(1, 0), rows={10: [1, 0, 3]}, names={10: b'\x04Town'}, answers={'4F89': [0, 0, 0, 0, 5, 5, 0, 0, 0, 0], '0098': [0, 0]})),
    ('D29E: the second message is not asked when the first one is answered non-zero', d29e(alive=(1, 0), rows={10: [1]}, names={10: b'\x04Town'}, answers={'4F89': [5, 5], '0098': [1]})),
    ('D29E: DS:D18 non-zero: 4F89 is asked once for each player and a refusal does not take the club out', d29e(alive=(1, 0), rows={10: [1, 2]}, d18=1, answers={'4F89': [5, 5], '0098': [0] * 20})),
    ('D29E: the first position with more than one player: "too many" (1) answered non-zero takes the club out', d29e(alive=(1, 0), rows={10: [1, 2]}, positions={1: 0, 2: 0}, ds={0x8724: b'\x03GKs'}, answers={'0098': [1]})),
    ('D29E: no player of the first position: "has no" (the position DS:8724) answered non-zero takes the club out, answered 0 keeps it', d29e(alive=(1, 0), rows={10: [1]}, positions={1: 5}, ds={0x8724: b'\x02GK'}, answers={'0098': [0, 1]})),
    ('D29E: a position of 4 or more players (a counter above 3): "has too many <position j>s" (DS:8724 + 19 x j) answered non-zero takes the club out and ends the loop', d29e(alive=(1, 0), rows={10: [1, 2, 3, 4]}, positions={1: 2, 2: 2, 3: 2, 4: 2}, ds={0x8724 + 0x13 * 2: b'\x02DF'}, answers={'0098': [0, 0, 0, 1, 0, 0]})),
    ('D29E: both clubs kept give 1, the second refused gives 0', d29e(alive=(1, 1), rows={10: [1], 20: [2]}, positions={1: 1, 2: 1}, answers={'4F89': [0, 0, 0, 0, 5, 5], '0098': [0] * 40})),
    ('D29E: a position byte of 0xE and 0xF writes the counters at bp-2 (the free-place counter) and bp-1 (the answer)', d29e(alive=(1, 0), rows={10: [1, 2]}, positions={1: 0xE, 2: 0xF}, answers={'0098': [0] * 30})),
]] + [(claim,) + c for claim, c in [
    ('EAB6: no place (DS:D686 = 0): no loop of the places, the loop of the unlisted clubs only; DS:D084 and DS:D144, D146 are cleared', eab6(available=0, clubs=(), flag_byte=1)),
    ('EAB6: a place whose row passes E479 and 1B99 sets DS:D084 to the club (the last such place)', eab6(available=2, clubs=(5, 6), good=(1, 1), rets={'1998:1B99': [1, 1, 1, 1, 0, 0]}, flag_byte=1)),
    ('EAB6: a place 1B99 refuses leaves DS:D084 (cleared by 0C58 or at the start)', eab6(available=2, clubs=(5, 6), good=(1, 0), rets={'1998:1B99': [0, 0, 1, 0]}, flag_byte=1)),
    ('EAB6: the second loop draws a place with E5EF(1); the byte [bp-7] it sets takes E1F2 and E679', eab6(available=1, clubs=(5,), rets={'1998:1B99': [1, 1, 1], '0AB9:E5EF': E5EF(1, 0)}, flag_byte=1)),
    ('EAB6: the third loop shows each place: progress (i x 0x50) / n, the 0xA0-byte move, 0C58 non-zero ends with 099B and D084 := 0', eab6(available=2, clubs=(5, 6), rets={'1998:1B99': [0] * 8, '24BC:0C58': [0, 1]}, flag_byte=1)),
    ('EAB6: the byte DS:A26A + x zero: 9840 and the 0x60 clubs from DS:D826 whose row byte +1 is 0 get two 076D draws (minus 1), 9CAC and 1998:1897', eab6(available=0, clubs=(), flag_byte=0, unlisted=[7, 8], rets={'232A:076D': [0, 3, 5, 1]})),
    ('EAB6: DS:D084 set at the end shows the message DS:4EDA; and the byte DS:A26A + x non-zero calls E87A', eab6(available=1, clubs=(5,), rets={'1998:1B99': [1, 1, 1], '24BC:0C58': [0]}, flag_byte=2)),
]]


def N(claim, *a, **kw):
    return (claim,) + case(*a, **kw)


def B(*a, **kw):
    return case(*a, **kw)


def boundary_cases():
    """The thresholds, each side of them."""
    cases = []
    for high in range(16):                                 # E479: the high nibble up to 1, the low nibble from 1, the flag byte
        for low in (0, 1, 0xF):
            for flag in (0, 1, 0xFF):
                cases.append(B('E479', (2, 3), rows={row_at(2, 3) + 1: flag, row_at(2, 3) + 2: high << 4 | low}))
    for length in range(9):                                # 00D6: the length of the number against 5 and 2
        cases.append(draw00d6(pstr('987654321'[:length]), argument=length)[0:])
    for b in (0, 3, 4, 5, 6, 0x104, 0xFFFF):              # 09BD: the places, a word compared with 4 (unsigned), the bytes pushed
        for index in (0, 1, 0xFE, 0xFF):
            cases.append(run09bd(index, {**name_at(0, 'AB'), **name_at(1, 'C\x01'), **name_at(-1, '\x01D'), **name_at(-2, 'E\x02')}, (0, b, 0x1FF), numbers=[pstr('12'), pstr('34')], colour=index & 0xF))
    for length in (0x1E, 0x1F, 0x20, 0x21, 0x22, 0x23, 0x24, 0x30):       # the name's length against 0x23 (the copy) and 0x20 (the blanks)
        for mark in ('', '\x01', '\x02'):
            text = ('A' * length)[:length - len(mark)] + mark
            cases.append(run09bd(0, name_at(0, text), numbers=[pstr('7'), pstr('8')]))
        cases.append(run09bd(0, name_at(0, '\x01' + 'B' * (length - 1)), numbers=[pstr('9' * length)]))
    for number in (0, 1, 2, 3, 4, 5):
        for position in (1, 2, 4):
            cases.append(d29e_counters(number, position))
    for free in (0, 1, 2):                                 # D29E: the free places against 0 (the refusal of a player takes the club out)
        ids = [1] + [0] * free + list(range(2, 11 - free))
        cases.append(d29e(alive=(1, 0), rows={10: ids[:11]}, names={10: b'\x04Town'}, answers={'4F89': [5, 5] + [0] * 40, '0098': [0] * 40}))
    for gap in (-1, 0, 1):                                 # 09BD: a string of 0xFF characters at the most (a number of 255 - t + gap characters in front of a name of t)
        for first in (True, False):
            text = ('\x01' if first else '') + 'N' * 0x10
            cases.append(run09bd(0, name_at(0, text if first else text + '\x01'), numbers=[pstr('7' * (0xFF - 0x11 + gap)), pstr('8' * (0xFF - 0x11 + gap))]))
    for size in (0, 1, 2, 3, 5, 0x2F):
        for x in (0, 3, 0x1F):
            cases.append(eab6(x=x, available=size, clubs=tuple(range(size)), good=(1,) * size, rets={'1998:1B99': [1] * 9, '24BC:0C58': [0] * 5 + [1], '0AB9:E5EF': E5EF(*([1] * 40))},
                              flag_byte=x & 1, unlisted=[3, 4]))
    return cases


def d29e_counters(count, position):
    """`count` players of the position `position` in the club 10 (the counters against 1 and 3)."""
    ids = list(range(1, count + 1))
    return d29e(alive=(1, 0), rows={10: ids}, positions={k: position for k in ids}, ds={0x8724: pstr('P'), 0x8724 + 0x13 * position: pstr('Q')}, answers={'0098': [0] * 40})


def named_problems(named=None, model=MODEL):
    problems = []
    guarded(model)
    for claim, name, args, regions, tables, pointers, frame, rets, entry in (NAMED if named is None else named):
        want = machine(name, args, regions, tables, pointers, frame, rets, entry)
        got = model.rule(name, args, regions, tables, pointers, frame, rets, entry)
        if differs(want, got, name) or 'error' in want:
            problems.append(f'{claim}: the routine and the rule differ')
    return problems


def digest(raw):
    return hashlib.sha256(raw).hexdigest()[:16]


def build_record():
    cases = []
    for claim, name, args, regions, tables, pointers, frame, rets, entry in NAMED:
        out = machine(name, args, regions, tables, pointers, frame, rets, entry)
        cases.append({'claim': claim, 'routine': name, 'value': out['ax'] & ((1 << WIDTHS.get(name, 16)) - 1), 'calls': [[x.hex() if isinstance(x, bytes) else x for x in c] for c in out['calls']],
                      'regions': {f'{lo:04X}': digest(raw) for lo, raw in out['regions'].items()}, 'tables': {f'{seg:04X}': digest(raw) for seg, raw in out['tables'].items()},
                      'frame': digest(out['frame']), 'balanced': out['balanced']})
    return {'task': 'T462', 'what': 'the effects of the routines 0AB9:E479, 00D6, 09BD, D29E and EAB6 run as machine code from the listing bytes (the answer, the calls to the stubbed routines with the words they see, digests of the memory after)', 'cases': cases}


def record_problems(record=None):
    record = json.loads(RECORD.read_text()) if record is None else record
    want = json.loads(json.dumps(build_record()))
    problems = []
    for old, new in zip(record.get('cases', []), want['cases']):
        if old != new:
            problems.append(f'the record holds {old["claim"]}: {old["value"]} {old["calls"][:4]}, the routine gives {new["value"]} {new["calls"][:4]}')
    if len(record.get('cases', [])) != len(want['cases']):
        problems.append('the record and the cases differ in number')
    return problems


def check():
    problems = listing_problems() + named_problems() + comparison_problems() + record_problems()
    for p in problems[:30]:
        print('FAIL', p)
    if problems:
        return 1
    print(f'T462 ok: {len(PINS)} routines pinned, {len(CITED)} instructions, {len(NAMED)} named calls, {sum(c for _, c in FUZZ)} random calls, '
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
