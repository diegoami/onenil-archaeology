"""T533 (F528): five routines of segment 1B55 as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t533_check', ROOT / 'runs/T533/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_machine_code_equals_the_model():
    assert check.all_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_the_record_holds():
    assert check.listing_problems() == []


def test_a_changed_record_is_found():
    record = check.record_now()
    record['digest'] = '0' * 64
    assert check.listing_problems(record) == ['digest differs from the record']


def mutated_model(old, new):
    """The model with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__dict__['__file__'] = 'model.py'
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


MUTANTS = [     # each is a wrong reading of the routines
    ('for i in range(11):', 'for i in range(10):'),
    ('status & 0xA6', 'status & 0xA4'),
    ('for line in (1, 2, 3))', 'for line in (0, 1, 2))'),
    ('row, column + 4)', 'row, column + 5)'),
    ('column - 2)', 'column - 1)'),
    ('home, away = (a + c) & 0xFF, (b + d) & 0xFF', 'home, away = (a + d) & 0xFF, (b + c) & 0xFF'),
    ('mark_15cf(w, club, second_leg, row, column)', 'mark_15cf(w, club, first_leg, row, column)'),
    ('and club not in seen:', ':'),
    ('seen.update((club, opponent))', 'seen.add(club)'),
    ('while name(i) < pivot:', 'while name(i) <= pivot and i < high:'),
    ('name((low + high) >> 1)', 'name(low)'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.probe_problems(model=mutated_model(old, new)) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found
