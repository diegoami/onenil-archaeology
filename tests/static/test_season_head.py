"""T476 (F471): `01EF:2AB4`, `2CD1` and `2EFA` read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t476_check", ROOT / "runs/T476/check.py")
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
    callees = [c for c in check.CALLEES if c[2] == '6F7F']
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 2')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'ret 4')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=callees) == []
    near = [c for c in check.CALLEES if c[2] == '2142']          # called near after `push cs`: a far return
    assert near[0][4] == 'retf' and check.listing_problems(pins={}, cited=[], callees=near) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*near[0][:4], 'ret')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned():
    stubs = {(int(c[1], 16), int(c[2], 16)) for c in check.CALLEES}
    assert stubs == {k for k, v in check.ORACLE.STUBS.items() if v[4] == 'stub'} and len(stubs) == 18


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
    state = check.build_state('2EFA', (1,), check.call('2EFA', (1,), ds={0xDE88: 9}, ss={0x8000: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8000] == 7 and state['dx'] == 0xDEAD
    assert state['ss'][0xFFEE:0xFFF0] == (1).to_bytes(2, 'little')          # the argument is pushed after the bytes of the case
    state = check.build_state('2CD1', (), check.call('2CD1', (), offsets={'rec': 0x1234}, rec={0x1235: 7})[2])
    assert state['ds'][0xD7D2:0xD7D6] == (0x1234).to_bytes(2, 'little') + (0x8000).to_bytes(2, 'little') and state['regions']['rec'][0x1235] == 7


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 500


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced_and_the_machine_is_run_for_real():
    """The routines pop what their `ret n` pops, `2AB4` runs for real inside `2CD1` (its entry is watched: the call is listed, its own calls follow) and every callee is a stub that records its words."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name)[1:4])
        assert got['balanced'] is True, name
    got = case('2CD1: the second season')
    names = [c[0] for c in got['calls']]
    assert names.index('01EF:2AB4') < names.index('1B55:6F7F') < names.index('06E8:32E3') and len(names) == 15
    assert got['value'] == [0, 0xDEAD] and (0x200, 0) in got['diff']['rec'] and (0x201, 2) in got['diff']['rec']
    assert case('2CD1: the first season')['calls'][4] == ('1B55:6284',)
    got = case('2AB4: two managers, a division club')
    assert got['calls'] == [('1B55:6F7F', 1, 0), ('01EF:291E', 2)] and got['value'] == [2, 0xDEAD]
    got = case('2EFA: the new game')
    assert got['calls'][1] == ('24BC:0222', 0x2864, 0xD4FC, 0xB0, 0) and got['calls'][2] == ('1B55:453D', 376) and got['calls'][-1] == ('1B55:453D', 400) and len(got['calls']) == 202
    assert got['value'] == [400, 0xDEB0]


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('CLUB62_AT = 0xD7C2 ', 'CLUB62_AT = 0xD7C6 '),
    ('REC_AT = 0xD7D2 ', 'REC_AT = 0xD7D6 '),
    ('STAFF_AT = 0xDCC8 ', 'STAFF_AT = 0xDCCC '),
    ("SEGMENTS = {0x6000: 'club62', 0x7000: 'staff', 0x8000: 'rec'}", "SEGMENTS = {0x6000: 'rec', 0x7000: 'staff', 0x8000: 'club62'}"),
    ('MANAGERS = 0xDCB9 ', 'MANAGERS = 0xDCBA '),
    ('LIST = 0xD7D5 ', 'LIST = 0xD7D6 '),
    ('RANKS = 0xD4FB ', 'RANKS = 0xD4FC '),
    ('FILL_AT = 0xD4FC', 'FILL_AT = 0xD4FB'),
    ('COUNT_AT = 0xD686 ', 'COUNT_AT = 0xD688 '),
    ('KIND_AT = 0x27F ', 'KIND_AT = 0x27E '),
    ('BASES_AT = 0x27E', 'BASES_AT = 0x280'),
    ('RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x38', 'RANK, STAFF, LEVEL, WORK = 0x34, 0x28, 0x37, 0x38'),
    ('RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x38', 'RANK, STAFF, LEVEL, WORK = 0x33, 0x2A, 0x37, 0x38'),
    ('RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x38', 'RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x36, 0x38'),
    ('RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x38', 'RANK, STAFF, LEVEL, WORK = 0x33, 0x28, 0x37, 0x37'),
    ('bp = START - 2 * len(args) - 4', 'bp = START - 2 * len(args) - 2'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        ss[at & 0xFFFF] = value & 0xFF\n', '        ss[at & 0xFFFF] = value & 0x7F\n'),
    ('        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8', '        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 7'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return v & 0xFF'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return (v & 0xFF) - ((v & 0xC0) << 1)'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ("        answer = queue[callee].pop(0) if queue.get(callee) else 0", "        answer = queue[callee].pop(0) if queue.get(callee) else 1"),
    ("        for a, v in effects.get('ds', {}).items():\n            ds[a] = v", "        for a, v in effects.get('ds', {}).items():\n            ds[a] = v & 0x7F"),
    ("                regions[key][a] = v", "                regions[key][a] = v & 0x7F"),
    ("            ds[words[1]:words[1] + words[2]] = bytes([words[3]]) * words[2]", "            ds[words[1]:words[1] + words[2] - 1] = bytes([words[3]]) * (words[2] - 1)"),
    ("            ds[words[1]:words[1] + words[2]] = bytes([words[3]]) * words[2]", "            ds[words[1] + 1:words[1] + words[2] + 1] = bytes([words[3]]) * words[2]"),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 61 * club - 62) & 0xFFFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 62) & 0x7FFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 61) & 0xFFFF'),
    ('        return states[(at + 1) & 0xFFFF] == 1', '        return states[(at + 1) & 0xFFFF] != 1'),
    ('        return states[(at + 1) & 0xFFFF] == 1', '        return states[(at + 1) & 0xFFFF] <= 1'),
    ('        return states[(at + 1) & 0xFFFF] == 1', '        return states[at & 0xFFFF] == 1'),
    # 2AB4
    ('        count = states[(at + 3) & 0xFFFF]', '        count = states[(at + 2) & 0xFFFF]'),
    ('        count = states[(at + 3) & 0xFFFF]', '        count = states[(at + 3) & 0xFFFF] & 0x7F'),
    ('            put(bp - 8, count)', '            put(bp - 6, count)'),
    ('            put(bp - 8, count)', '            put(bp - 8, count + 1)'),
    ('                put(bp - 2, k)', '                put(bp - 2, k - 1)'),
    ('        for k in range(1, count + 1):\n            if own_frame:', '        for k in range(1, count):\n            if own_frame:'),
    ('        for k in range(1, count + 1):\n            if own_frame:', '        for k in range(0, count + 1):\n            if own_frame:'),
    ('            club = ds[(MANAGERS + k) & 0xFFFF]', '            club = ds[(MANAGERS + k - 1) & 0xFFFF]'),
    ('            club = ds[(MANAGERS + k) & 0xFFFF]', '            club = ds[(MANAGERS + k) & 0x7FFF]'),
    ('            if club:\n                clubs, at = club_at(club)', '            if not club:\n                clubs, at = club_at(club)'),
    ('                if signed(clubs[(at + LEVEL) & 0xFFFF]) > 4:', '                if clubs[(at + LEVEL) & 0xFFFF] > 4:'),
    ('                if signed(clubs[(at + LEVEL) & 0xFFFF]) > 4:', '                if signed(clubs[(at + LEVEL) & 0xFFFF]) >= 4:'),
    ('                if signed(clubs[(at + LEVEL) & 0xFFFF]) > 4:', '                if signed(clubs[(at + LEVEL) & 0xFFFF]) > 5:'),
    ('                if signed(clubs[(at + LEVEL) & 0xFFFF]) > 4:', '                if signed(clubs[(at + LEVEL) & 0xFFFF]) < 4:'),
    ("                    stub('01EF:291E', k)", "                    stub('01EF:291E', k + 1)"),
    ("                    stub('01EF:291E', k)", "                    stub('1B55:6F7F', k, 0)"),
    ("                    stub('1B55:6F7F', k, 0)", "                    stub('1B55:6F7F', k, 1)"),
    ("                    stub('1B55:6F7F', k, 0)", "                    stub('1B55:6F7F', 0, k)"),
    ("                    stub('1B55:6F7F', k, 0)", "                    stub('01EF:291E', k)"),
    ('        return max(count, 1)', '        return count'),
    ('        return max(count, 1)', '        return max(count, 2)'),
    ('        ax = managers(True)', '        ax = managers(False)'),
    # 2CD1
    ('        states[at] = 0\n', '        states[at + 1] = 0\n'),
    ('        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 1 & 0xFF', '        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 2 & 0xFF'),
    ('        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 1 & 0xFF', '        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 1 & 0x7F'),
    ('        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 1 & 0xFF', '        states[(at + 1) & 0xFFFF] = states[(at + 1) & 0xFFFF] + 1'),
    ("        stub('26C9:181A' if first() else '06E8:26C3')", "        stub('06E8:26C3' if first() else '26C9:181A')"),
    ("        stub('06E8:0E75')\n        if not first():\n            stub('06E8:2B01')", "        stub('06E8:0E75')\n        if first():\n            stub('06E8:2B01')"),
    ("        stub('1B55:4019')\n        stub('01EF:2142')\n        if not first():", "        stub('01EF:2142')\n        stub('1B55:4019')\n        if not first():"),
    ("        stub('01EF:2142')\n        if not first():\n            calls.append", "        stub('01EF:2142')\n        if first():\n            calls.append"),
    ("            calls.append(('01EF:2AB4',))\n            managers(False)", "            managers(False)\n            calls.append(('01EF:2AB4',))"),
    ("        stub('1B55:6284' if first() else '06E8:32E3')", "        stub('06E8:32E3' if first() else '1B55:6284')"),
    ("        stub('06E8:0AD1', 8, 3)", "        stub('06E8:0AD1', 3, 8)"),
    ("        stub('06E8:0AD1', 0x17, 4)", "        stub('06E8:0AD1', 0x17, 3)"),
    ("        stub('06E8:0AD1', 0x17, 4)\n        for position", "        stub('06E8:0AD1', 0x17, 4)\n        stub('06E8:0AD1', 0x17, 4)\n        for position"),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])', '        for position in range(1, 0xB0):\n            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])', '        for position in range(0, 0xB1):\n            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])', '        for position in range(1, 0xB2):\n            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])'),
    ('            clubs, at = club_at(ds[(LIST + position) & 0xFFFF])', '            clubs, at = club_at(ds[(LIST + position) & 0x7FFF])'),
    ('            clubs[(at + WORK) & 0xFFFF] = 0xA', '            clubs[(at + WORK) & 0xFFFF] = 0xB'),
    ('            clubs[(at + WORK) & 0xFFFF] = 0xA', '            clubs[(at + WORK + 1) & 0xFFFF] = 0xA'),
    ('        put(bp - 2, position)\n        stub(\'01EF:232F\')', '        put(bp - 4, position)\n        stub(\'01EF:232F\')'),
    ("        stub('01EF:232F')\n        if not first():", "        stub('01EF:232F')\n        if first():"),
    ("            stub('1B55:2A7C')\n            stub('01EF:24E4')", "            stub('01EF:24E4')\n            stub('1B55:2A7C')"),
    ("        ax = stub('01EF:2B18')", "        stub('01EF:2B18')"),
    # 2EFA
    ("        stub('232A:0085')\n        ds[COUNT_AT]", "        ds[COUNT_AT]"),
    ("        ds[COUNT_AT] = ds[COUNT_AT + 1] = 0", "        ds[COUNT_AT] = 0"),
    ("        ds[COUNT_AT] = ds[COUNT_AT + 1] = 0", "        ds[COUNT_AT] = ds[COUNT_AT + 1] = 1"),
    ("        stub('24BC:0222', DS_SEG, FILL_AT, 0xB0, 0)", "        stub('24BC:0222', DS_SEG, FILL_AT, 0xB1, 0)"),
    ("        stub('24BC:0222', DS_SEG, FILL_AT, 0xB0, 0)", "        stub('24BC:0222', FILL_AT, DS_SEG, 0xB0, 0)"),
    ("        stub('24BC:0222', DS_SEG, FILL_AT, 0xB0, 0)", "        stub('24BC:0222', DS_SEG, FILL_AT, 0, 0xB0)"),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(position)', '        for position in range(1, 0xB0):\n            clubs, at = club_at(position)'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(position)', '        for position in range(0, 0xB1):\n            clubs, at = club_at(position)'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(position)', '        for position in range(1, 0xB2):\n            clubs, at = club_at(position)'),
    ('            ds[(RANKS + clubs[(at + RANK) & 0xFFFF]) & 0xFFFF] = position', '            ds[(RANKS + clubs[(at + RANK) & 0xFFFF]) & 0xFFFF] = position & 0x7F'),
    ('            ds[(RANKS + clubs[(at + RANK) & 0xFFFF]) & 0xFFFF] = position', '            ds[(RANKS + clubs[(at + RANK) & 0xFFFF]) & 0xFF] = position'),
    ('            ds[(RANKS + clubs[(at + RANK) & 0xFFFF]) & 0xFFFF] = position', '            ds[(RANKS + clubs[(at + RANK - 1) & 0xFFFF]) & 0xFFFF] = position'),
    ('        dx = dx & 0xFF00 | position', '        dx = dx & 0xFF00 | position - 1'),
    ('        dx = dx & 0xFF00 | position', '        dx = dx & 0xFFFF | position'),
    ('        dx = dx & 0xFF00 | position', '        dx = position'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])', '        for position in range(1, 0xB0):\n            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])', '        for position in range(2, 0xB1):\n            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])'),
    ('        for position in range(1, 0xB1):\n            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])', '        for position in range(1, 0xB2):\n            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])'),
    ('            clubs, at = club_at(ds[(RANKS + position) & 0xFFFF])\n            put(bp - 6, at)', '            clubs, at = club_at(ds[(RANKS + position - 1) & 0xFFFF])\n            put(bp - 6, at)'),
    ('            put(bp - 6, at)', '            put(bp - 6, at + 1)'),
    ('            put(bp - 6, at)', '            put(bp - 4, at)'),
    ('            at = at + 2 * signed(ds[KIND_AT]) + STAFF', '            at = at + signed(ds[KIND_AT]) + STAFF'),
    ('            at = at + 2 * signed(ds[KIND_AT]) + STAFF', '            at = at + 2 * ds[KIND_AT] + STAFF'),
    ('            at = at + 2 * signed(ds[KIND_AT]) + STAFF', '            at = at + 2 * signed(ds[KIND_AT]) + STAFF + 2'),
    ('            staff = clubs[at & 0xFFFF] | clubs[(at + 1) & 0xFFFF] << 8', '            staff = clubs[at & 0xFFFF] | clubs[(at + 1) & 0xFFFF] << 7'),
    ('            staff = clubs[at & 0xFFFF] | clubs[(at + 1) & 0xFFFF] << 8', '            staff = clubs[at & 0xFFFF]'),
    ('            staff = clubs[at & 0xFFFF] | clubs[(at + 1) & 0xFFFF] << 8', '            staff = clubs[(at + 1) & 0xFFFF]'),
    ('            if staff:\n                stub', '            if not staff:\n                stub'),
    ("                stub('1B55:453D', staff)", "                stub('1B55:453D', staff & 0xFF)"),
    ('        put(bp - 2, position)\n        base', '        put(bp - 2, position - 1)\n        base'),
    ('        base = word(BASES_AT + 2 * signed(ds[KIND_AT]))', '        base = word(BASES_AT + signed(ds[KIND_AT]))'),
    ('        base = word(BASES_AT + 2 * signed(ds[KIND_AT]))', '        base = word(BASES_AT + 2 * ds[KIND_AT])'),
    ('        base = word(BASES_AT + 2 * signed(ds[KIND_AT]))', '        base = ds[BASES_AT + 2 * signed(ds[KIND_AT])]'),
    ('        limit = base + 0xC8 & 0xFFFF', '        limit = base + 0xC8'),
    ('        limit = base + 0xC8 & 0xFFFF', '        limit = base + 0xC7 & 0xFFFF'),
    ('        limit = base + 0xC8 & 0xFFFF', '        limit = base + 0xC8 & 0x7FFF'),
    ('        put(bp - 4, limit)', '        put(bp - 4, base)'),
    ('        ax = base + 1 & 0xFFFF', '        ax = base & 0xFFFF'),
    ('        ax = base + 1 & 0xFFFF', '        ax = base + 1'),
    ('        if not 0xFF38 <= base < 0xFFFF:', '        if 0xFF38 <= base < 0xFFFF:'),
    ('        if not 0xFF38 <= base < 0xFFFF:', '        if not 0xFF38 <= base <= 0xFFFF:'),
    ('        if not 0xFF38 <= base < 0xFFFF:', '        if not 0xFF38 < base < 0xFFFF:'),
    ('        if not 0xFF38 <= base < 0xFFFF:', '        if not 0xFF37 <= base < 0xFFFF:'),
    ('            for entry in range(ax, limit + 1):', '            for entry in range(ax, limit):'),
    ('            for entry in range(ax, limit + 1):', '            for entry in range(ax + 1, limit + 1):'),
    ('                staff, at = region(STAFF_AT)\n', '                staff, at = region(CLUB62_AT)\n'),
    ('                if staff[(at + (entry << 2)) & 0xFFFF] == 0:', '                if staff[(at + (entry << 2)) & 0xFFFF] != 0:'),
    ('                if staff[(at + (entry << 2)) & 0xFFFF] == 0:', '                if staff[(at + (entry << 1)) & 0xFFFF] == 0:'),
    ('                if staff[(at + (entry << 2)) & 0xFFFF] == 0:', '                if staff[(at + ((entry & 0x1FFF) << 2)) & 0xFFFF] == 0:'),
    ('                if staff[(at + (entry << 2)) & 0xFFFF] == 0:', '                if staff[(at + (entry << 2) + 1) & 0xFFFF] == 0:'),
    ('                if staff[(at + (entry << 2)) & 0xFFFF] == 0:', '                if staff[(at + (entry << 2)) & 0xFFFF] <= 1:'),
    ("                    stub('1B55:453D', entry)", "                    stub('1B55:453D', entry + 1)"),
    ('            put(bp - 2, entry)\n            ax = entry', '            put(bp - 2, entry - 1)\n            ax = entry'),
    ('            put(bp - 2, entry)\n            ax = entry', '            put(bp - 2, entry)\n            ax = entry - 1'),
    ('            put(bp - 2, entry)\n            ax = entry', '            put(bp - 2, entry)\n            ax = limit + 1'),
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
