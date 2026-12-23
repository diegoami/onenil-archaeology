"""T291 (F286): the scout's list routines `01EF:03BD`, `04A4`, `0572`, `0E7D` and `1B55:453D`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import signal
import subprocess
import sys
from pathlib import Path

import pytest
from fast_mutants import first_difference

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t291_check", ROOT / "runs/T291/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


class MutantTimeout(BaseException):         # not an Exception: the checker's own `except Exception` must not swallow it
    pass


def _timeout(signum, frame):
    raise MutantTimeout('a mutant ran too long')


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [check.random_case(rng, '03BD') for _ in range(250)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_01EF_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_01EF_01.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('453D', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, TABLE, PLAYERS, P8 = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA', 'TEAMS, TABLE, PLAYERS, P8 = 0xD7D2, 0xD7C2, 0xD7BE, 0xD7BA'),
    ('TEAMS, TABLE, PLAYERS, P8 = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA', 'TEAMS, TABLE, PLAYERS, P8 = 0xD7C2, 0xD7D2, 0xD7BA, 0xD7BE'),
    ('LIST, COUNT = 0xD1DA, 0xD686', 'LIST, COUNT = 0xD1DB, 0xD686'),
    ('LIST, COUNT = 0xD1DA, 0xD686', 'LIST, COUNT = 0xD1DA, 0xD687'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('CLUB_IDS = 0xD7D5', 'CLUB_IDS = 0xD7D6'),
    ('(u16(ds, LIST + 2 * i) << 3 & 0xFFFF) + 7)', '(u16(ds, LIST + 2 * i) << 3 & 0xFFFF) + 6)'),
    ('(u16(ds, LIST + 2 * i) << 3 & 0xFFFF) + 7)', '(u16(ds, LIST + 2 * i) << 4 & 0xFFFF) + 7)'),
    ('pivot = key(((lo + hi) & 0xFFFF) >> 1)', 'pivot = key(lo)'),
    ('pivot = key(((lo + hi) & 0xFFFF) >> 1)', 'pivot = key(((lo + hi + 1) & 0xFFFF) >> 1)'),
    ('while key(i) < pivot and i not in seen:', 'while key(i) <= pivot and i not in seen:'),
    ('while key(i) < pivot and i not in seen:', 'while key(i) > pivot and i not in seen:'),
    ('while key(j) > pivot and j not in seen:', 'while key(j) >= pivot and j not in seen:'),
    ('while key(j) > pivot and j not in seen:', 'while key(j) < pivot and j not in seen:'),
    ('            if i <= j:\n                a, b', '            if i < j:\n                a, b'),
    ('                put(LIST + 2 * i, b)\n                put(LIST + 2 * j, a)', '                put(LIST + 2 * i, a)\n                put(LIST + 2 * j, b)'),
    ('                i = i + 1 & 0xFFFF\n                j = j - 1 & 0xFFFF', '                i = i + 2 & 0xFFFF\n                j = j - 1 & 0xFFFF'),
    ('        if range(lo, j):', '        if range(lo, i):'),
    ('        if range(i, hi):', '        if range(i + 1, hi):'),
    ('        if u16(ds, COUNT) < 0x190:', '        if u16(ds, COUNT) <= 0x190:'),
    ('        if u16(ds, COUNT) < 0x190:', '        if u16(ds, COUNT) < 0x18F:'),
    ('            put(LIST + 2 * u16(ds, COUNT), w)', '            put(LIST + 2 * u16(ds, COUNT) + 2, w)'),
    ('(u16(ds, TABLE) + 4) & 0xFFFF]) & 0xFFFF]', '(u16(ds, TABLE) + 3) & 0xFFFF]) & 0xFFFF]'),
    ('for i in range(1, 21):', 'for i in range(1, 20):'),
    ('for i in range(1, 21):', 'for i in range(1, 22):'),
    ("            if w == 0 or reg['p8'][(u16(ds, P8) + (w << 3 & 0xFFFF)) & 0xFFFF] == club or", "            if reg['p8'][(u16(ds, P8) + (w << 3 & 0xFFFF)) & 0xFFFF] == club or"),
    ('(w << 3 & 0xFFFF)) & 0xFFFF] == club or', '(w << 3 & 0xFFFF)) & 0xFFFF] != club or'),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] <= 0x11:', '(w << 3 & 0xFFFF) + 1) & 0xFFFF] <= 0x12:'),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] <= 0x11:', '(w << 3 & 0xFFFF) + 1) & 0xFFFF] < 0x11:'),
    ("reg['players'][(at + 0xD) & 0xFFFF] == 2 or reg['players'][(at + 0xC) & 0xFFFF] == 0:", "reg['players'][(at + 0xD) & 0xFFFF] == 2 and reg['players'][(at + 0xC) & 0xFFFF] == 0:"),
    ("reg['players'][(at + 0xD) & 0xFFFF] == 2 or reg['players'][(at + 0xC) & 0xFFFF] == 0:", "reg['players'][(at + 0xD) & 0xFFFF] == 3 or reg['players'][(at + 0xC) & 0xFFFF] == 0:"),
    ("reg['players'][(at + 0xD) & 0xFFFF] == 2 or reg['players'][(at + 0xC) & 0xFFFF] == 0:", "reg['players'][(at + 0xD) & 0xFFFF] == 2 or reg['players'][(at + 0xC) & 0xFFFF] != 0:"),
    ('        put(COUNT, 0)\n        put(LIST + 2, 0)', '        put(LIST + 2, 0)'),
    ('        put(COUNT, 0)\n        put(LIST + 2, 0)', '        put(COUNT, 0)'),
    ('for i in range(1, 0xB1):', 'for i in range(1, 0xB0):'),
    ('for i in range(1, 0xB1):', 'for i in range(1, 0xB2):'),
    ('(club * 0x3E & 0xFFFF) - 7) & 0xFFFF]', '(club * 0x3E & 0xFFFF) - 6) & 0xFFFF]'),
    ('if int(1 <= level <= 5) == kind & 0xFF:', 'if int(1 <= level <= 4) == kind & 0xFF:'),
    ('if int(1 <= level <= 5) == kind & 0xFF:', 'if int(0 <= level <= 5) == kind & 0xFF:'),
    ('if int(1 <= level <= 5) == kind & 0xFF:', 'if int(1 <= level <= 5) == kind:'),
    ('(club * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF)', '(club * 0x3E & 0xFFFF) + 0xFFC3) & 0xFFFF)'),
    ('                if club == ds[MANAGER_CLUB + 1]:', '                if club != ds[MANAGER_CLUB + 1]:'),
    ('                    offer(0x5400, (u16(ds, TABLE) + 0x58) & 0xFFFF)\n                elif', '                    offer(0x5400, (u16(ds, TABLE) + 0x80) & 0xFFFF)\n                elif'),
    ('elif club == ds[MANAGER_CLUB + 2]:', 'elif club == ds[MANAGER_CLUB + 1]:'),
    ('        if range(1, u16(ds, COUNT)):', '        if range(2, u16(ds, COUNT)):'),
    ('        frame[FRAME - 5] = 1\n', '        frame[FRAME - 5] = 0\n'),
    ('        frame[FRAME - 2], frame[FRAME - 1] = 1, 0', '        frame[FRAME - 2], frame[FRAME - 1] = 0, 0'),
    ("        calls.append(('0085',))\n        build(frame[FRAME - 6])", '        build(frame[FRAME - 6])'),
    ('        build(frame[FRAME - 6])', '        build(frame[FRAME - 5])'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(120)                       # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
    try:
        found = first_difference(check, mutated_model(old, new), SMALL) != []
    except MutantTimeout:
        found = True
    finally:
        signal.alarm(0)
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
