"""T384 (F379): the timer restore `1998:00CD` and the match preparation `1998:0C7A` with `0C23`: the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t384_check", ROOT / "runs/T384/check.py")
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
    assert check.build_state(check.call('00CD', (), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TIMER_MODE, TIMER_PORT = 0x43, 0x40', 'TIMER_MODE, TIMER_PORT = 0x42, 0x40'),
    ('TIMER_MODE, TIMER_PORT = 0x43, 0x40', 'TIMER_MODE, TIMER_PORT = 0x43, 0x42'),
    ('TIMER_VECTOR = 0x1C', 'TIMER_VECTOR = 0x08'),
    ('SAVED_VECTOR = 0xD1D0', 'SAVED_VECTOR = 0xD1D1'),
    ('CLUBS = 0x40', 'CLUBS = 0x41'),
    ('CLUBS_SEG = 0x5400', 'CLUBS_SEG = 0x5401'),
    ('PLAYERS = 0x20', 'PLAYERS = 0x21'),
    ('EXTRA = 0x40', 'EXTRA = 0x41'),
    ('CLUB_SIZE = 0x3E', 'CLUB_SIZE = 0x3D'),
    ('FORMATION = 0x39', 'FORMATION = 0x3A'),
    ('FIXTURE = 0xD6E4', 'FIXTURE = 0xD6E6'),
    ('FORMATION_OF_CLUB = 0xD885', 'FORMATION_OF_CLUB = 0xD884'),
    ('FORMATION_BYTE = 0x93F7', 'FORMATION_BYTE = 0x93F8'),
    ('ROLES = 0x9404', 'ROLES = 0x9405'),
    ('ROLE_SIZE = 14', 'ROLE_SIZE = 13'),
    ('SQUAD = 20', 'SQUAD = 19'),
    ('SQUAD = 20', 'SQUAD = 21'),
    ('STARTERS = 11', 'STARTERS = 10'),
    ('STARTERS = 11', 'STARTERS = 12'),
    ('RESET_BYTE = 0xA', 'RESET_BYTE = 0xB'),
    ('ROLE_BYTE = 6', 'ROLE_BYTE = 7'),
    ("('out', TIMER_MODE, 0x36), ('out', TIMER_PORT, 0xFF), ('out', TIMER_PORT, 0xFF)", "('out', TIMER_MODE, 0x34), ('out', TIMER_PORT, 0xFF), ('out', TIMER_PORT, 0xFF)"),
    ("('out', TIMER_MODE, 0x36), ('out', TIMER_PORT, 0xFF), ('out', TIMER_PORT, 0xFF)", "('out', TIMER_MODE, 0x36), ('out', TIMER_PORT, 0xFF), ('out', TIMER_PORT, 0x7F)"),
    ('word(SAVED_VECTOR + 2), word(SAVED_VECTOR)', 'word(SAVED_VECTOR), word(SAVED_VECTOR + 2)'),
    ('        clubs[base(club) + FORMATION] = formation & 0xFF', '        clubs[base(club) + FORMATION] = formation'),
    ('        clubs[base(club) + FORMATION] = formation & 0xFF', '        clubs[base(club) + FORMATION] = formation & 0x7F'),
    ("            if slot(club, k):\n                helper('53FB', slot(club, k))", "            if not slot(club, k):\n                helper('53FB', slot(club, k))"),
    ('        for k in range(1, SQUAD + 1):\n            if slot(club, k):', '        for k in range(1, SQUAD):\n            if slot(club, k):'),
    ("            if helper('0E7A', club) & 0xFF:\n                continue", "            if helper('0E7A', club):\n                continue"),
    ("            if helper('0E7A', club) & 0xFF:\n                continue", "            if not helper('0E7A', club) & 0xFF:\n                continue"),
    ('        for side in range(2):', '        for side in range(1):'),
    ('            club = word(FIXTURE + 2 * side)', '            club = word(FIXTURE + side)'),
    ('            for k in range(1, SQUAD + 1):\n                extra[', '            for k in range(1, SQUAD):\n                extra['),
    ('EXTRA + slot(club, k) * 15 + RESET_BYTE', 'EXTRA + slot(club, k) * 14 + RESET_BYTE'),
    ('            number = ds[FORMATION_OF_CLUB + club]', '            number = ds[FORMATION_OF_CLUB + club + 1]'),
    ('formation_step(club, ds[FORMATION_BYTE + number])', 'formation_step(club, ds[FORMATION_BYTE + club])'),
    ("            helper('7777', CLUBS_SEG, base(club), club)", "            helper('7777', CLUBS_SEG, base(club), 0)"),
    ("            helper('7777', CLUBS_SEG, base(club), club)\n            for k in range(1, STARTERS + 1):", '            for k in range(1, STARTERS + 1):'),
    ('ds[(ROLES + ROLE_SIZE * number + k) & 0xFFFF]', 'ds[(ROLES + ROLE_SIZE * number + k - 1) & 0xFFFF]'),
    ('    def base(club):\n        return (CLUBS + CLUB_SIZE * club - CLUB_SIZE) & 0xFFFF', '    def base(club):\n        return (CLUBS + CLUB_SIZE * club) & 0xFFFF'),
    ('        return clubs[base(club) + 2 * k - 2] | clubs[base(club) + 2 * k - 1] << 8', '        return clubs[base(club) + 2 * k - 2]'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    signal.signal(signal.SIGALRM, _timeout)
    signal.alarm(40)                        # a wrong reading may loop for ever: that too is a rule found wrong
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
