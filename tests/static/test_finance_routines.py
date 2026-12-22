"""T484 (F479): `06E8:021A` (with `01DF`), `2B23`, `2D45` and `3B6B` read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t484_check", ROOT / "runs/T484/check.py")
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
    callees = [c for c in check.CALLEES if c[2] == '49D7']
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 4')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'ret 2')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=callees) == []
    big = [c for c in check.CALLEES if c[2] == '041B']          # seven words: a hex count
    assert big[0][4] == 'retf 0xe' and check.listing_problems(pins={}, cited=[], callees=big) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*big[0][:4], 'retf 0xc')]) != []
    plain = [c for c in check.CALLEES if c[2] == '099B']
    assert plain[0][4] == 'retf' and check.listing_problems(pins={}, cited=[], callees=plain) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*plain[0][:4], 'ret')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned():
    stubs = {(int(c[1], 16), int(c[2], 16)) for c in check.CALLEES}
    assert stubs == {k for k, v in check.ORACLE.STUBS.items() if v[4] == 'stub'} and len(stubs) == 12


def test_no_stub_lies_in_the_listing_bytes_it_runs():
    """A stub writes `ret n` at its entry: that must not be a byte of the routines run for real (but the watched `01DF`, which is not written)."""
    image = check.ORACLE.image()
    for (seg, off), v in check.ORACLE.STUBS.items():
        if v[4] == 'stub':
            assert not any(seg * 16 + off + i in image for i in range(-4, 5)), v[0]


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
    state = check.build_state('3B6B', (1,), check.call('3B6B', (1,), ds={0xDE88: 9}, ss={0x8000: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8000] == 7 and state['dx'] == 0xDEAD
    assert state['ss'][0xFFEE:0xFFF0] == (1).to_bytes(2, 'little')          # the argument is pushed after the bytes of the case
    state = check.build_state('021A', (), check.call('021A', (), offsets={'rec': 0x1234}, rec={0x1235: 7})[2])
    assert state['ds'][0xD7D2:0xD7D6] == (0x1234).to_bytes(2, 'little') + (0x8000).to_bytes(2, 'little') and state['regions']['rec'][0x1235] == 7
    state = check.build_state('2B23', (5, 4), check.call('2B23', (5, 4), offsets={'rows8': 0x10, 'club62': 0x20})[2])
    assert state['ds'][0xD7BA:0xD7BE] == (0x10).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little') and state['ds'][0xD7C2:0xD7C6] == (0x20).to_bytes(2, 'little') + (0x6000).to_bytes(2, 'little')
    assert state['ss'][0xFFEC:0xFFF0] == (4).to_bytes(2, 'little') + (5).to_bytes(2, 'little')          # the last word pushed is the lowest


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 500


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced_and_the_machine_is_run_for_real():
    """The routines pop what their `ret n` pops, `01DF` runs for real inside `021A` (its entry is watched: the call is listed) and every callee of `3B6B` is a stub that records its words."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name)[1:4])
        assert got['balanced'] is True, name
    got = case('021A: the sum of `01DF`')
    assert got['calls'] == [('06E8:01DF', 10), ('06E8:01DF', 11), ('06E8:01DF', 12), ('06E8:01DF', 13)] and got['value'] == [100, 0]
    got = case('01DF: the cost per game is')
    assert got['value'] == [84, 0] and got['calls'] == []
    got = case("2B23: the club's `size` slots")
    assert got['value'] == [1, 0xDEAD] and got['calls'] == []
    got = case("2D45: the club's 20 slots")
    assert got['value'] == [1, 0xDEAD] and got['calls'] == []
    got = case('3B6B: Esc (the key 1)')
    assert got['value'] == [0, 0xDEAD] and len(got['calls']) == 12 and got['calls'][0][:2] == ('1B55:49D7', 7) and got['calls'][-1] == ('232A:099B',)
    got = case('3B6B: Enter (the key 2) with the value')
    assert got['value'] == [1, 0xDEAD] and got['calls'][-3] == ('232A:052F', 0x2864, 0x30BE, 0x2864, 0xDD58) and got['calls'][-2] == ('232A:052F', 0x2864, 0x4EDA, 0x2864, 0xDD58)


