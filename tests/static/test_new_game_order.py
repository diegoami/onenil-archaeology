"""T320 (F315): the new game's order: the entry `0000:0000`, `01EF:3CDA` and `0006:0B57`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import signal
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t320_check", ROOT / "runs/T320/check.py")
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
    assert check.build_state(check.call('3CDA', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TABLE, TEAMS = 0xD7D2, 0xD7C2', 'TABLE, TEAMS = 0xD7C2, 0xD7D2'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('CLUB_IDS = 0xD7D5', 'CLUB_IDS = 0xD7D6'),
    ("ENTRY_CALLS = ('26C9:0000', '24BC:1EEE',", "ENTRY_CALLS = ('24BC:1EEE', '26C9:0000',"),
    ("'0AB9:ED8F', '0006:1E82')", "'0006:1E82', '0AB9:ED8F')"),
    ('        ds[0xDCBA] = ds[0xDCBB] = 0\n', '        ds[0xDCBA] = 0\n'),
    ('        ds[0xDCBA] = ds[0xDCBB] = 0\n', '        ds[0xDCBB] = 0\n'),
    ("reg['table'][(table + 4) & 0xFFFF] = 1\n        reg['table'][(table + 2) & 0xFFFF] = 7", "reg['table'][(table + 4) & 0xFFFF] = 2\n        reg['table'][(table + 2) & 0xFFFF] = 7"),
    ("reg['table'][(table + 2) & 0xFFFF] = 7", "reg['table'][(table + 2) & 0xFFFF] = 6"),
    ("reg['table'][(table + 2) & 0xFFFF] = 7", "reg['table'][(table + 3) & 0xFFFF] = 7"),
    ('for i in range(0x11, 0x15):', 'for i in range(0x11, 0x14):'),
    ('for i in range(0x11, 0x15):', 'for i in range(0x12, 0x15):'),
    ('(record(ds[(CLUB_IDS + i) & 0xFFFF]) + 0x38) & 0xFFFF] = ds[(0x2A1 + i) & 0xFFFF]', '(record(ds[(CLUB_IDS + i) & 0xFFFF]) + 0x39) & 0xFFFF] = ds[(0x2A1 + i) & 0xFFFF]'),
    ('(record(ds[(CLUB_IDS + i) & 0xFFFF]) + 0x38) & 0xFFFF] = ds[(0x2A1 + i) & 0xFFFF]', '(record(ds[(CLUB_IDS + i) & 0xFFFF]) + 0x38) & 0xFFFF] = ds[(0x2A2 + i) & 0xFFFF]'),
    ("for i in range(1, 0xB1):\n            club = ds[(CLUB_IDS + i) & 0xFFFF]\n            reg['teams']", "for i in range(1, 0xB0):\n            club = ds[(CLUB_IDS + i) & 0xFFFF]\n            reg['teams']"),
    ("for i in range(1, 0xB1):\n            club = ds[(CLUB_IDS + i) & 0xFFFF]\n            reg['teams']", "for i in range(2, 0xB1):\n            club = ds[(CLUB_IDS + i) & 0xFFFF]\n            reg['teams']"),
    ("reg['teams'][(record(club) + 0x39) & 0xFFFF] = ds[(0x93F7 + ds[(0xD885 + club) & 0xFFFF]) & 0xFFFF]", "reg['teams'][(record(club) + 0x38) & 0xFFFF] = ds[(0x93F7 + ds[(0xD885 + club) & 0xFFFF]) & 0xFFFF]"),
    ('ds[(0x93F7 + ds[(0xD885 + club) & 0xFFFF]) & 0xFFFF]', 'ds[(0x93F8 + ds[(0xD885 + club) & 0xFFFF]) & 0xFFFF]'),
    ('ds[(0x93F7 + ds[(0xD885 + club) & 0xFFFF]) & 0xFFFF]', 'ds[(0x93F7 + ds[(0xD886 + club) & 0xFFFF]) & 0xFFFF]'),
    ('block = table + 0xA8', 'block = table + 0xA9'),
    ('        n = 0x25\n', '        n = 0x24\n'),
    ('for k in range(n - 8, n):', 'for k in range(n - 7, n):'),
    ('for k in range(n - 8, n):', 'for k in range(n - 9, n):'),
    ('for k in (0x18, 0x19, 0x15, 0x04):', 'for k in (0x18, 0x19, 0x14, 0x04):'),
    ('for k in (0x18, 0x19, 0x15, 0x04):', 'for k in (0x18, 0x19, 0x15):'),
    ("        put(reg['table'], block + n, src)", "        put(reg['table'], block + n + 1, src)"),
    ("        for stub in ('01EF:25FD', '01EF:3CB1', '01EF:2CD1'):", "        for stub in ('01EF:3CB1', '01EF:25FD', '01EF:2CD1'):"),
    ("        reg['table'][(table + 4) & 0xFFFF] = 0\n        while True:", "        reg['table'][(table + 4) & 0xFFFF] = 1\n        while True:"),
    ("calls.append(('0006:07A1', 0))", "calls.append(('0006:07A1', 1))"),
    ('            club = ds[(MANAGER_CLUB + m) & 0xFFFF]\n            if club == 0:', '            club = ds[(MANAGER_CLUB + m) & 0xFFFF]\n            if club == 1:'),
    ('& 0xFF      # the club browser gives the manager his club', '& 0x7F      # the club browser gives the manager his club'),
    ("word = u16(reg['teams'], record(club) + 0x28)", "word = u16(reg['teams'], record(club) + 0x2A)"),
    ("put(reg['table'], table + 2 * m + 3, [word & 0xFF, word >> 8])", "put(reg['table'], table + 2 * m + 4, [word & 0xFF, word >> 8])"),
    ("put(reg['table'], table + 2 * m + 3, [word & 0xFF, word >> 8])", "put(reg['table'], table + m + 3, [word & 0xFF, word >> 8])"),
    ("put(reg['table'], table + 2 * m + 3, [word & 0xFF, word >> 8])", "put(reg['table'], table + 2 * m + 3, [word >> 8, word & 0xFF])"),
    ("calls.append(('0006:0AA0', word))", "calls.append(('0006:0AA0', word & 0xFF))"),
    ("reg['teams'][(record(club) + 0x3A) & 0xFFFF] = 1", "reg['teams'][(record(club) + 0x3B) & 0xFFFF] = 1"),
    ("calls.append(('01EF:27E1', m))", "calls.append(('01EF:27E1', club))"),
    ("            if m == reg['table'][(table + 3) & 0xFFFF]:", "            if m == reg['table'][(table + 2) & 0xFFFF]:"),
    ("            if m == reg['table'][(table + 3) & 0xFFFF]:", "            if m == reg['table'][(table + 3) & 0xFFFF] + 1:"),
    ("        reg['table'][(table + 4) & 0xFFFF] = 1\n\n    try:", "        reg['table'][(table + 4) & 0xFFFF] = 0\n\n    try:"),
    ("                calls.append(('232A:0085',))\n                c3cda()", "                calls.append(('232A:0085',))\n                c0b57()"),
    ("                c3cda()\n                c0b57()\n            calls.append(('0006:1B52',))", "                c3cda()\n            calls.append(('0006:1B52',))"),
    ("            calls.append(('0006:1B52',))\n            calls.append(('26C9:0116', 0))", "            calls.append(('0006:1B52',))"),
    ("if (queue['1B55:0CF2'].pop(0) if queue.get('1B55:0CF2') else 0) & 0xFF == 0:", "if (queue['1B55:0CF2'].pop(0) if queue.get('1B55:0CF2') else 0) == 0:"),
    ("if (queue['1B55:0CF2'].pop(0) if queue.get('1B55:0CF2') else 0) & 0xFF == 0:", "if (queue['1B55:0CF2'].pop(0) if queue.get('1B55:0CF2') else 0) & 0xFF != 0:"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(120)                       # a wrong reading of the quicksort's scans may never end: that too is a rule found wrong
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []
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
