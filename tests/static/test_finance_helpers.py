"""T294 (F289): the routines `06E8:0596`, `1B55:53C6` and `1B55:19CD`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t294_check", ROOT / "runs/T294/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_06E8_01.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_06E8_01.asm']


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
    assert check.build_state(check.call('53C6', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7C2, 0xD7D2, 0xD7BE, 0xDCC4, 0xD7CA', 'TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7D2, 0xD7C2, 0xD7BE, 0xDCC4, 0xD7CA'),
    ('TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7C2, 0xD7D2, 0xD7BE, 0xDCC4, 0xD7CA', 'TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7C2, 0xD7D2, 0xD7CA, 0xDCC4, 0xD7BE'),
    ('TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7C2, 0xD7D2, 0xD7BE, 0xDCC4, 0xD7CA', 'TEAMS, TABLE, PLAYERS, FIN, CAL = 0xD7C2, 0xD7D2, 0xD7BE, 0xDCC8, 0xD7CA'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('LEVEL_VALUES = 0x2FE', 'LEVEL_VALUES = 0x2FF'),
    ('(args[0] * 0x5E & 0xFFFF) - 0x5E', '(args[0] * 0x5E & 0xFFFF) - 0x5D'),
    ('(args[0] * 0x5E & 0xFFFF) - 0x5E', '(args[0] * 0x5C & 0xFFFF) - 0x5E'),
    ('put_dword(at + 0xE, 0)', 'put_dword(at + 0xF, 0)'),
    ("if reg['table'][u16(ds, TABLE) & 0xFFFF] % 6:", "if reg['table'][u16(ds, TABLE) & 0xFFFF] % 7:"),
    ("if reg['table'][u16(ds, TABLE) & 0xFFFF] % 6:", "if not reg['table'][u16(ds, TABLE) & 0xFFFF] % 6:"),
    ("if reg['table'][u16(ds, TABLE) & 0xFFFF] % 6:", "if reg['table'][(u16(ds, TABLE) + 1) & 0xFFFF] % 6:"),
    ('(u16(ds, TABLE) + 4) & 0xFFFF]) & 0xFFFF]', '(u16(ds, TABLE) + 3) & 0xFFFF]) & 0xFFFF]'),
    ('(club * 0x3E & 0xFFFF) - 0x3E', '(club * 0x3E & 0xFFFF) - 0x3D'),
    ("level = reg['teams'][(rec + 0x37) & 0xFFFF]", "level = reg['teams'][(rec + 0x36) & 0xFFFF]"),
    ('(LEVEL_VALUES + level - (256 if level >= 128 else 0)) & 0xFFFF] * 1000 & 0xFFFFFFFF', '(LEVEL_VALUES + level) & 0xFFFF] * 1000 & 0xFFFFFFFF'),
    ('(LEVEL_VALUES + level - (256 if level >= 128 else 0)) & 0xFFFF] * 1000 & 0xFFFFFFFF', '(LEVEL_VALUES + level - (256 if level >= 128 else 0)) & 0xFFFF] * 1001 & 0xFFFFFFFF'),
    ("extra = (0x11 - reg['teams'][(rec + 0x36) & 0xFFFF]) * 1000 & 0xFFFF", "extra = (0x11 - reg['teams'][(rec + 0x36) & 0xFFFF]) * 1000 & 0xFFFFFFFF"),
    ("extra = (0x11 - reg['teams'][(rec + 0x36) & 0xFFFF]) * 1000 & 0xFFFF", "extra = (0x12 - reg['teams'][(rec + 0x36) & 0xFFFF]) * 1000 & 0xFFFF"),
    ("extra = (0x11 - reg['teams'][(rec + 0x36) & 0xFFFF]) * 1000 & 0xFFFF", "extra = (0x11 - reg['teams'][(rec + 0x37) & 0xFFFF]) * 1000 & 0xFFFF"),
    ('put_dword(at + 0xE, amount + extra & 0xFFFFFFFF)', 'put_dword(at + 0xE, amount & 0xFFFFFFFF)'),
    ('put_dword(at + 0xE, amount + extra & 0xFFFFFFFF)', 'put_dword(at + 0xE, amount + extra & 0xFFFF)'),
    ("calls.append(('00D5', 8, seg, rec))\n        calls.append(('00F8', 4, seg, rec))", "calls.append(('00D5', 8, seg, rec))"),
    ("calls.append(('00D5', 8, seg, rec))\n        calls.append(('00F8', 4, seg, rec))", "calls.append(('00F8', 4, seg, rec))\n        calls.append(('00D5', 8, seg, rec))"),
    ("calls.append(('00D5', 8, seg, rec))", "calls.append(('00D5', 7, seg, rec))"),
    ("calls.append(('00F8', 4, seg, rec))", "calls.append(('00F8', 5, seg, rec))"),
    ('(args[0] * 15 & 0xFFFF) + 0xA) & 0xFFFF', '(args[0] * 15 & 0xFFFF) + 0xB) & 0xFFFF'),
    ('(args[0] * 15 & 0xFFFF) + 0xA) & 0xFFFF', '(args[0] * 16 & 0xFFFF) + 0xA) & 0xFFFF'),
    ('(fw(0xA) * 0xAE & 0xFFFF) + 3 * fw(8) + 0xFF4F', '(fw(0xA) * 0xAD & 0xFFFF) + 3 * fw(8) + 0xFF4F'),
    ('(fw(0xA) * 0xAE & 0xFFFF) + 3 * fw(8) + 0xFF4F', '(fw(8) * 0xAE & 0xFFFF) + 3 * fw(0xA) + 0xFF4F'),
    ('(fw(0xA) * 0xAE & 0xFFFF) + 3 * fw(8) + 0xFF4F', '(fw(0xA) * 0xAE & 0xFFFF) + 2 * fw(8) + 0xFF4F'),
    ('(fw(0xA) * 0xAE & 0xFFFF) + 3 * fw(8) + 0xFF4F', '(fw(0xA) * 0xAE & 0xFFFF) + 3 * fw(8) + 0xFF50'),
    ("reg['cal'][(at + 2) & 0xFFFF] & 0xF == args[0]", "reg['cal'][(at + 2) & 0xFFFF] & 0x7 == args[0]"),
    ("reg['cal'][(at + 2) & 0xFFFF] & 0xF == args[0]", "reg['cal'][(at + 3) & 0xFFFF] & 0xF == args[0]"),
    ("reg['cal'][(at + 2) & 0xFFFF] & 0xF == args[0]", "reg['cal'][(at + 2) & 0xFFFF] & 0xF != args[0]"),
    ("reg['cal'][(at + 2) & 0xFFFF] & 0xF == args[0]", "reg['cal'][(at + 2) & 0xFFFF] & 0xF == args[0] & 0xFF"),
    ('value = fw(8) if', 'value = fw(6) if'),
    ('else fw(6)', 'else fw(8)'),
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
