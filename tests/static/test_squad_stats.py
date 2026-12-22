"""T468 (F463): `01EF:198E`, `19B7`, `1C5B` and `1D7A` read as machine code: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import resource
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t468_check", ROOT / "runs/T468/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0006_01.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_a_stub_that_pops_what_the_return_does_not_is_found():
    callees = [c for c in check.CALLEES if c[2] == '0EE3']
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 4')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=callees) == []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280) and the stack bytes it names."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
        for key in spec['ss']:
            assert 0 <= key < 0x10000, claim
    state = check.build_state('1D7A', (), check.call('1D7A', (), ds={0xDE88: 9}, ss={0x8000: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8000] == 7
    state = check.build_state('198E', (1, 2, 3, 4), check.call('198E', (1, 2, 3, 4), ss={0xFFEE: 9})[2])
    assert state['ss'][0xFFEE:0xFFF0] == (1).to_bytes(2, 'little')          # the arguments are pushed after the bytes of the case


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 1000


def test_every_routine_returns_balanced_and_the_machine_is_run_for_real():
    """The routines pop what their `ret n` pops, the callees `19B7` runs for real are watched (the fill and `198E`), and `198E` stores through the frame it is given."""
    for name in check.NAMES:
        case = next(n for n in check.NAMED if n[1] == name)
        got = check.machine(*case[1:4])
        assert got['balanced'] is True, name
    got = check.machine(*next(n for n in check.NAMED if n[0].startswith('19B7: the eight categories'))[1:4])
    assert [c[0] for c in got['calls'][:2]] == ['0222', '0222'] and any(c[0] == '198E' for c in got['calls'])
    got = check.machine(*next(n for n in check.NAMED if n[0].startswith('198E: the holder'))[1:4])
    assert sorted(got['diff']['ss']) == [(0xFEE0, 0x34), (0xFEE1, 0x12), (0xFEF0, 5), (0xFEF1, 3)] and got['value'] == [6, 0x1234]


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864', 'DS_SEG = 0x2865'),
    ('SS_SEG = 0x9000', 'SS_SEG = 0x9001'),
    ('CS_SEG = 0x01EF', 'CS_SEG = 0x01EE'),
    ('P8_AT = 0xD7BA', 'P8_AT = 0xD7BE'),
    ('P15_AT = 0xD7BE', 'P15_AT = 0xD7BA'),
    ('CLUB62_AT = 0xD7C2', 'CLUB62_AT = 0xD7C6'),
    ('CLUB12_AT = 0xD7C6', 'CLUB12_AT = 0xD7C2'),
    ('REC_AT = 0xD7D2', 'REC_AT = 0xD7C2'),
    ("SEGMENTS = {0x4000: 'p8', 0x5000: 'p15', 0x6000: 'club62', 0x7000: 'club12', 0x8000: 'rec'}", "SEGMENTS = {0x4000: 'p15', 0x5000: 'p8', 0x6000: 'club62', 0x7000: 'club12', 0x8000: 'rec'}"),
    ("SEGMENTS = {0x4000: 'p8', 0x5000: 'p15', 0x6000: 'club62', 0x7000: 'club12', 0x8000: 'rec'}", "SEGMENTS = {0x4000: 'p8', 0x5000: 'p15', 0x6000: 'club12', 0x7000: 'club62', 0x8000: 'rec'}"),
    ("FAR = ('1D7A',)", "FAR = ('1D7A', '1C5B')"),
    ('TABLE = 0xD7D5 ', 'TABLE = 0xD7D6 '),
    ('SCREEN = 0xDD5C ', 'SCREEN = 0xDD5D '),
    ('IDS = 0xD5AA ', 'IDS = 0xD5AC '),
    ('KIND = 0x8708 ', 'KIND = 0x8709 '),
    ('KIND2 = 0x8716 ', 'KIND2 = 0x8717 '),
    ('GATE = 0xDE88 ', 'GATE = 0xDE89 '),
    ('DIVISION = 0xDCB9 ', 'DIVISION = 0xDCBA '),
    ('LETTER = 0xA23C ', 'LETTER = 0xA23D '),
    ('TITLE = 0xDCE6 ', 'TITLE = 0xDCE7 '),
    ('(1, 8, 2, True)', '(1, 8, 2, False)'),
    ('(2, 8, 2, False)', '(2, 8, 2, True)'),
    ('(3, 0xA, 2, False)', '(3, 8, 2, False)'),
    ('(4, 0xA, 2, True)', '(4, 0xA, 1, True)'),
    ('(5, 2, 1, True)', '(5, 3, 1, True)'),
    ('(6, 6, 1, True)', '(6, 7, 1, True)'),
    ('(7, 3, 1, True)', '(7, 2, 1, True)'),
    ('(8, 7, 1, True)', '(8, 6, 1, True)'),
    ('(5, 2, 1, True), (6, 6, 1, True)', '(6, 2, 1, True), (5, 6, 1, True)'),
    ('(8, 7, 1, True)', '(8, 7, 1, False)'),
    ('(5, 2, 1, True)', '(5, 2, 2, True)'),
    ('bp = START - 2 * len(args) - (4 if name in FAR else 2) - 2', 'bp = START - 2 * len(args) - (2 if name in FAR else 4) - 2'),
    ("queue[callee].pop(0) if queue.get(callee) else 0", "queue[callee].pop(0) if queue.get(callee) else 1"),
    ('            ds[at] = value', '            ds[at + 1] = value'),
    ("            ss[words[1]] = effects['ptr']", "            ss[words[1] + 1] = effects['ptr']"),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        put(frame + 2 * kind - 0x16, holder)', '        put(frame + 2 * kind - 0x17, holder)'),
    ('        put(frame + 2 * kind - 0x26, value)', '        put(frame + 2 * kind - 0x25, value)'),
    ('        put(frame + 2 * kind - 0x26, value)', '        put(frame + kind - 0x26, value)'),
    ('        put(frame + 2 * kind - 0x26, value)', '        put(frame + 2 * kind - 0x26, value & 0xFF)'),
    ('        dx = sword(bp + 0xA)', '        dx = sword(bp + 8)'),
    ('        put(sword(bp + 4) + ax - 0x16, dx)', '        put(sword(bp + 4) + ax - 0x15, dx)'),
    ('        dx = sword(bp + 6)', '        dx = sword(bp + 4)'),
    ('        put(sword(bp + 4) + ax - 0x26, dx)', '        put(sword(bp + 4) + ax - 0x27, dx)'),
    ('        value = (ax, dx)', '        value = (dx, ax)'),
    ('        ax = sword(bp + 8) * 2 & 0xFFFF\n        put(sword(bp + 4) + ax - 0x16, dx)', '        ax = sword(bp + 8) & 0xFFFF\n        put(sword(bp + 4) + ax - 0x16, dx)'),
    ('        ax = sword(bp + 8) * 2 & 0xFFFF\n        put(sword(bp + 4) + ax - 0x26, dx)', '        ax = sword(bp + 6) * 2 & 0xFFFF\n        put(sword(bp + 4) + ax - 0x26, dx)'),
    ('        ax = sword(bp + 8) * 2 & 0xFFFF\n        put(sword(bp + 4) + ax - 0x26, dx)', '        ax = sword(bp + 8) * 2 & 0x7FFF\n        put(sword(bp + 4) + ax - 0x26, dx)'),
    ('low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFFF', 'low = ((sbyte(sword(bp + 4)) - 1) * 16 + 1) & 0xFFFF'),
    ('low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFFF', 'low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 2) & 0xFFFF'),
    ('low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFFF', 'low = ((sbyte(sword(bp + 4) - 1) - 1) * 15 + 1) & 0xFFFF'),
    ('low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFFF', 'low = ((sbyte(sword(bp + 4) - 1)) * 16 + 1) & 0xFFFF'),
    ('low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFFF', 'low = ((sbyte(sword(bp + 4) - 1) - 1) * 16 + 1) & 0xFFF'),
    ('        put(bp - 4, low)', '        put(bp - 4, low + 1)'),
    ('        for at in (bp - 0x24, bp - 0x14):', '        for at in (bp - 0x24, bp - 0x13):'),
    ('        for at in (bp - 0x24, bp - 0x14):', '        for at in (bp - 0x25, bp - 0x14):'),
    ("calls.append(('0222', SS_SEG, at & 0xFFFF, 0x10, 0))", "calls.append(('0222', SS_SEG, at & 0xFFFF, 0xF, 0))"),
    ('            for k in range(0x10):', '            for k in range(0xF):'),
    ('                ss[(at + k) & 0xFFFF] = 0', '                ss[(at + k) & 0xFFFF] = 1'),
    ('        put(bp - 0x22, 0xFF)', '        put(bp - 0x22, 0xFFFF)'),
    ('        put(bp - 0x20, 0xFF)', '        put(bp - 0x20, 0x7F)'),
    ('        put(bp - 0x20, 0xFF)', '        put(bp - 0x1E, 0xFF)'),
    ('        high = (low + 0xF) & 0xFFFF', '        high = (low + 0x10) & 0xFFFF'),
    ('        put(bp - 0x28, high)', '        put(bp - 0x27, high)'),
    ('        if high - low == 0xF:', '        if high - low != 0xF:'),
    ('        if high - low == 0xF:', '        if high - low <= 0xF:'),
    ('                club = ds[(row + TABLE) & 0xFFFF]', '                club = ds[(row + TABLE + 1) & 0xFFFF]'),
    ('                at = (base + 12 * club - 12) & 0xFFFF', '                at = (base + 11 * club - 12) & 0xFFFF'),
    ('                at = (base + 12 * club - 12) & 0xFFFF', '                at = (base + 12 * club - 11) & 0xFFFF'),
    ('                at = (base + 12 * club - 12) & 0xFFFF', '                at = (base + 12 * (club & 0x7F) - 12) & 0xFFFF'),
    ('                put(bp - 0x2C, at)', '                put(bp - 0x2B, at)'),
    ('                put(bp - 0x2A, word(CLUB12_AT + 2))', '                put(bp - 0x2A, word(CLUB12_AT))'),
    ('(clubs[(at + field + 1) & 0xFFFF] << 8 if width == 2 else 0)', '(clubs[(at + field + 1) & 0xFFFF] << 8 if width == 1 else 0)'),
    ('(clubs[(at + field + 1) & 0xFFFF] << 8 if width == 2 else 0)', '(clubs[(at + field + 1) & 0xFFFF] << 7 if width == 2 else 0)'),
    ('(clubs[(at + field + 1) & 0xFFFF] << 8 if width == 2 else 0)', '(clubs[(at + field + 2) & 0xFFFF] << 8 if width == 2 else 0)'),
    ('                    held = sword(bp + 2 * kind - 0x26)', '                    held = sword(bp + 2 * kind - 0x24)'),
    ('                    held = sword(bp + 2 * kind - 0x26)', '                    held = sbyte(bp + 2 * kind - 0x26)'),
    ('                    if found > held if larger else found < held:', '                    if found >= held if larger else found < held:'),
    ('                    if found > held if larger else found < held:', '                    if found > held if larger else found <= held:'),
    ('                    if found > held if larger else found < held:', '                    if found > held if not larger else found < held:'),
    ("calls.append(('198E', club, kind, found, bp))", "calls.append(('198E', kind, club, found, bp))"),
    ("calls.append(('198E', club, kind, found, bp))", "calls.append(('198E', club, kind, found, bp - 2))"),
    ('                        store(bp, kind, found, club)', '                        store(bp, kind, found, kind)'),
    ('                        store(bp, kind, found, club)', '                        store(bp, kind, found & 0xFF, club)'),
    ('                row = (row + 1) & 0xFFFF', '                row = (row + 2) & 0xFFFF'),
    ('        for kind in range(1, 9):', '        for kind in range(1, 8):'),
    ('        for kind in range(1, 9):', '        for kind in range(2, 9):'),
    ('            holder = sword(bp + 2 * kind - 0x16)', '            holder = sword(bp + 2 * kind - 0x14)'),
    ('            if holder != 0:', '            if holder == 0:'),
    ('            if holder != 0:', '            if holder != 1:'),
    ("stub('0EE3', holder, kind + 5, 0x3E)", "stub('0EE3', holder, kind + 6, 0x3E)"),
    ("stub('0EE3', holder, kind + 5, 0x3E)", "stub('0EE3', holder, kind + 5, 0x3F)"),
    ("stub('07C9', SS_SEG, bp - 0x126, 0, sword(bp + 2 * kind - 0x26))", "stub('07C9', SS_SEG, bp - 0x126, 0, sword(bp + 2 * kind - 0x24))"),
    ("stub('07C9', SS_SEG, bp - 0x126, 0, sword(bp + 2 * kind - 0x26))", "stub('07C9', SS_SEG, bp - 0x125, 0, sword(bp + 2 * kind - 0x26))"),
    ("stub('0283', SS_SEG, bp - 0x126, kind + 5, 0x50, DS_SEG, SCREEN)", "stub('0283', SS_SEG, bp - 0x126, kind + 5, 0x51, DS_SEG, SCREEN)"),
    ("stub('0283', SS_SEG, bp - 0x126, kind + 5, 0x50, DS_SEG, SCREEN)", "stub('0283', SS_SEG, bp - 0x126, kind + 4, 0x50, DS_SEG, SCREEN)"),
    ('        ss[(bp - 0x25) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 1) & 0xFF', '        ss[(bp - 0x25) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 2) & 0xFF'),
    ('        ss[(bp - 0x25) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 1) & 0xFF', '        ss[(bp - 0x24) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 1) & 0xFF'),
    ('        ss[(bp - 0x25) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 1) & 0xFF', '        ss[(bp - 0x25) & 0xFFFF] = (sbyte(sword(bp + 4) - 1) - 1) & 0x7F'),
    ('        for row in range(1, 5):', '        for row in range(1, 4):'),
    ('        for row in range(1, 5):', '        for row in range(0, 5):'),
    ('            put(bp - 0x2A, base)', '            put(bp - 0x2A, base + 1)'),
    ('            put(bp - 0x28, word(REC_AT + 2))', '            put(bp - 0x28, word(REC_AT))'),
    ('((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 2)', '((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 3)'),
    ('((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 2)', '((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x80)) << 2)'),
    ('((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 2)', '((sbyte(bp - 0x25)) << 2)'),
    ('((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 2) + row) & 0xFFFF', '((sbyte(bp - 0x25) - 0x100 * (sbyte(bp - 0x25) > 0x7F)) << 2) + row) & 0xFFF'),
    ('            if recs[(at + 0x2F) & 0xFFFF] != 0:', '            if recs[(at + 0x2F) & 0xFFFF] == 0:'),
    ('            if recs[(at + 0x2F) & 0xFFFF] != 0:', '            if recs[(at + 0x30) & 0xFFFF] != 0:'),
    ("stub('0EE3', recs[(at + 0x2F) & 0xFFFF], row + 0x10, 0x3E)", "stub('0EE3', recs[(at + 0x2F) & 0xFFFF], row + 0x11, 0x3E)"),
    ("stub('0EE3', recs[(at + 0x2F) & 0xFFFF], row + 0x10, 0x3E)", "stub('0EE3', recs[(at + 0x2F) & 0xFFFF] & 0x7F, row + 0x10, 0x3E)"),
    ("stub('07C9', SS_SEG, bp - 0x12A, 0, recs[(at + 0x43) & 0xFFFF])", "stub('07C9', SS_SEG, bp - 0x12A, 0, recs[(at + 0x44) & 0xFFFF])"),
    ("stub('07C9', SS_SEG, bp - 0x12A, 0, recs[(at + 0x43) & 0xFFFF])", "stub('07C9', SS_SEG, bp - 0x129, 0, recs[(at + 0x43) & 0xFFFF])"),
    ("stub('0283', SS_SEG, bp - 0x12A, row + 0x10, 0x50, DS_SEG, SCREEN)", "stub('0283', SS_SEG, bp - 0x12A, row + 0x10, 0x51, DS_SEG, SCREEN)"),
    ("stub('0283', SS_SEG, bp - 0x12A, row + 0x10, 0x50, DS_SEG, SCREEN)", "stub('0283', SS_SEG, bp - 0x12A, row + 0x11, 0x50, DS_SEG, SCREEN)"),
    ('        for row in range(1, 21):', '        for row in range(1, 20):'),
    ('        for row in range(1, 21):', '        for row in range(0, 21):'),
    ('            put(bp - 2, row)\n            player', '            put(bp - 2, row + 1)\n            player'),
    ('            put(bp - 4, player)', '            put(bp - 4, player & 0xFF)'),
    ('            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)', '            player = word(IDS + 0x27 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)'),
    ('            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)', '            player = word(IDS + 0x28 * (ss[(bp + 4) & 0xFFFF] - 0x100 * (ss[(bp + 4) & 0xFFFF] > 0x7F)) + 2 * row)'),
    ('            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)', '            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF]) + 2 * row)'),
    ('            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)', '            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x80)) + 2 * row)'),
    ('            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row)', '            player = word(IDS + 0x28 * (ss[(bp + 6) & 0xFFFF] - 0x100 * (ss[(bp + 6) & 0xFFFF] > 0x7F)) + 2 * row + 2)'),
    ('            at = (base + (player << 3)) & 0xFFFF', '            at = (base + (player << 4)) & 0xFFFF'),
    ('            at = (base + (player << 3)) & 0xFFFF', '            at = (base + ((player & 0xFFF) << 3)) & 0xFFFF'),
    ('            position = players[(at + 6) & 0xFFFF]', '            position = players[(at + 5) & 0xFFFF]'),
    ("stub('0C6F', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, ds[(KIND2 + position) & 0xFFFF])", "stub('0C6F', ds[(KIND2 + position) & 0xFFFF], SS_SEG, bp - 0x104, ds[(KIND + position) & 0xFFFF])"),
    ("stub('0C6F', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, ds[(KIND2 + position) & 0xFFFF])", "stub('0C6F', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x103, ds[(KIND2 + position) & 0xFFFF])"),
    ("stub('041B', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, row + 3, 4, DS_SEG, SCREEN)", "stub('041B', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, row + 4, 4, DS_SEG, SCREEN)"),
    ("stub('041B', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, row + 3, 4, DS_SEG, SCREEN)", "stub('041B', ds[(KIND + position) & 0xFFFF], SS_SEG, bp - 0x104, row + 3, 5, DS_SEG, SCREEN)"),
    ("stub('44DC', SS_SEG, bp - 0x104, player)", "stub('44DC', SS_SEG, bp - 0x104, player & 0xFF)"),
    ("stub('44DC', SS_SEG, bp - 0x104, player)", "stub('44DC', SS_SEG, bp - 0x104, position)"),
    ("stub('039D', SS_SEG, bp - 0x104, row + 3, 6, DS_SEG, SCREEN)", "stub('039D', SS_SEG, bp - 0x104, row + 3, 7, DS_SEG, SCREEN)"),
    ('extra[(base15 + 15 * player + 5) & 0xFFFF]', 'extra[(base15 + 16 * player + 5) & 0xFFFF]'),
    ('extra[(base15 + 15 * player + 5) & 0xFFFF]', 'extra[(base15 + 15 * player + 6) & 0xFFFF]'),
    ('extra[(base15 + 15 * player + 5) & 0xFFFF]', 'extra[(base15 + 15 * (player & 0xFFF) + 5) & 0xFFFF]'),
    ("stub('0283', SS_SEG, bp - 0x104, row + 3, 0x24, DS_SEG, SCREEN)", "stub('0283', SS_SEG, bp - 0x104, row + 3, 0x25, DS_SEG, SCREEN)"),
    ("stub('0EE3', players[at], row + 3, 0x12)", "stub('0EE3', players[(at + 1) & 0xFFFF], row + 3, 0x12)"),
    ("stub('0EE3', players[at], row + 3, 0x12)", "stub('0EE3', players[at], row + 3, 0x13)"),
    ('        gate = recs[base] < 9', '        gate = recs[base] <= 9'),
    ('        gate = recs[base] < 9', '        gate = recs[base] < 8'),
    ('        gate = recs[base] < 9', '        gate = recs[(base + 1) & 0xFFFF] < 9'),
    ("if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:", "if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50):"),
    ("if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:", "if stub('0098', st['ax'] | gate, CS_SEG, 0x1D50) & 0xFF:"),
    ("if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:", "if stub('0098', gate, CS_SEG, 0x1D50) & 0xFF:"),
    ("if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:", "if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D51) & 0xFF:"),
    ("if stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:", "if not stub('0098', st['ax'] & 0xFF00 | gate, CS_SEG, 0x1D50) & 0xFF:"),
    ('        put(bp - 8, base)', '        put(bp - 8, base + 1)'),
    ('        put(bp - 6, word(REC_AT + 2))', '        put(bp - 6, word(REC_AT))'),
    ('        put(bp - 4, 1)', '        put(bp - 4, 2)'),
    ('        for _ in range(5):', '        for _ in range(4):'),
    ('        for _ in range(5):', '        for _ in range(6):'),
    ("stub('4694', SS_SEG, bp - 4)", "stub('4694', SS_SEG, bp - 3)"),
    ('        ss[(bp - 1) & 0xFFFF] = 1\n        club', '        ss[(bp - 1) & 0xFFFF] = 2\n        club'),
    ('club = ds[(recs[(base + 4) & 0xFFFF] + DIVISION) & 0xFFFF]', 'club = ds[(recs[(base + 3) & 0xFFFF] + DIVISION) & 0xFFFF]'),
    ('        if club != 0:', '        if club == 0:'),
    ('clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0xFF', 'clubs[(base62 + 0x3E * club - 6) & 0xFFFF] + 1) & 0xFF'),
    ('clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0xFF', 'clubs[(base62 + 0x3D * club - 7) & 0xFFFF] + 1) & 0xFF'),
    ('clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0xFF', 'clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 2) & 0xFF'),
    ('clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0xFF', 'clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0x7F'),
    ('clubs[(base62 + 0x3E * club - 7) & 0xFFFF] + 1) & 0xFF', 'clubs[(base62 + 0x3E * (club & 0x7F) - 7) & 0xFFFF] + 1) & 0xFF'),
    ("stub('052F', DS_SEG, 0x3376, DS_SEG, SCREEN)", "stub('052F', DS_SEG, 0x3377, DS_SEG, SCREEN)"),
    ("stub('052F', DS_SEG, 0x6322, DS_SEG, SCREEN)", "stub('052F', DS_SEG, 0x6323, DS_SEG, SCREEN)"),
    ('            division = (sbyte(bp - 1) - 1) & 0xFFFF', '            division = (sbyte(bp - 1) - 1) & 0xFF'),
    ('            division = (sbyte(bp - 1) - 1) & 0xFFFF', '            division = (sbyte(bp - 1)) & 0xFFFF'),
    ('            sign = division & 0x80', '            sign = division & 0x40'),
    ('            di = (division & 0xFF) - 0x100 * (sign != 0) ', '            di = (division & 0xFF) - 0x80 * (sign != 0) '),
    ('            di = (division & 0xFF) - 0x100 * (sign != 0) ', '            di = (division & 0xFF) '),
    ("stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF]", "stub('041B', 0xFE00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF]"),
    ("stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF]", "stub('041B', ds[(di + LETTER) & 0xFFFF]"),
    ("stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 4) + TITLE) & 0xFFFF, 1, 0x29, DS_SEG, SCREEN)", "stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 3) + TITLE) & 0xFFFF, 1, 0x29, DS_SEG, SCREEN)"),
    ("stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 4) + TITLE) & 0xFFFF, 1, 0x29, DS_SEG, SCREEN)", "stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 4) + TITLE) & 0xFFFF, 1, 0x28, DS_SEG, SCREEN)"),
    ("stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 4) + TITLE) & 0xFFFF, 1, 0x29, DS_SEG, SCREEN)", "stub('041B', 0xFF00 * (sign != 0) | ds[(di + LETTER) & 0xFFFF], DS_SEG, ((di << 4) + TITLE) & 0xFFFF, 0, 0x29, DS_SEG, SCREEN)"),
    ("stub('1C5B', division, bp)", "stub('1C5B', division & 0xFF, bp)"),
    ("stub('1C5B', division, bp)", "stub('1C5B', division, bp - 2)"),
    ("stub('19B7', bp)", "stub('19B7', bp + 2)"),
    ("stub('0A12', word(SCREEN + 2), word(SCREEN), word(SCREEN - 2), word(SCREEN - 4), 0xFA0)", "stub('0A12', word(SCREEN), word(SCREEN + 2), word(SCREEN - 2), word(SCREEN - 4), 0xFA0)"),
    ("stub('0A12', word(SCREEN + 2), word(SCREEN), word(SCREEN - 2), word(SCREEN - 4), 0xFA0)", "stub('0A12', word(SCREEN + 2), word(SCREEN), word(SCREEN - 4), word(SCREEN - 2), 0xFA0)"),
    ("stub('0A12', word(SCREEN + 2), word(SCREEN), word(SCREEN - 2), word(SCREEN - 4), 0xFA0)", "stub('0A12', word(SCREEN + 2), word(SCREEN), word(SCREEN - 2), word(SCREEN - 4), 0xFA1)"),
    ('            if ds[GATE] == 2:', '            if ds[GATE] == 3:'),
    ('                ds[GATE] = 6', '                ds[GATE] = 7'),
    ('            elif 0xE <= ds[GATE] <= 0xF:', '            elif 0xD <= ds[GATE] <= 0xF:'),
    ('            elif 0xE <= ds[GATE] <= 0xF:', '            elif 0xF <= ds[GATE] <= 0xF:'),
    ('            elif 0xE <= ds[GATE] <= 0xF:', '            elif 0xE <= ds[GATE] <= 0x10:'),
    ('            elif 0xE <= ds[GATE] <= 0xF:', '            elif 0xE <= ds[GATE] < 0xF:'),
    ('                ds[GATE] = 5', '                ds[GATE] = 4'),
    ("stub('0EC4', SS_SEG, bp - 1, 5, ds[GATE])", "stub('0EC4', SS_SEG, bp - 1, 6, ds[GATE])"),
    ("stub('0EC4', SS_SEG, bp - 1, 5, ds[GATE])", "stub('0EC4', SS_SEG, bp - 2, 5, ds[GATE])"),
    ('            if ds[GATE] == 1:', '            if ds[GATE] == 0:'),
    ("        raise KeyError(name)\n    return value, calls,", "        raise KeyError(name)\n    return 0, calls,"),
]


def _mutant_cap(old_limit):
    """The address-space cap for one mutant: 6 GiB above what the process already maps (the tests before it in a CI chunk
    can leave it large), never above the limits already set."""
    size = 0
    with open('/proc/self/status') as status:
        for line in status:
            if line.startswith('VmSize:'):
                size = int(line.split()[1]) * 1024
    cap = size + (6 << 30)
    for limit in old_limit:
        if limit != resource.RLIM_INFINITY:
            cap = min(cap, limit)
    return cap


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (_mutant_cap(old_limit), old_limit[1]))      # a looping mutant fails with MemoryError, not an OOM kill
    signal.alarm(20)                        # a wrong reading may loop for ever (and grow the list of calls): that too is a rule found wrong, found by the alarm well before the memory cap
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
    except (MutantTimeout, MemoryError):    # a runaway mutant: the rule is found wrong (the real rule stays far below the cap)
        found = True
    finally:
        signal.alarm(0)
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
