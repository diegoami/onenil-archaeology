"""T615 (F610): the country list and the manager of the month as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t615_check', ROOT / 'runs/T615/check.py')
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
    ('line = (country - 1) % 16 + 1', 'line = country % 16 + 1'),
    ('range(first, first + 16), 4', 'range(first, first + 15), 4'),
    ('elif first != 1:', 'elif first != 17:'),
    ('elif first < 113:', 'elif first < 97:'),
    ('first, line = 113, 16', 'first, line = 112, 16'),
    ('if key == 2:\n            break', 'if key == 3:\n            break'),
    ('if form > best:', 'if form >= best:'),
    ('raise_4a8f(w, w.byte(\'game\', 0x21 + k), 4)', 'raise_4a8f(w, w.byte(\'game\', 0x21 + k), 5)'),
    ('min(0xB0, rating)', 'min(0xC0, rating)'),
    ('record + 0x28).to_bytes', 'record + 0x2A).to_bytes'),
    ('row = 0x13 + k', 'row = 0x12 + k'),
    ('= 0\n    month_screen_7090(w)', '= 1\n    month_screen_7090(w)'),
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
