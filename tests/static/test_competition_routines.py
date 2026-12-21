"""T480 (F475): `01EF:4305`, `4450` and `4ACD` (with `4227` and `24BC:0203`) read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t480_check", ROOT / "runs/T480/check.py")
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
    callees = [c for c in check.CALLEES if c[2] == '15E2']
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'retf 2')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=[(*callees[0][:4], 'ret 6')]) != []
    assert check.listing_problems(pins={}, cited=[], callees=callees) == []
    far_after_cs = [c for c in check.CALLEES if c[2] == '3EE3']          # called near after `push cs`: a far return
    assert far_after_cs[0][4] == 'retf 4' and check.listing_problems(pins={}, cited=[], callees=far_after_cs) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*far_after_cs[0][:4], 'ret 4')]) != []
    near = [c for c in check.CALLEES if c[2] == '487C']
    assert near[0][4] == 'ret 2' and check.listing_problems(pins={}, cited=[], callees=near) == []
    assert check.listing_problems(pins={}, cited=[], callees=[(*near[0][:4], 'retf 2')]) != []


def test_every_stub_of_the_oracle_has_its_return_pinned():
    stubs = {(int(c[1], 16), int(c[2], 16)) for c in check.CALLEES}
    assert stubs == {k for k, v in check.ORACLE.STUBS.items() if v[4] == 'stub'} and len(stubs) == 9
    watched = {k for k, v in check.ORACLE.STUBS.items() if v[4] == 'watch'}          # the real callees are pinned whole
    assert {(int(seg, 16), int(addr, 16)) for seg, addr in check.PINS} >= watched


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
    state = check.build_state('4305', (1, 2, 3), check.call('4305', (1, 2, 3), ds={0xDE88: 9}, ss={0x8000: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8000] == 7 and state['dx'] == 0xDEAD
    assert state['ss'][0xFFEA:0xFFF0] == b'\x03\x00\x02\x00\x01\x00'          # the arguments are pushed after the bytes of the case
    state = check.build_state('4ACD', (1,), check.call('4ACD', (1,), offsets={'rec': 0x1234}, rec={0x1235: 7})[2])
    assert state['ds'][0xD7D2:0xD7D6] == (0x1234).to_bytes(2, 'little') + (0x8000).to_bytes(2, 'little') and state['regions']['rec'][0x1235] == 7
    state = check.build_state('4450', (), check.call('4450', (), offsets={'rows12': 0x1234})[2])
    assert state['ds'][0xD7C6:0xD7CA] == (0x1234).to_bytes(2, 'little') + (0x5000).to_bytes(2, 'little')


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 500


def case(prefix):
    return check.machine(*next(n for n in check.NAMED if n[0].startswith(prefix))[1:4])


def test_every_routine_returns_balanced_and_the_machine_is_run_for_real():
    """The routines pop what their `ret n` pops, `4227`, `4305` and `24BC:0203` run for real (their entries are watched: the calls are listed in order and the swaps change the array) and the callees of
    `4ACD` are stubs that record their words."""
    for name in check.NAMES:
        got = check.machine(*next(n for n in check.NAMED if n[1] == name)[1:4])
        assert got['balanced'] is True, name
    got = case('4305: equal points, the better goal difference above')
    assert got['calls'] == [('01EF:4305', 1, 2, 0x1234), ('24BC:0203', 0x2864, 0xD7D7, 0x2864, 0xD7D6, 1)] and got['value'] == [2, 15]
    assert got['diff']['ds'] == [(0xD7D6, 2), (0xD7D7, 1)]
    got = case('4305: lo > hi')
    assert got['calls'] == [('01EF:4305', 2, 1, 0x1234)] and got['value'] == [3, 0xDEAD] and 'ds' not in got['diff']
    got = case('4450: points 1 ... 80 in position order')
    names = [c[0] for c in got['calls']]
    assert names.count('01EF:4305') == 5 and names.index('01EF:4305') > names.index('01EF:4227') and got['calls'][0] == ('01EF:4227', 1, 16, 0xFFEC)
    assert [c[1:3] for c in got['calls'] if c[0] == '01EF:4305'] == [(1, 16), (17, 32), (33, 48), (49, 64), (65, 80)] and got['value'] == [80, 0xDEAD]
    got = case('4ACD: class 5 below the week 20')
    assert got['calls'] == [('1B55:1798', 19), ('06E8:1615', 6, 1), ('06E8:1615', 0x1207, 1), ('06E8:1615', 0x3408, 1)] and got['value'] == [0x5603, 0xDEAD]
    got = case('4ACD: class 0, two managers at different levels')
    assert [c[0] for c in got['calls']] == ['01EF:4450', '01EF:3EE3', '01EF:4743', '01EF:3EE3', '01EF:4743'] and got['value'] == [7, 0xDE04]
    got = case('4ACD: class 5 at the week 0x31')
    assert got['calls'][-2:] == [('1B55:1798', 0x31), ('06E8:1B31', 8, 1)] and ('06E8:1B31', 7, 1) not in got['calls']


def test_the_order_of_a_division_is_sorted_by_the_three_keys():
    """[derived] The five divisions that `4450` leaves are each in non-increasing order of (points, signed low byte of F - A, goals for) and each a permutation of the clubs it was given: the
    quicksort leaves the points descending, the pass orders every block of equal points (strict compares: equal keys never swap)."""
    rng = random.Random(5)
    for _ in range(40):
        name, args, spec = check.case_4450(rng)
        st = check.build_state(name, args, spec)
        before = [st['ds'][0xD7D5 + p] for p in range(1, 81)]
        (ax, dx), calls, out = check.MODEL.rule(name, list(args), st, {})
        after = [out['ds'][0xD7D5 + p] for p in range(1, 81)]
        rows, base = out['regions']['rows12'], int.from_bytes(st['ds'][0xD7C6:0xD7C8], 'little')

        def key(club):
            at = (base + 12 * club - 12) & 0xFFFF
            word = lambda a: rows[(at + a) & 0xFFFF] | rows[(at + a + 1) & 0xFFFF] << 8
            gd = (word(8) - word(10)) & 0xFF
            return rows[(at + 1) & 0xFFFF], gd - 256 * (gd > 127), word(8)
        for g in range(5):
            assert sorted(before[16 * g:16 * g + 16]) == sorted(after[16 * g:16 * g + 16])
            keys = [key(c) for c in after[16 * g:16 * g + 16]]
            assert keys == sorted(keys, reverse=True)


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('DS_SEG = 0x2864 ', 'DS_SEG = 0x2865 '),
    ('CLUB62_AT = 0xD7C2 ', 'CLUB62_AT = 0xD7C6 '),
    ('ROWS_AT = 0xD7C6 ', 'ROWS_AT = 0xD7CA '),
    ('REC_AT = 0xD7D2 ', 'REC_AT = 0xD7D6 '),
    ("SEGMENTS = {0x6000: 'club62', 0x5000: 'rows12', 0x8000: 'rec'}", "SEGMENTS = {0x6000: 'rows12', 0x5000: 'club62', 0x8000: 'rec'}"),
    ('INDEX = 0xD7D5 ', 'INDEX = 0xD7D6 '),
    ('MANAGERS = 0xDCB9 ', 'MANAGERS = 0xDCBA '),
    ('CLASS_AT = 0xA26A ', 'CLASS_AT = 0xA26B '),
    ('POINTS, GOALS_FOR, GOALS_AGAINST = 1, 8, 10', 'POINTS, GOALS_FOR, GOALS_AGAINST = 0, 8, 10'),
    ('POINTS, GOALS_FOR, GOALS_AGAINST = 1, 8, 10', 'POINTS, GOALS_FOR, GOALS_AGAINST = 1, 10, 8'),
    ('POINTS, GOALS_FOR, GOALS_AGAINST = 1, 8, 10', 'POINTS, GOALS_FOR, GOALS_AGAINST = 1, 8, 8'),
    ('PLACE, LEVEL = 0x36, 0x37', 'PLACE, LEVEL = 0x35, 0x37'),
    ('PLACE, LEVEL = 0x36, 0x37', 'PLACE, LEVEL = 0x36, 0x36'),
    ('bp = START - 2 * len(args) - 4', 'bp = START - 2 * len(args) - 2'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        ss[at & 0xFFFF] = value & 0xFF\n', '        ss[at & 0xFFFF] = value & 0x7F\n'),
    ('        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 8', '        return ds[at & 0xFFFF] | ds[(at + 1) & 0xFFFF] << 7'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return v & 0xFF'),
    ('        return (v & 0xFF) - ((v & 0x80) << 1)', '        return (v & 0xFF) - ((v & 0xC0) << 1)'),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        answer = queue[callee].pop(0) if queue.get(callee) else 0', '        answer = queue[callee].pop(0) if queue.get(callee) else 1'),
    ('        return answer & 0xFFFF', '        return answer & 0xFF'),
    ("        for a, v in effects.get('ds', {}).items():\n            ds[a] = v", "        for a, v in effects.get('ds', {}).items():\n            ds[a] = v & 0x7F"),
    ('                regions[key][a] = v', '                regions[key][a] = v & 0x7F'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 61 * club - 62) & 0xFFFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 62) & 0x7FFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 61) & 0xFFFF'),
    ('        return rows, (base + 12 * club - 12) & 0xFFFF', '        return rows, (base + 12 * club - 11) & 0xFFFF'),
    ('        return rows, (base + 12 * club - 12) & 0xFFFF', '        return rows, (base + 11 * club - 12) & 0xFFFF'),
    ('        return rows, (base + 12 * club - 12) & 0xFFFF', '        return rows, (base + 12 * club - 12) & 0x7FFF'),
    ('        return ds[(INDEX + position) & 0xFFFF]', '        return ds[(INDEX + position) & 0x7FFF]'),
    ('        return ds[(INDEX + position) & 0xFFFF]', '        return ds[(INDEX + position - 1) & 0xFFFF]'),
    ('        return rows[(at + POINTS) & 0xFFFF]', '        return rows[(at + POINTS) & 0xFFFF] & 0x7F'),
    ('        return table[at & 0xFFFF] | table[at + 1 & 0xFFFF] << 8', '        return table[at & 0xFFFF] | table[at + 1 & 0xFFFF] << 7'),
    ('        return table[at & 0xFFFF] | table[at + 1 & 0xFFFF] << 8', '        return table[at & 0xFFFF] | table[at & 0xFFFF] << 8'),
    # 4227
    ("        calls.append(('01EF:4227', lo, hi, link))", "        calls.append(('01EF:4227', hi, lo, link))"),
    ('        i, j, mid = lo, hi, (lo + hi & 0xFFFF) >> 1', '        i, j, mid = lo, hi, (lo + hi) >> 1'),
    ('        i, j, mid = lo, hi, (lo + hi & 0xFFFF) >> 1', '        i, j, mid = lo, hi, (lo + hi & 0xFFFF) >> 1 + 1'),
    ('        i, j, mid = lo, hi, (lo + hi & 0xFFFF) >> 1', '        i, j, mid = hi, lo, (lo + hi & 0xFFFF) >> 1'),
    ('        i, j, mid = lo, hi, (lo + hi & 0xFFFF) >> 1', '        i, j, mid = lo, hi, lo'),
    ('            while points(i) > pivot:\n                i = i + 1 & 0xFFFF', '            while points(i) >= pivot:\n                i = i + 1 & 0xFFFF'),
    ('            while points(i) > pivot:\n                i = i + 1 & 0xFFFF', '            while points(i) < pivot:\n                i = i + 1 & 0xFFFF'),
    ('            while points(j) < pivot:\n                j = j - 1 & 0xFFFF', '            while points(j) <= pivot:\n                j = j - 1 & 0xFFFF'),
    ('            while points(j) < pivot:\n                j = j - 1 & 0xFFFF', '            while points(j) > pivot:\n                j = j - 1 & 0xFFFF'),
    ('            if i <= j:\n                held', '            if i < j:\n                held'),
    ('            if i <= j:\n                held', '            if i >= j:\n                held'),
    ('                ds[INDEX + i & 0xFFFF] = club_of(j)', '                ds[INDEX + i & 0xFFFF] = club_of(i)'),
    ('                ds[INDEX + j & 0xFFFF] = held', '                ds[INDEX + j & 0xFFFF] = club_of(j)'),
    ('                i, j = i + 1 & 0xFFFF, j - 1 & 0xFFFF', '                i, j = i + 1 & 0xFFFF, j & 0xFFFF'),
    ('                i, j = i + 1 & 0xFFFF, j - 1 & 0xFFFF', '                i, j = i & 0xFFFF, j - 1 & 0xFFFF'),
    ('            if i > j:\n                break', '            if i >= j:\n                break'),
    ('        if lo < j:\n            quicksort(lo, j, link)', '        if lo <= j:\n            quicksort(lo, j, link)'),
    ('        if lo < j:\n            quicksort(lo, j, link)', '        if lo < j:\n            quicksort(lo, i, link)'),
    ('        if lo < j:\n            quicksort(lo, j, link)', '        if lo < j:\n            quicksort(lo, j, 0)'),
    ('        ax = i\n        if i < hi:\n            ax = quicksort(i, hi, link)[0]', '        ax = j\n        if i < hi:\n            ax = quicksort(i, hi, link)[0]'),
    ('        if i < hi:\n            ax = quicksort(i, hi, link)[0]', '        if i <= hi:\n            ax = quicksort(i, hi, link)[0]'),
    ('        if i < hi:\n            ax = quicksort(i, hi, link)[0]', '        if i < hi:\n            ax = quicksort(j, hi, link)[0]'),
    ('        if i < hi:\n            ax = quicksort(i, hi, link)[0]', '        if i < hi:\n            quicksort(i, hi, link)'),
    ('        ax, i, j, held, pivot = quicksort(lo, hi, link)', '        ax, j, i, held, pivot = quicksort(lo, hi, link)'),
    ('        for at, v in ((-2, i), (-4, j), (-8, pivot)):', '        for at, v in ((-2, i), (-4, j), (-6, pivot)):'),
    ('        for at, v in ((-2, i), (-4, j), (-8, pivot)):', '        for at, v in ((-2, i), (-4, i), (-8, pivot)):'),
    ('        if held is not None:\n            put(bp - 6, held)', '        if held is not None:\n            put(bp - 6, 0)'),
    ('        if held is not None:\n            put(bp - 6, held)', '        put(bp - 6, held or 0)'),
    # 4305
    ("        calls.append(('01EF:4305', lo, hi, link))", "        calls.append(('01EF:4305', lo, hi + 1, link))"),
    ('        first = lo + 1 & 0xFFFF', '        first = lo + 1'),
    ('        first = lo + 1 & 0xFFFF', '        first = lo & 0xFFFF'),
    ('        if first > hi:', '        if first >= hi:'),
    ('        if first > hi:', '        if first < hi:'),
    ('            return first, dx, {-6: hi}', '            return hi, dx, {-6: hi}'),
    ('            return first, dx, {-6: hi}', '            return first, dx, {-6: first}'),
    ('        for i in range(first, hi + 1):', '        for i in range(first, hi):'),
    ('        for i in range(first, hi + 1):', '        for i in range(lo, hi + 1):'),
    ('            for j in range(hi, i - 1, -1):', '            for j in range(hi, i, -1):'),
    ('            for j in range(hi, i - 1, -1):', '            for j in range(hi, lo, -1):'),
    ('                rows, prev = row_at(club_of(j - 1))', '                rows, prev = row_at(club_of(j + 1))'),
    ('                if rows[here + POINTS & 0xFFFF] == rows[prev + POINTS & 0xFFFF]:', '                if rows[here + POINTS & 0xFFFF] <= rows[prev + POINTS & 0xFFFF]:'),
    ('                if rows[here + POINTS & 0xFFFF] == rows[prev + POINTS & 0xFFFF]:', '                if rows[here + POINTS & 0xFFFF] != rows[prev + POINTS & 0xFFFF]:'),
    ('                    here_gd = here_gf - cell(rows, here + GOALS_AGAINST) & 0xFF', '                    here_gd = here_gf - cell(rows, here + GOALS_AGAINST)'),
    ('                    here_gd = here_gf - cell(rows, here + GOALS_AGAINST) & 0xFF', '                    here_gd = here_gf - cell(rows, here + GOALS_AGAINST) & 0xFFF'),
    ('                    prev_gd = prev_gf - cell(rows, prev + GOALS_AGAINST) & 0xFF', '                    prev_gd = prev_gf - cell(rows, prev + GOALS_AGAINST)'),
    ('                    prev_gd = prev_gf - cell(rows, prev + GOALS_AGAINST) & 0xFF', '                    prev_gd = prev_gf - cell(rows, prev + GOALS_AGAINST) & 0x7F'),
    ('                    dx = cell(rows, here + GOALS_AGAINST) & 0xFF00 | here_gd', '                    dx = cell(rows, here + GOALS_AGAINST) & 0xFFFF | here_gd'),
    ('                    dx = cell(rows, here + GOALS_AGAINST) & 0xFF00 | here_gd', '                    dx = cell(rows, prev + GOALS_AGAINST) & 0xFF00 | here_gd'),
    ('                    dx = cell(rows, here + GOALS_AGAINST) & 0xFF00 | here_gd', '                    dx = cell(rows, here + GOALS_AGAINST) & 0xFF00 | prev_gd'),
    ('                    dx = cell(rows, here + GOALS_AGAINST) & 0xFF00 | here_gd', '                    dx = dx & 0xFF00 | here_gd'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if prev_gd < here_gd or prev_gd == here_gd and here_gf > prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) <= signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) > signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf >= prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf < prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) < signed(here_gd) or here_gf > prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) < signed(here_gd) and prev_gd == here_gd and here_gf > prev_gf:'),
    ('                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and here_gf > prev_gf:', '                    if signed(prev_gd) < signed(here_gd) or prev_gd == here_gd and (here_gf & 0xFF) > (prev_gf & 0xFF):'),
    ("                        calls.append(('24BC:0203', DS_SEG, j + INDEX & 0xFFFF, DS_SEG, j - 1 + INDEX & 0xFFFF, 1))", "                        calls.append(('24BC:0203', DS_SEG, j - 1 + INDEX & 0xFFFF, DS_SEG, j + INDEX & 0xFFFF, 1))"),
    ("                        calls.append(('24BC:0203', DS_SEG, j + INDEX & 0xFFFF, DS_SEG, j - 1 + INDEX & 0xFFFF, 1))", "                        calls.append(('24BC:0203', DS_SEG, j + INDEX & 0xFFFF, DS_SEG, j - 1 + INDEX & 0xFFFF, 2))"),
    ('                        ds[a], ds[b] = ds[b], ds[a]', '                        ds[a] = ds[b]'),
    ('        return hi, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: prev, -0xA: word(ROWS_AT + 2)}', '        return hi, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: prev, -0xA: word(ROWS_AT)}'),
    ('        return hi, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: prev, -0xA: word(ROWS_AT + 2)}', '        return hi, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: here, -0xA: word(ROWS_AT + 2)}'),
    ('        return hi, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: prev, -0xA: word(ROWS_AT + 2)}', '        return hi + 1, dx, {-2: hi, -4: hi, -6: hi, -8: hi, -0xC: prev, -0xA: word(ROWS_AT + 2)}'),
    ('        ax, dx, frame = pass_(*args, dx)', '        ax, dx, frame = pass_(*args, 0)'),
    # 4450
    ('            base = 16 * group - 15', '            base = 16 * group - 16'),
    ('            base = 16 * group - 15', '            base = 16 * group - 14'),
    ('        for group in range(1, 6):', '        for group in range(1, 5):'),
    ('        for group in range(1, 6):', '        for group in range(1, 7):'),
    ('            quicksort(base, base + 15, bp)', '            quicksort(base, base + 16, bp)'),
    ('            quicksort(base, base + 15, bp)', '            quicksort(base, base + 15, bp + 2)'),
    ('            dx = pass_(base, base + 15, bp, dx)[1]', '            dx = pass_(base, base + 14, bp, dx)[1]'),
    ('            dx = pass_(base, base + 15, bp, dx)[1]', '            pass_(base, base + 15, bp, dx)'),
    ('            for place, position in enumerate(range(base, base + 16), 1):', '            for place, position in enumerate(range(base, base + 16), 0):'),
    ('            for place, position in enumerate(range(base, base + 16), 1):', '            for place, position in enumerate(range(base, base + 15), 1):'),
    ('            for place, position in enumerate(range(base, base + 16), 1):', '            for place, position in enumerate(range(base + 1, base + 17), 1):'),
    ('                clubs[at + PLACE & 0xFFFF] = place', '                clubs[at + PLACE & 0xFFFF] = place + 1'),
    ('        for at, v in ((-2, 80), (-4, 5), (-6, 81), (-8, 16), (-0xA, 80)):', '        for at, v in ((-2, 80), (-4, 5), (-6, 80), (-8, 16), (-0xA, 80)):'),
    ('        for at, v in ((-2, 80), (-4, 5), (-6, 81), (-8, 16), (-0xA, 80)):', '        for at, v in ((-2, 80), (-4, 5), (-6, 81), (-8, 15), (-0xA, 80)):'),
    ('        for at, v in ((-2, 80), (-4, 5), (-6, 81), (-8, 16), (-0xA, 80)):', '        for at, v in ((-2, 80), (-4, 5), (-6, 81), (-8, 16), (-0xC, 80)):'),
    ('        ax = 80', '        ax = 81'),
    # 4ACD
    ('        put(bp - 8, at)\n', '        put(bp - 8, at + 1)\n'),
    ('        put(bp - 6, word(REC_AT + 2))', '        put(bp - 6, word(REC_AT))'),
    ('            return rec[at]', '            return rec[at + 1 & 0xFFFF]'),
    ('            return ds[CLASS_AT + week() & 0xFFFF]', '            return ds[CLASS_AT + week() & 0x7FFF]'),
    ('        if kind() == 0:\n            stub', '        if kind() != 0:\n            stub'),
    ('        if kind() == 0:\n            stub', '        if kind() <= 1:\n            stub'),
    ('            count = rec[at + 3 & 0xFFFF]', '            count = rec[at + 2 & 0xFFFF]'),
    ('            count = rec[at + 3 & 0xFFFF]', '            count = rec[at + 3 & 0x7FFF]'),
    ('            put(bp - 0xA, count)', '            put(bp - 0xA, count + 1)'),
    ('            for k in range(1, count + 1):\n                put(bp - 4, k)', '            for k in range(1, count):\n                put(bp - 4, k)'),
    ('            for k in range(1, count + 1):\n                put(bp - 4, k)', '            for k in range(0, count + 1):\n                put(bp - 4, k)'),
    ('                put(bp - 4, k)', '                put(bp - 4, k - 1)'),
    ('                if ds[MANAGERS + k & 0xFFFF]:', '                if not ds[MANAGERS + k & 0xFFFF]:'),
    ('                if ds[MANAGERS + k & 0xFFFF]:', '                if ds[MANAGERS + k - 1 & 0xFFFF]:'),
    ('                    rec[at + 4 & 0xFFFF] = k', '                    rec[at + 4 & 0xFFFF] = k - 1'),
    ('                    rec[at + 4 & 0xFFFF] = k', '                    rec[at + 3 & 0xFFFF] = k'),
    ('                    if k != 1:', '                    if k != 2:'),
    ('                    if k != 1:', '                    if k > 2:'),
    ('                        clubs, second = club_at(ds[0xDCBB])', '                        clubs, second = club_at(ds[0xDCBC])'),
    ('                        clubs, first = club_at(ds[0xDCBA])', '                        clubs, first = club_at(ds[0xDCB9])'),
    ('                        dx = dx & 0xFF00 | clubs[second + LEVEL & 0xFFFF]', '                        dx = dx & 0xFF00 | clubs[first + LEVEL & 0xFFFF]'),
    ('                        dx = dx & 0xFF00 | clubs[second + LEVEL & 0xFFFF]', '                        dx = dx | clubs[second + LEVEL & 0xFFFF]'),
    ('                        shown = clubs[first + LEVEL & 0xFFFF] != dx & 0xFF', '                        shown = clubs[first + LEVEL & 0xFFFF] == dx & 0xFF'),
    ('                        shown = clubs[first + LEVEL & 0xFFFF] != dx & 0xFF', '                        shown = clubs[first + LEVEL & 0xFFFF] < dx & 0xFF'),
    ('                        shown = clubs[first + LEVEL & 0xFFFF] != dx & 0xFF', '                        shown = clubs[first + LEVEL & 0xFFFF] & 0x7F != dx & 0x7F'),
    ("                        stub('01EF:3EE3', week(), 1)", "                        stub('01EF:3EE3', 1, week())"),
    ("                        stub('01EF:3EE3', week(), 1)", "                        stub('01EF:3EE3', week(), 0)"),
    ("                        stub('01EF:4743', 0)", "                        stub('01EF:4743', 1)"),
    ("        elif stub('1B55:1798', week()) & 0xFF:\n            stub('01EF:41EC')", "        elif stub('1B55:1798', week()) & 0xFFFF:\n            stub('01EF:41EC')"),
    ("        elif stub('1B55:1798', week()) & 0xFF:\n            stub('01EF:41EC')", "        elif stub('1B55:1798', week()) & 0xFF00:\n            stub('01EF:41EC')"),
    ("        elif stub('1B55:1798', week()) & 0xFF:\n            stub('01EF:41EC')", "        elif not stub('1B55:1798', week()) & 0xFF:\n            stub('01EF:41EC')"),
    ("        elif stub('1B55:1798', week()) & 0xFF:\n            stub('01EF:41EC')", "        elif stub('1B55:1798', kind()) & 0xFF:\n            stub('01EF:41EC')"),
    ('        ax = week()\n        kind_now = kind()', '        ax = kind()\n        kind_now = kind()'),
    ('        if kind_now in (3, 4):', '        if kind_now in (3, 4, 5):'),
    ('        if kind_now in (3, 4):', '        if kind_now in (2, 3, 4):'),
    ('            if week() < (0x0E if kind_now == 3 else 0x1D):', '            if week() < (0x0E if kind_now == 4 else 0x1D):'),
    ('            if week() < (0x0E if kind_now == 3 else 0x1D):', '            if week() <= (0x0E if kind_now == 3 else 0x1D):'),
    ('            if week() < (0x0E if kind_now == 3 else 0x1D):', '            if week() < (0x0F if kind_now == 3 else 0x1D):'),
    ('            if week() < (0x0E if kind_now == 3 else 0x1D):', '            if week() < (0x0E if kind_now == 3 else 0x1E):'),
    ("                ax = stub('06E8:15E2', week(), kind_now, 1)", "                ax = stub('06E8:15E2', week(), 1, kind_now)"),
    ("                ax = stub('06E8:15E2', week(), kind_now, 1)", "                ax = stub('06E8:15E2', kind_now, week(), 1)"),
    ("                ax = stub('06E8:1B31', kind_now, 1)", "                ax = stub('06E8:1B31', 1, kind_now)"),
    ('        elif kind_now == 5:\n            if week() < 0x14:', '        elif kind_now >= 5:\n            if week() < 0x14:'),
    ('            if week() < 0x14:', '            if week() <= 0x14:'),
    ('            if week() < 0x14:', '            if week() < 0x15:'),
    ('                for b in range(6, 9):\n                    ax = stub(\'06E8:1615\'', '                for b in range(6, 8):\n                    ax = stub(\'06E8:1615\''),
    ('                for b in range(6, 9):\n                    ax = stub(\'06E8:1615\'', '                for b in range(5, 9):\n                    ax = stub(\'06E8:1615\''),
    ("                    ax = stub('06E8:1615', ax & 0xFF00 | b, 1)", "                    ax = stub('06E8:1615', b, 1)"),
    ("                    ax = stub('06E8:1615', ax & 0xFF00 | b, 1)", "                    ax = stub('06E8:1615', ax & 0xFFFF | b, 1)"),
    ("                    ax = stub('06E8:1615', ax & 0xFF00 | b, 1)", "                    ax = stub('06E8:1615', ax & 0xFF00 | b, 0)"),
    ('                put(bp - 1, 8)\n', '                put(bp - 1, 7)\n'),
    ('            elif week() == 0x39:', '            elif week() >= 0x39:'),
    ('            elif week() == 0x39:', '            elif week() == 0x38:'),
    ("                ax = stub('06E8:1B31', 6, 1)", "                ax = stub('06E8:1B31', 7, 1)"),
    ('                for b in range(6, 9):\n                    put(bp - 1, b)', '                for b in range(6, 8):\n                    put(bp - 1, b)'),
    ('                for b in range(6, 9):\n                    put(bp - 1, b)', '                for b in range(7, 9):\n                    put(bp - 1, b)'),
    ('                    put(bp - 1, b)\n                    if b != 7 or week() <= 0x30:', '                    put(bp - 1, b + 1)\n                    if b != 7 or week() <= 0x30:'),
    ('                    if b != 7 or week() <= 0x30:', '                    if b != 7 or week() < 0x30:'),
    ('                    if b != 7 or week() <= 0x30:', '                    if b != 7 or week() <= 0x31:'),
    ('                    if b != 7 or week() <= 0x30:', '                    if b != 7 and week() <= 0x30:'),
    ('                    if b != 7 or week() <= 0x30:', '                    if b != 8 or week() <= 0x30:'),
    ("                        ax = stub('06E8:1B31', ax & 0xFF00 | b, 1)", "                        ax = stub('06E8:1B31', b, 1)"),
    ("                        ax = stub('06E8:1B31', ax & 0xFF00 | b, 1)", "                        ax = stub('06E8:1B31', ax & 0xFF00 | b, 0)"),
    ('                        if b == 6:\n                            ax = stub', '                        if b == 7:\n                            ax = stub'),
    ("                            ax = stub('1B55:1798', week())\n                            if ax & 0xFF:", "                            ax = stub('1B55:1798', week())\n                            if ax & 0xFFFF:"),
    ("                            ax = stub('1B55:1798', week())\n                            if ax & 0xFF:", "                            ax = stub('1B55:1798', week())\n                            if not ax & 0xFF:"),
    ("                            ax = stub('1B55:1798', week())\n                            if ax & 0xFF:", "                            ax = stub('1B55:1798', week() & 0x3F)\n                            if ax & 0xFF:"),
    ("                                ax = stub('01EF:487C', 1)", "                                ax = stub('01EF:487C', 0)"),
    ("                                ax = stub('01EF:487C', 1)", "                                stub('01EF:487C', 1)"),
    ('        raise KeyError(name)\n    return (ax, dx), calls,', '        raise KeyError(name)\n    return (dx, ax), calls,'),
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