def test_the_answer_of_2b23_is_a_rule_not_a_constant():
    """T456 stubs `2B23` with the pop 4 and the answer 1, T444's census saw 1 in 23 calls (31 scenarios): the pop is the `ret 4` of the listing, the answer is 1 or 0 by the count against the quota."""
    answers = {case(p)['value'][0] for p in ("2B23: the club's `size` slots", '2B23: the quota is compared strictly')}
    assert answers == {0, 1}
    assert ('seg_06E8_04.asm', '2B9E', 'ret 4') in check.CITED
    assert check.ORACLE.ENTRIES['2B23'][3] == 2          # two words pushed (club, position)


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('SS_SEG = 0x9000 ', 'SS_SEG = 0x9001 '),
    ('CS_SEG = 0x06E8 ', 'CS_SEG = 0x06E9 '),
    ('CLUB62_AT = 0xD7C2 ', 'CLUB62_AT = 0xD7C6 '),
    ('REC_AT = 0xD7D2 ', 'REC_AT = 0xD7D6 '),
    ('STAFF_AT = 0xDCC8 ', 'STAFF_AT = 0xDCCC '),
    ('ROWS8_AT = 0xD7BA ', 'ROWS8_AT = 0xD7BE '),
    ('ROWS15_AT = 0xD7BE ', 'ROWS15_AT = 0xD7BA '),
    ("SEGMENTS = {0x4000: 'rows15', 0x5000: 'rows8', 0x6000: 'club62', 0x7000: 'staff', 0x8000: 'rec'}", "SEGMENTS = {0x4000: 'rows8', 0x5000: 'rows15', 0x6000: 'club62', 0x7000: 'staff', 0x8000: 'rec'}"),
    ('MANAGERS = 0xDCB9 ', 'MANAGERS = 0xDCBA '),
    ('ROLES = 0x2DC ', 'ROLES = 0x2DD '),
    ('QUOTA = 0x362 ', 'QUOTA = 0x363 '),
    ('KEEPERS = 0x370 ', 'KEEPERS = 0x371 '),
    ('KEY = 0xDE88 ', 'KEY = 0xDE89 '),
    ('FLAG = 0x9A2A ', 'FLAG = 0x9A2B '),
    ('STAFF, SIZE, LEVEL = 0x28, 0x32, 0x37', 'STAFF, SIZE, LEVEL = 0x2A, 0x32, 0x37'),
    ('STAFF, SIZE, LEVEL = 0x28, 0x32, 0x37', 'STAFF, SIZE, LEVEL = 0x28, 0x33, 0x37'),
    ('STAFF, SIZE, LEVEL = 0x28, 0x32, 0x37', 'STAFF, SIZE, LEVEL = 0x28, 0x32, 0x36'),
    ("far = name in ('01DF', '3B6B')", "far = name in ('3B6B',)"),
    ('bp = START - 2 * len(args) - (4 if far else 2) - 2', 'bp = START - 2 * len(args) - (2 if far else 2) - 2'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('    def putb(at, value):\n        ss[at & 0xFFFF] = value & 0xFF', '    def putb(at, value):\n        ss[at & 0xFFFF] = value & 0x7F'),
    ('ss[bp + 5 + 2 * (k + (1 if far else 0))] << 8', 'ss[bp + 5 + 2 * (k + (1 if far else 0))] << 7'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return v & 0xFF'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ("        answer = queue[callee].pop(0)\n", "        answer = queue[callee].pop()\n"),
    ("        for a, v in effects.get('ds', {}).items():\n            ds[a] = v", "        for a, v in effects.get('ds', {}).items():\n            ds[a] = v & 0x7F"),
    ("                regions[key][a] = v", "                regions[key][a] = v & 0x7F"),
    ("            dx = effects['dx']", "            dx = effects['dx'] & 0xFF"),
    ("            ss[words[1] & 0xFFFF] = effects['poke']", "            ss[words[1] & 0xFFFF] = effects['poke'] & 0x7F"),
    ("            ss[words[1] & 0xFFFF] = effects['poke']", "            ss[words[0] & 0xFFFF] = effects['poke']"),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 61 * club - 62) & 0xFFFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 62) & 0x7FFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 61) & 0xFFFF'),
    ('        return clubs[(at + 2 * slot - 2) & 0xFFFF] | clubs[(at + 2 * slot - 1) & 0xFFFF] << 8', '        return clubs[(at + 2 * slot - 1) & 0xFFFF] | clubs[(at + 2 * slot) & 0xFFFF] << 8'),
    ('        return clubs[(at + 2 * slot - 2) & 0xFFFF] | clubs[(at + 2 * slot - 1) & 0xFFFF] << 8', '        return clubs[(at + 2 * slot - 2) & 0xFFFF]'),
    ('        return clubs[(at + 2 * slot - 2) & 0xFFFF] | clubs[(at + 2 * slot - 1) & 0xFFFF] << 8', '        return clubs[(at + slot - 1) & 0xFFFF] | clubs[(at + slot) & 0xFFFF] << 8'),
    ('        return rows, (base + (player << 3)) & 0xFFFF', '        return rows, (base + (player << 2)) & 0xFFFF'),
    ('        return rows, (base + (player << 3)) & 0xFFFF', '        return rows, (base + player * 8) & 0x7FFF'),
    ('        rows, base = region(ROWS8_AT)\n        return', '        rows, base = region(ROWS15_AT)\n        return'),
    # 01DF
    ('        at = (base + (staff_id << 2)) & 0xFFFF', '        at = (base + (staff_id << 1)) & 0xFFFF'),
    ('        at = (base + (staff_id << 2)) & 0xFFFF', '        at = (base + (staff_id << 2)) & 0x7FFF'),
    ('        at = (base + (staff_id << 2)) & 0xFFFF', '        at = (base + (staff_id << 2) + 4) & 0xFFFF'),
    ('        multiplier = staff[(at + 2) & 0xFFFF]', '        multiplier = staff[(at + 1) & 0xFFFF]'),
    ('        multiplier = staff[(at + 2) & 0xFFFF]', '        multiplier = staff[(at + 3) & 0xFFFF]'),
    ('        product = ds[(signed(staff[(at + 3) & 0xFFFF]) + ROLES) & 0xFFFF] * multiplier', '        product = ds[(staff[(at + 3) & 0xFFFF] + ROLES) & 0xFFFF] * multiplier'),
    ('        product = ds[(signed(staff[(at + 3) & 0xFFFF]) + ROLES) & 0xFFFF] * multiplier', '        product = ds[(signed(staff[(at + 2) & 0xFFFF]) + ROLES) & 0xFFFF] * multiplier'),
    ('        product = ds[(signed(staff[(at + 3) & 0xFFFF]) + ROLES) & 0xFFFF] * multiplier', '        product = ds[(signed(staff[(at + 3) & 0xFFFF]) + ROLES) & 0xFFFF] * multiplier & 0xFF'),
    ('            put(bp - 6, multiplier)', '            put(bp - 4, multiplier)'),
    ('            put(bp - 4, product)\n', '            put(bp - 4, product & 0xFF)\n'),
    ('            put(bp - 2, 0)\n', '            put(bp - 2, 1)\n'),
    ('        ax, dx = cost(arg(0), True), 0', '        ax, dx = cost(arg(0), True), dx'),
    ('        ax, dx = cost(arg(0), True), 0', '        ax, dx = cost(arg(0), True), 1'),
    ('        ax, dx = cost(arg(0), True), 0', '        ax, dx = cost(arg(0) + 1, True), 0'),
    # 021A
    ('        put(bp - 0xA, at)\n        put(bp - 8, word(REC_AT + 2))', '        put(bp - 0xA, at + 1)\n        put(bp - 8, word(REC_AT + 2))'),
    ('        put(bp - 8, word(REC_AT + 2))\n        total = 0', '        put(bp - 8, word(REC_AT))\n        total = 0'),
    ('        total = 0\n        for kind', '        total = 1\n        for kind'),
    ('        for kind in range(1, 5):', '        for kind in range(1, 4):'),
    ('        for kind in range(1, 5):', '        for kind in range(0, 5):'),
    ('        for kind in range(1, 5):', '        for kind in range(1, 6):'),
    ('            putb(bp - 5, kind)', '            putb(bp - 5, kind - 1)'),
    ('            putb(bp - 5, kind)', '            putb(bp - 4, kind)'),
    ('            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF]) & 0xFFFF]', '            club = ds[(MANAGERS + rec[(at + 3) & 0xFFFF]) & 0xFFFF]'),
    ('            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF]) & 0xFFFF]', '            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF]) & 0xFF]'),
    ('            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF]) & 0xFFFF]', '            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF] - 1) & 0xFFFF]'),
    ('            club = ds[(MANAGERS + rec[(at + 4) & 0xFFFF]) & 0xFFFF]', '            club = ds[(MANAGERS + rec[(at + 4) & 0x7FFF]) & 0xFFFF]'),
    ("clubs[(base + 2 * kind + STAFF) & 0xFFFF] | clubs[(base + 2 * kind + STAFF + 1) & 0xFFFF] << 8))", "clubs[(base + kind + STAFF) & 0xFFFF] | clubs[(base + kind + STAFF + 1) & 0xFFFF] << 8))"),
    ("clubs[(base + 2 * kind + STAFF) & 0xFFFF] | clubs[(base + 2 * kind + STAFF + 1) & 0xFFFF] << 8))", "clubs[(base + 2 * kind + STAFF) & 0xFFFF]))"),
    ("clubs[(base + 2 * kind + STAFF) & 0xFFFF] | clubs[(base + 2 * kind + STAFF + 1) & 0xFFFF] << 8))", "clubs[(base + 2 * kind + STAFF - 2) & 0xFFFF] | clubs[(base + 2 * kind + STAFF - 1) & 0xFFFF] << 8))"),
    ("            calls.append(('06E8:01DF', clubs", "            calls.append(('06E8:01DE', clubs"),
    ('            total = total + ax & 0xFFFF', '            total = total + ax'),
    ('            total = total + ax & 0xFFFF', '            total = total + ax & 0xFF'),
    ('            total = total + ax & 0xFFFF\n            put(bp - 4, total)', '            total = total + ax & 0xFFFF\n            put(bp - 4, ax)'),
    ('        put(bp - 2, total)\n        ax, dx = total, 0', '        put(bp - 2, ax)\n        ax, dx = total, 0'),
    ('        ax, dx = total, 0', '        ax, dx = total, dx'),
    ('        ax, dx = total, 0', '        ax, dx = ax, 0'),
    ('            ax = cost(calls[-1][1], False)', '            ax = cost(calls[-1][1], True)'),
    # 2B23
    ('        base = (base + 62 * arg(1) - 62) & 0xFFFF\n        put(bp - 0xA, base)', '        base = (base + 62 * arg(0) - 62) & 0xFFFF\n        put(bp - 0xA, base)'),
    ('        base = (base + 62 * arg(1) - 62) & 0xFFFF\n        put(bp - 0xA, base)', '        base = (base + 62 * arg(1) - 62) & 0x7FFF\n        put(bp - 0xA, base)'),
    ('        put(bp - 0xA, base)\n        put(bp - 8, word(CLUB62_AT + 2))\n        count = 0\n        put(bp - 6, 0)\n        size', '        put(bp - 0xA, base)\n        put(bp - 8, word(CLUB62_AT + 2))\n        count = 0\n        put(bp - 4, 0)\n        size'),
    ('        size = clubs[(base + SIZE) & 0xFFFF]\n        put(bp - 0xC, size)', '        size = clubs[(base + SIZE) & 0xFFFF]\n        put(bp - 0xC, size + 1)'),
    ('        for slot in range(1, size + 1):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))', '        for slot in range(1, size):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))'),
    ('        for slot in range(1, size + 1):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))', '        for slot in range(0, size + 1):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))'),
    ('        for slot in range(1, size + 1):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))', '        for slot in range(1, min(size, 20) + 1):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))'),
    ('        for slot in range(1, size + 1):\n            put(bp - 4, slot)\n            rows, at = row8(record(slot, base, clubs))', '        for slot in range(1, size + 1):\n            put(bp - 4, slot - 1)\n            rows, at = row8(record(slot, base, clubs))'),
    ('            if rows[(at + 7) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count)', '            if rows[(at + 7) & 0xFFFF] != arg(0):\n                count += 1\n                put(bp - 6, count)'),
    ('            if rows[(at + 7) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count)', '            if rows[(at + 7) & 0xFFFF] == arg(0) & 0xFF:\n                count += 1\n                put(bp - 6, count)'),
    ('            if rows[(at + 7) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count)', '            if rows[(at + 6) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count)'),
    ('            if rows[(at + 7) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count)', '            if rows[(at + 7) & 0xFFFF] == arg(1):\n                count += 1\n                put(bp - 6, count)'),
    ('            if rows[(at + 7) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count)', '            if rows[(at + 7) & 0xFFFF] == arg(0):\n                count += 1\n                put(bp - 6, count + 1)'),
    ('        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] > count)', '        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] >= count))\n        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] >= count)'),
    ('        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] > count)', '        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] > count) | st["ax"] & 0xFF00'),
    ('        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] > count)', '        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(0) + QUOTA & 0xFF) & 0xFFFF] > count)'),
    ('        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(0) + QUOTA) & 0xFFFF] > count)', '        putb(bp - 1, int(ds[(arg(0) + QUOTA) & 0xFFFF] > count))\n        ax = int(ds[(arg(1) + QUOTA) & 0xFFFF] > count)'),
    # 2D45
    ('        clubs, base = club_at(arg(0))\n        put(bp - 0xA, base)', '        clubs, base = club_at(arg(0) & 0xFF)\n        put(bp - 0xA, base)'),
    ('        put(bp - 0xA, base)\n        put(bp - 8, word(CLUB62_AT + 2))\n        count = 0\n        put(bp - 6, 0)\n        for slot', '        put(bp - 0xA, base)\n        put(bp - 8, word(CLUB62_AT))\n        count = 0\n        put(bp - 6, 0)\n        for slot'),
    ('        for slot in range(1, 0x15):', '        for slot in range(1, 0x14):'),
    ('        for slot in range(1, 0x15):', '        for slot in range(1, 0x16):'),
    ('        for slot in range(1, 0x15):', '        for slot in range(0, 0x15):'),
    ('            player = record(slot, base, clubs)\n            if player:', '            player = record(slot, base, clubs)\n            if not player:'),
    ('            player = record(slot, base, clubs)\n            if player:', '            player = record(slot, base, clubs) & 0xFF\n            if player:'),
    ('                if rows[(at + 7) & 0xFFFF] == 0:\n                    count += 1\n                    put(bp - 6, count)', '                if rows[(at + 7) & 0xFFFF] != 0:\n                    count += 1\n                    put(bp - 6, count)'),
    ('                if rows[(at + 7) & 0xFFFF] == 0:\n                    count += 1\n                    put(bp - 6, count)', '                if rows[(at + 6) & 0xFFFF] == 0:\n                    count += 1\n                    put(bp - 6, count)'),
    ('                if rows[(at + 7) & 0xFFFF] == 0:\n                    count += 1\n                    put(bp - 6, count)', '                if rows[(at + 7) & 0xFFFF] == 0:\n                    count += 1\n                    put(bp - 6, count - 1)'),
    ('        ax = int(ds[(signed(clubs[(base + LEVEL) & 0xFFFF]) + KEEPERS) & 0xFFFF] > count)', '        ax = int(ds[(clubs[(base + LEVEL) & 0xFFFF] + KEEPERS) & 0xFFFF] > count)'),
    ('        ax = int(ds[(signed(clubs[(base + LEVEL) & 0xFFFF]) + KEEPERS) & 0xFFFF] > count)', '        ax = int(ds[(signed(clubs[(base + LEVEL) & 0xFFFF]) + KEEPERS) & 0xFFFF] >= count)'),
    ('        ax = int(ds[(signed(clubs[(base + LEVEL) & 0xFFFF]) + KEEPERS) & 0xFFFF] > count)', '        ax = int(ds[(signed(clubs[(base + LEVEL) & 0xFFFF]) + KEEPERS) & 0xFFFF] > count) | st["ax"] & 0xFF00'),
    ('        putb(bp - 1, ax)\n    elif name == \'3B6B\'', '        putb(bp - 1, ax + 1)\n    elif name == \'3B6B\''),
    # 3B6B
    ('        rows, at8 = row8(player)\n        put(bp - 8, at8)\n        put(bp - 6, word(ROWS8_AT + 2))', '        rows, at8 = row8(player)\n        put(bp - 8, at8 + 1)\n        put(bp - 6, word(ROWS8_AT + 2))'),
    ('        put(bp - 6, word(ROWS8_AT + 2))\n        rows15, base15', '        put(bp - 6, word(ROWS8_AT))\n        rows15, base15'),
    ('        base15 = (base15 + 15 * player) & 0xFFFF', '        base15 = (base15 + 16 * player) & 0xFFFF'),
    ('        base15 = (base15 + 15 * player) & 0xFFFF', '        base15 = (base15 + 15 * player) & 0x7FFF'),
    ('        put(bp - 0xC, base15)\n        put(bp - 0xA, word(ROWS15_AT + 2))', '        put(bp - 0xC, base15 + 1)\n        put(bp - 0xA, word(ROWS15_AT + 2))'),
    ('        put(bp - 0xA, word(ROWS15_AT + 2))\n        putb(bp - 1, 0)', '        put(bp - 0xA, word(ROWS15_AT))\n        putb(bp - 1, 0)'),
    ('        putb(bp - 1, 0)\n        rows15[(base15 + 0xD) & 0xFFFF] = 1', '        putb(bp - 1, 1)\n        rows15[(base15 + 0xD) & 0xFFFF] = 1'),
    ('        rows15[(base15 + 0xD) & 0xFFFF] = 1', '        rows15[(base15 + 0xC) & 0xFFFF] = 1'),
    ('        rows15[(base15 + 0xD) & 0xFFFF] = 1', '        rows15[(base15 + 0xD) & 0xFFFF] = 2'),
    ('        rows15[(base15 + 9) & 0xFFFF] = rows[(at8 + 4) & 0xFFFF]\n        stub', '        rows15[(base15 + 9) & 0xFFFF] = rows[(at8 + 5) & 0xFFFF]\n        stub'),
    ("        putb(bp - 3, ax)", "        putb(bp - 2, ax)"),
    ("        putb(bp - 3, ax)", "        putb(bp - 3, ax >> 8)"),
    ("rows15[(base15 + 9) & 0xFFFF], rows15[(base15 + 0xD) & 0xFFFF])\n", "rows15[(base15 + 8) & 0xFFFF], rows15[(base15 + 0xD) & 0xFFFF])\n"),
    ("rows15[(base15 + 9) & 0xFFFF], rows15[(base15 + 0xD) & 0xFFFF])\n", "rows15[(base15 + 9) & 0xFFFF], rows15[(base15 + 0xC) & 0xFFFF])\n"),
    ("rows15[(base15 + 9) & 0xFFFF], rows15[(base15 + 0xD) & 0xFFFF])\n", "rows15[(base15 + 0xD) & 0xFFFF], rows15[(base15 + 9) & 0xFFFF])\n"),
    ("        stub('1B55:49D7', player,", "        stub('1B55:49D7', player + 1,"),
    ('        rows15[(base15 + 9) & 0xFFFF] = 0x14', '        rows15[(base15 + 9) & 0xFFFF] = 0x15'),
    ('        putb(bp - 2, rows[(at8 + 4) & 0xFFFF])', '        putb(bp - 2, rows[(at8 + 5) & 0xFFFF])'),
    ("        stub('232A:052F', DS_SEG, 0x145E, DS_SEG, 0xDD5C)", "        stub('232A:052F', DS_SEG, 0x145E, DS_SEG, 0xDD58)"),
    ("        stub('232A:052F', DS_SEG, 0x145E, DS_SEG, 0xDD5C)", "        stub('232A:052F', DS_SEG, 0x145F, DS_SEG, 0xDD5C)"),
    ("            stub('0AB9:95B3', player)", "            stub('0AB9:95B3', player & 0xFF)"),
    ("            stub('232A:052F', DS_SEG, 0x2FA4, DS_SEG, 0xDD5C)", "            stub('232A:052F', DS_SEG, 0x2FA5, DS_SEG, 0xDD5C)"),
    ("            rows, at8 = row8(player)\n            stub('1B55:724A', player, rows[(at8 + 6) & 0xFFFF])", "            stub('1B55:724A', player, rows[(at8 + 6) & 0xFFFF])"),
    ("            stub('1B55:724A', player, rows[(at8 + 6) & 0xFFFF])", "            stub('1B55:724A', player, rows[(at8 + 5) & 0xFFFF])"),
    ("            stub('1B55:724A', player, rows[(at8 + 6) & 0xFFFF])", "            stub('1B55:724A', rows[(at8 + 6) & 0xFFFF], player)"),
    ("            stub('232A:041B', first, SS_SEG, bp - 0x10C, 6, 0x3B, DS_SEG, 0xDD5C)", "            stub('232A:041B', ax, SS_SEG, bp - 0x10C, 6, 0x3B, DS_SEG, 0xDD5C)"),
    ("            stub('232A:041B', first, SS_SEG, bp - 0x10C, 6, 0x3B, DS_SEG, 0xDD5C)", "            stub('232A:041B', first, SS_SEG, bp - 0x10B, 6, 0x3B, DS_SEG, 0xDD5C)"),
    ("            stub('232A:041B', first, SS_SEG, bp - 0x10C, 6, 0x3B, DS_SEG, 0xDD5C)", "            stub('232A:041B', first, SS_SEG, bp - 0x10C, 7, 0x3B, DS_SEG, 0xDD5C)"),
    ("            stub('232A:041B', first, SS_SEG, bp - 0x10C, 6, 0x3B, DS_SEG, 0xDD5C)", "            stub('232A:041B', first, SS_SEG, bp - 0x10C, 6, 0x3C, DS_SEG, 0xDD5C)"),
    ("            stub('1B55:483C', ss[(bp - 2) & 0xFFFF])", "            stub('1B55:483C', ss[(bp - 3) & 0xFFFF])"),
    ("            stub('232A:07C9', dx, ax)", "            stub('232A:07C9', ax, dx)"),
    ("            stub('232A:041B', 0xE, SS_SEG, bp - 0x10C, 9, 0x3B, DS_SEG, 0xDD5C)", "            stub('232A:041B', 0xE, SS_SEG, bp - 0x10C, 9, 0x3B, DS_SEG, 0xDD58)"),
    ("            stub('232A:041B', 0xE, SS_SEG, bp - 0x10C, 9, 0x3B, DS_SEG, 0xDD5C)", "            stub('232A:041B', 0xD, SS_SEG, bp - 0x10C, 9, 0x3B, DS_SEG, 0xDD5C)"),
    ("            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD58), 0xFA0)", "            stub('26C9:0A12', word(0xDD5C), word(0xDD5C + 2), word(0xDD58 + 2), word(0xDD58), 0xFA0)"),
    ("            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD58), 0xFA0)", "            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58), word(0xDD58 + 2), 0xFA0)"),
    ("            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD58), 0xFA0)", "            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD58), 0xFA1)"),
    ("            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD58), 0xFA0)", "            stub('26C9:0A12', word(0xDD5C + 2), word(0xDD5C), word(0xDD58 + 2), word(0xDD5A), 0xFA0)"),
    ('            if ds[KEY] == 1:\n                ax = ax & 0xFF00\n', '            if ds[KEY] == 2:\n                ax = ax & 0xFF00\n'),
    ('                ax = ax & 0xFF00\n                break', '                ax = ax\n                break'),
    ('                ax = ax & 0xFF00\n                break', '                ax = ax | 1\n                break'),
    ('                ax = ax & 0xFF00\n                break', '                ax = 0\n                break'),
    ('            if ds[KEY] == 5:\n                ds[KEY] = 6\n            elif ds[KEY] == 6:\n                ds[KEY] = 5', '            if ds[KEY] == 5:\n                ds[KEY] = 5\n            elif ds[KEY] == 6:\n                ds[KEY] = 5'),
    ('            if ds[KEY] == 5:\n                ds[KEY] = 6\n            elif ds[KEY] == 6:\n                ds[KEY] = 5', '            if ds[KEY] == 5:\n                ds[KEY] = 6\n            elif ds[KEY] == 6:\n                ds[KEY] = 6'),
    ('            elif ds[KEY] == 0xD:\n', '            elif ds[KEY] == 0xC:\n'),
    ('                ds[FLAG] = int(ds[FLAG] == 0)\n', '                ds[FLAG] = int(ds[FLAG] != 0)\n'),
    ('                ds[FLAG] = int(ds[FLAG] == 0)\n', '                ds[FLAG] = 1\n'),
    ('            elif ds[KEY] == 0xD:\n                ds[FLAG]', '            elif ds[KEY] == 0xD:\n                ds[FLAG + 1]'),
    ("            stub('232A:0EC4', SS_SEG, bp - 2, 0xFF, ds[KEY], ds[FLAG])", "            stub('232A:0EC4', SS_SEG, bp - 3, 0xFF, ds[KEY], ds[FLAG])"),
    ("            stub('232A:0EC4', SS_SEG, bp - 2, 0xFF, ds[KEY], ds[FLAG])", "            stub('232A:0EC4', SS_SEG, bp - 2, 0xFE, ds[KEY], ds[FLAG])"),
    ('            if ds[KEY] == 2:\n                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])', '            if ds[KEY] == 3:\n                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])'),
    ('                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])', '                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] <= ss[(bp - 3) & 0xFFFF])'),
    ('                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])', '                ax = ax & 0xFF00 | int(signed(ss[(bp - 2) & 0xFFFF]) < signed(ss[(bp - 3) & 0xFFFF]))'),
    ('                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])', '                ax = ax & 0xFF00 | int(ss[(bp - 3) & 0xFFFF] < ss[(bp - 2) & 0xFFFF])'),
    ('                ax = ax & 0xFF00 | int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])', '                ax = int(ss[(bp - 2) & 0xFFFF] < ss[(bp - 3) & 0xFFFF])'),
    ("                stub('232A:0098', ax, CS_SEG, 0x3B60)", "                stub('232A:0098', ax & 0xFF, CS_SEG, 0x3B60)"),
    ("                stub('232A:0098', ax, CS_SEG, 0x3B60)", "                stub('232A:0098', ax, CS_SEG, 0x3B61)"),
    ('                if ax & 0xFF == 0:', '                if ax == 0:'),
    ("                    stub('232A:052F', DS_SEG, 0x30BE, DS_SEG, 0xDD58)", "                    stub('232A:052F', DS_SEG, 0x30BE, DS_SEG, 0xDD5C)"),
    ("                    stub('232A:052F', DS_SEG, 0x4EDA, DS_SEG, 0xDD58)", "                    stub('232A:052F', DS_SEG, 0x4EDB, DS_SEG, 0xDD58)"),
    ("                    stub('232A:099B')\n                    rows15", "                    rows15"),
    ('                    rows15[(base15 + 9) & 0xFFFF] = ss[(bp - 2) & 0xFFFF]', '                    rows15[(base15 + 9) & 0xFFFF] = ss[(bp - 3) & 0xFFFF]'),
    ('                    rows15[(base15 + 9) & 0xFFFF] = ss[(bp - 2) & 0xFFFF]', '                    rows15[(base15 + 8) & 0xFFFF] = ss[(bp - 2) & 0xFFFF]'),
    ('                    putb(bp - 1, 1)\n                    ax = (ax >> 8) * 256 + 1', '                    putb(bp - 1, 2)\n                    ax = (ax >> 8) * 256 + 1'),
    ('                    ax = (ax >> 8) * 256 + 1', '                    ax = (ax >> 8) * 256 + 0'),
    ('                    ax = (ax >> 8) * 256 + 1', '                    ax = 1'),
    ('        raise KeyError(name)\n    return (ax, dx),', '        raise KeyError(name)\n    return (dx, ax),'),
    ('        raise KeyError(name)\n    return (ax, dx), calls,', '        raise KeyError(name)\n    return (ax, 0), calls,'),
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
