"""T472 (F467): `01EF:1EAA`, `21F0` and `25BC` read as machine code: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t472_check", ROOT / "runs/T472/check.py")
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
    callees = [c for c in check.CALLEES if c[2] == '1B8E']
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
    state = check.build_state('21F0', (1, 2, 3), check.call('21F0', (1, 2, 3), ds={0xDE88: 9}, ss={0x8000: 7})[2])
    assert state['ds'][0xDE88] == 9 and state['ss'][0x8000] == 7 and state['dx'] == 0xDEAD
    state = check.build_state('1EAA', (1, 2, 3, 4), check.call('1EAA', (1, 2, 3, 4), ss={0xFFEE: 9})[2])
    assert state['ss'][0xFFEE:0xFFF0] == (1).to_bytes(2, 'little')          # the arguments are pushed after the bytes of the case


def test_the_cases_are_the_same_every_time():
    a = check.boundary_cases()
    b = check.boundary_cases()
    assert repr(a) == repr(b) and len(a) > 500


def test_every_routine_returns_balanced_and_the_machine_is_run_for_real():
    """The routines pop what their `ret n` pops, the recursion of `21F0` runs for real (its entry is watched: every call is listed) and `1EAA` writes through the frame it is given."""
    for name in check.NAMES:
        case = next(n for n in check.NAMED if n[1] == name)
        got = check.machine(*case[1:4])
        assert got['balanced'] is True, name
    got = check.machine(*next(n for n in check.NAMED if n[0].startswith('21F0: six clubs'))[1:4])
    assert len(got['calls']) > 1 and tuple(got['calls'][0]) == ('21F0', 1, 6, 0xFFE4)
    assert all(c[0] == '21F0' and c[3] == 0xFFE4 for c in got['calls'])
    got = check.machine(*next(n for n in check.NAMED if n[0].startswith('1EAA: a club that moves to a better level'))[1:4])
    assert (0xFF00 + 1 - 0x5C, 1) in got['diff']['ss'] and (0xFF00 + 6 + 1 - 0x2B, 4) in got['diff']['ss'] and got['value'] == [1, 1]
    got = check.machine(*next(n for n in check.NAMED if n[0].startswith('25BC: byte +0x34'))[1:4])
    assert got['value'] == [62 * 5, 0xDE14]


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('START = 0xFFF0', 'START = 0xFFF2'),
    ('CLUB62_AT = 0xD7C2 ', 'CLUB62_AT = 0xD7C6 '),
    ('REC_AT = 0xD7D2 ', 'REC_AT = 0xD7D6 '),
    ("SEGMENTS = {0x6000: 'club62', 0x8000: 'rec'}", "SEGMENTS = {0x6000: 'rec', 0x8000: 'club62'}"),
    ('TABLE = 0xD7D5 ', 'TABLE = 0xD7D6 '),
    ('LEVEL, PLACE, SCORE = 0x37, 0x36, 0x34', 'LEVEL, PLACE, SCORE = 0x36, 0x36, 0x34'),
    ('LEVEL, PLACE, SCORE = 0x37, 0x36, 0x34', 'LEVEL, PLACE, SCORE = 0x37, 0x37, 0x34'),
    ('LEVEL, PLACE, SCORE = 0x37, 0x36, 0x34', 'LEVEL, PLACE, SCORE = 0x37, 0x36, 0x33'),
    ('bp = START - 2 * len(args) - 4', 'bp = START - 2 * len(args) - 2'),
    ("queue[callee].pop(0) if queue.get(callee) else 0", "queue[callee].pop(0) if queue.get(callee) else 1"),
    ('        return regions[SEGMENTS[word(at + 2)]], word(at)', '        return regions[SEGMENTS[word(at + 2)]], word(at) & 0x7FFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * club - 62) & 0x7FFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 61 * club - 62) & 0xFFFF'),
    ('        return clubs, (base + 62 * club - 62) & 0xFFFF', '        return clubs, (base + 62 * (club & 0xFF) - 62) & 0xFFFF'),
    ('        ss[at & 0xFFFF] = value & 0xFF\n', '        ss[at & 0xFFFF] = value & 0x7F\n'),
    ('        ss[(at + 1) & 0xFFFF] = value >> 8 & 0xFF', '        ss[(at + 1) & 0xFFFF] = value >> 7 & 0xFF'),
    ('        return (v & 0xFF) - 0x100 * (v & 0x80 > 0)', '        return v & 0xFF'),
    ('        return (v & 0xFF) - 0x100 * (v & 0x80 > 0)', '        return (v & 0xFF) - 0x100 * (v & 0x81 > 0)'),
    # 25BC
    ('        ax = 62 * club & 0xFFFF', '        ax = 61 * club & 0xFFFF'),
    ('        ax = 62 * club & 0xFFFF', '        ax = 62 * club & 0xFF'),
    ('        total = clubs[(at + SCORE) & 0xFFFF] + value & 0xFFFF', '        total = clubs[(at + SCORE) & 0xFFFF] + value'),
    ('        total = clubs[(at + SCORE) & 0xFFFF] + value & 0xFFFF', '        total = clubs[(at + SCORE) & 0xFFFF] + (value & 0xFF)'),
    ('        total = clubs[(at + SCORE) & 0xFFFF] + value & 0xFFFF', '        total = clubs[(at + SCORE) & 0xFFFF] + value & 0x1FFFF'),
    ('        if total > 0xFF:', '        if total >= 0xFF:'),
    ('        if total > 0xFF:', '        if total > 0x100:'),
    ('            clubs[(at + SCORE) & 0xFFFF] = 0xFF', '            clubs[(at + SCORE) & 0xFFFF] = 0x7F'),
    ('            dx = dx & 0xFF00 | value & 0xFF', '            dx = value & 0xFF'),
    ('            dx = dx & 0xFF00 | value & 0xFF', '            dx = dx & 0xFF00 | value'),
    ('            dx = dx & 0xFF00 | value & 0xFF', '            dx = dx | value & 0xFF'),
    ('            clubs[(at + SCORE) & 0xFFFF] = clubs[(at + SCORE) & 0xFFFF] + value & 0xFF', '            clubs[(at + SCORE) & 0xFFFF] = clubs[(at + SCORE) & 0xFFFF] + value & 0x7F'),
    ('            clubs[(at + SCORE) & 0xFFFF] = clubs[(at + SCORE) & 0xFFFF] + value & 0xFF', '            clubs[(at + SCORE) & 0xFFFF] = value & 0xFF'),
    ('        club, value = args[0], args[1]', '        club, value = args[1], args[0]'),
    ('        club, value = args[0], args[1]', '        club, value = args[0], args[2]'),
    # 21F0
    ('            clubs, at = club_at(ds[(TABLE + position) & 0xFFFF])\n            return clubs[(at + SCORE) & 0xFFFF]', '            clubs, at = club_at(ds[(TABLE + position) & 0xFFFF])\n            return clubs[(at + SCORE + 1) & 0xFFFF]'),
    ('            clubs, at = club_at(ds[(TABLE + position) & 0xFFFF])\n            return clubs[(at + SCORE) & 0xFFFF]', '            clubs, at = club_at(ds[(TABLE + position) & 0x7FFF])\n            return clubs[(at + SCORE) & 0xFFFF]'),
    ("            calls.append(('21F0', low, high, frame))", "            calls.append(('21F0', low, high, 0))"),
    ("            calls.append(('21F0', low, high, frame))", "            calls.append(('21F0', high, low, frame))"),
    ('            i, j = low, high', '            i, j = low, high - 1'),
    ('            i, j = low, high', '            i, j = low + 1, high'),
    ('            pivot = key((low + high & 0xFFFF) >> 1)', '            pivot = key((low + high) >> 1)'),
    ('            pivot = key((low + high & 0xFFFF) >> 1)', '            pivot = key((low + high & 0xFFFF) >> 2)'),
    ('            pivot = key((low + high & 0xFFFF) >> 1)', '            pivot = key(low)'),
    ('            pivot = key((low + high & 0xFFFF) >> 1)', '            pivot = key((low + high & 0xFFFF) + 1 >> 1)'),
    ('                while key(i) > pivot:', '                while key(i) >= pivot:'),
    ('                while key(j) < pivot:', '                while key(j) <= pivot:'),
    ('                while key(i) > pivot:', '                while key(i) < pivot:'),
    ('                while key(j) < pivot:', '                while key(j) > pivot:'),
    ('                    i = i + 1 & 0xFFFF\n                while', '                    i = i + 2 & 0xFFFF\n                while'),
    ('                    j = j - 1 & 0xFFFF\n                if i <= j:', '                    j = j - 2 & 0xFFFF\n                if i <= j:'),
    ('                if i <= j:\n                    swap', '                if i < j:\n                    swap'),
    ('                    put(at - 6, swap)', '                    put(at - 6, ds[(TABLE + j) & 0xFFFF])'),
    ('                    put(at - 6, swap)', '                    put(at - 6, swap & 0x7F)'),
    ('                    ds[(TABLE + i) & 0xFFFF] = ds[(TABLE + j) & 0xFFFF]\n', '                    ds[(TABLE + i) & 0xFFFF] = ds[(TABLE + j + 1) & 0xFFFF]\n'),
    ('                    ds[(TABLE + j) & 0xFFFF] = swap', '                    ds[(TABLE + j) & 0xFFFF] = ds[(TABLE + i) & 0xFFFF]'),
    ('                    i = i + 1 & 0xFFFF\n                    j = j - 1 & 0xFFFF\n                if i > j:', '                    i = i + 1 & 0xFFFF\n                    j = j - 2 & 0xFFFF\n                if i > j:'),
    ('                    i = i + 1 & 0xFFFF\n                    j = j - 1 & 0xFFFF\n                if i > j:', '                    i = i + 2 & 0xFFFF\n                    j = j - 1 & 0xFFFF\n                if i > j:'),
    ('                if i > j:\n                    break', '                if i >= j:\n                    break'),
    ('                if i > j:\n                    break', '                if i < j:\n                    break'),
    ('            put(at - 2, i)', '            put(at - 2, j)'),
    ('            put(at - 4, j)', '            put(at - 4, i)'),
    ('            put(at - 8, pivot)', '            put(at - 8, pivot + 1)'),
    ('            if low < j:', '            if low <= j:'),
    ('            if low < j:', '            if low > j:'),
    ('                sort(low, j, frame, at - 18)', '                sort(low, j - 1, frame, at - 18)'),
    ('                sort(low, j, frame, at - 18)', '                sort(low, j, 0, at - 18)'),
    ('                sort(low, j, frame, at - 18)', '                sort(j, low, frame, at - 18)'),
    ('            answer = i\n', '            answer = j\n'),
    ('            if i < high:', '            if i <= high:'),
    ('            if i < high:', '            if i > high:'),
    ('                answer = sort(i, high, frame, at - 18)', '                answer = sort(i + 1, high, frame, at - 18)'),
    ('                answer = sort(i, high, frame, at - 18)', '                answer = sort(i, high, frame + 1, at - 18)'),
    ('        ax = sort(args[0], args[1], args[2], bp)', '        ax = sort(args[1], args[0], args[2], bp)'),
    ('        ax = sort(args[0], args[1], args[2], bp)', '        ax = sort(args[0], args[1], args[1], bp)'),
    # 1EAA
    ('        first, last, level, frame = args', '        first, last, level, frame = args[1], args[0], args[2], args[3]'),
    ('        first, last, level, frame = args', '        first, last, level, frame = args[0], args[1], args[3], args[2]'),
    ('        count = 1\n        put(bp - 8, last)', '        count = 0\n        put(bp - 8, last)'),
    ('        put(bp - 8, last)', '        put(bp - 8, first)'),
    ('        ax = first\n        if first <= last:', '        ax = last\n        if first <= last:'),
    ('        if first <= last:\n            ax = last', '        if first < last:\n            ax = last'),
    ('        if first <= last:\n            ax = last', '        if first >= last:\n            ax = last'),
    ('            ax = last\n', '            ax = first\n'),
    ('            for position in range(first, last + 1):', '            for position in range(first, last):'),
    ('            for position in range(first, last + 1):', '            for position in range(first + 1, last + 1):'),
    ('                club = ds[(TABLE + position) & 0xFFFF]', '                club = ds[(TABLE + position + 1) & 0xFFFF]'),
    ('                club = ds[(TABLE + position) & 0xFFFF]', '                club = ds[(TABLE + position) & 0x7FFF]'),
    ('                old = clubs[(at + LEVEL) & 0xFFFF]', '                old = clubs[(at + LEVEL + 1) & 0xFFFF]'),
    ('                if level & 0xFF == 5 and', '                if level == 5 and'),
    ('                if level & 0xFF == 5 and', '                if level & 0xFF == 6 and'),
    ('                if level & 0xFF == 5 and', '                if level & 0x7F == 5 and'),
    ('                if level & 0xFF == 5 and stub', '                if level & 0xFF >= 5 and stub'),
    ('                if level & 0xFF == 5 and', '                if level & 0xFF != 5 and'),
    ("stub('1B8E', club) & 0xFF == 0:", "stub('1B8E', club) == 0:"),
    ("stub('1B8E', club) & 0xFF == 0:", "stub('1B8E', club) & 0xFF != 0:"),
    ("stub('1B8E', club) & 0xFF == 0:", "stub('1B8E', club) & 0x7F == 0:"),
    ("stub('1B8E', club) & 0xFF == 0:", "stub('1B8E', position) & 0xFF == 0:"),
    ("                    clubs[(at + LEVEL) & 0xFFFF] = 6\n", "                    clubs[(at + LEVEL) & 0xFFFF] = 5\n"),
    ("                    clubs[(at + LEVEL) & 0xFFFF] = level & 0xFF\n", "                    clubs[(at + LEVEL) & 0xFFFF] = level & 0x7F\n"),
    ("                    clubs[(at + LEVEL) & 0xFFFF] = level & 0xFF\n", "                    clubs[(at + LEVEL) & 0xFFFF] = level >> 8\n"),
    ("                new = clubs[(at + LEVEL) & 0xFFFF]\n", "                new = level & 0xFF\n"),
    ("                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0xFF", "                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) > 5 else count & 0xFF"),
    ("                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0xFF", "                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 4 else count & 0xFF"),
    ("                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0xFF", "                clubs[(at + PLACE) & 0xFFFF] = 0 if new >= 5 else count & 0xFF"),
    ("                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0xFF", "                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0x7F"),
    ("                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count & 0xFF", "                clubs[(at + PLACE) & 0xFFFF] = 0 if signed(new) >= 5 else count"),
    ("                count = count + 1 & 0xFFFF", "                count = count + 1 & 0xFF"),
    ("                count = count + 1 & 0xFFFF", "                count = count + 2 & 0xFFFF"),
    ("                if states[(base + 1) & 0xFFFF] != 1 and old != new:", "                if states[(base + 1) & 0xFFFF] != 1 and old == new:"),
    ("                if states[(base + 1) & 0xFFFF] != 1 and old != new:", "                if states[(base + 1) & 0xFFFF] == 1 and old != new:"),
    ("                if states[(base + 1) & 0xFFFF] != 1 and old != new:", "                if states[base & 0xFFFF] != 1 and old != new:"),
    ("                if states[(base + 1) & 0xFFFF] != 1 and old != new:", "                if states[(base + 1) & 0xFFFF] != 1 or old != new:"),
    ("                if states[(base + 1) & 0xFFFF] != 1 and old != new:", "                if states[(base + 1) & 0xFFFF] != 1 and signed(old) != signed(new) + 1:"),
    ("                if states[(base + 1) & 0xFFFF] != 1 and old != new:", "                if states[(base + 1) & 0x7FFF] != 1 and old != new:"),
    ("                    if signed(old) > signed(new):", "                    if old > new:"),
    ("                    if signed(old) > signed(new):", "                    if signed(old) < signed(new):"),
    ("                        counter = frame + signed(new) - 0x5C", "                        counter = frame + new - 0x5C"),
    ("                        counter = frame + signed(new) - 0x5C", "                        counter = frame + signed(new) - 0x5D"),
    ("                        counter = frame + signed(new) - 0x5C", "                        counter = frame + signed(old) - 0x5C"),
    ("                        counter = frame + signed(new) - 0x5C", "                        counter = frame + 2 * signed(new) - 0x5C"),
    ("                        counter = frame + signed(old) - 0x64", "                        counter = frame + signed(old) - 0x63"),
    ("                        counter = frame + signed(old) - 0x64", "                        counter = frame + old - 0x64"),
    ("                        counter = frame + signed(old) - 0x64", "                        counter = frame + signed(new) - 0x64"),
    ("                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF\n                        dx = ss[counter & 0xFFFF]\n                        ss[(frame + 6 * signed(new)", "                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1\n                        dx = ss[counter & 0xFFFF]\n                        ss[(frame + 6 * signed(new)"),
    ("                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF\n                        dx = ss[counter & 0xFFFF]\n                        ss[(frame + 6 * signed(old)", "                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1\n                        dx = ss[counter & 0xFFFF]\n                        ss[(frame + 6 * signed(old)"),
    ("                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF\n                        dx = ss[counter & 0xFFFF]\n                        ss[(frame + 6 * signed(new)", "                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 2 & 0xFF\n                        dx = ss[counter & 0xFFFF]\n                        ss[(frame + 6 * signed(new)"),
    ("                        counter = frame + signed(new) - 0x5C\n                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF\n                        dx = ss[counter & 0xFFFF]", "                        counter = frame + signed(new) - 0x5C\n                        ss[counter & 0xFFFF] = ss[counter & 0xFFFF] + 1 & 0xFF\n                        dx = count"),
    ("                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(new) + dx - 0x2A) & 0xFFFF] = club"),
    ("                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club", "                        ss[(frame + 5 * signed(new) + dx - 0x2B) & 0xFFFF] = club"),
    ("                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(old) + dx - 0x2B) & 0xFFFF] = club"),
    ("                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club & 0x7F"),
    ("                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(new) + dx - 0x2B) & 0x7FFF] = club"),
    ("                        ss[(frame + 6 * signed(old) + dx - 0x55) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(old) + dx - 0x56) & 0xFFFF] = club"),
    ("                        ss[(frame + 6 * signed(old) + dx - 0x55) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(new) + dx - 0x55) & 0xFFFF] = club"),
    ("                        ss[(frame + 6 * signed(old) + dx - 0x55) & 0xFFFF] = club", "                        ss[(frame + 6 * signed(old) + dx - 0x55) & 0xFFFF] = position & 0xFF"),
    ("                        ss[(frame + 6 * signed(old) + dx - 0x55) & 0xFFFF] = club", "                        ss[(frame + 6 * old + dx - 0x55) & 0xFFFF] = club"),
    ('            put(bp - 2, position)', '            put(bp - 2, first)'),
    ('            ss[(bp - 5) & 0xFFFF] = old', '            ss[(bp - 6) & 0xFFFF] = old'),
    ('            put(bp - 0xC, at)', '            put(bp - 0xB, at)'),
    ('            put(bp - 0xA, word(CLUB62_AT + 2))', '            put(bp - 0xA, word(CLUB62_AT))'),
    ('        put(bp - 4, count)', '        put(bp - 4, count - 1)'),
    ("        raise KeyError(name)\n    return (ax, dx),", "        raise KeyError(name)\n    return (dx, ax),"),
    ("        raise KeyError(name)\n    return (ax, dx), calls,", "        raise KeyError(name)\n    return (ax, 0), calls,"),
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
