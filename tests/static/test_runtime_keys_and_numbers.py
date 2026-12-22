"""T575 (F570): the keyboard interrupt, the messages and the number and string routines as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t575_check', ROOT / 'runs/T575/check.py')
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
    ('if scan & 0x7F <= 0x56:', 'if scan & 0x7F <= 0x57:'),
    ('if 0x47 <= scan <= 0x53:', 'if 0x47 <= scan <= 0x52:'),
    ('shift = int(not shift)', 'shift = 1'),
    ('0x200 if ds[0xDEA3 + 0x38]', '0x100 if ds[0xDEA3 + 0x38]'),
    ("ord('n'), ord('y')):", "ord('n')):"),
    ('code in (0, 1):', 'code == 0:'),
    ('0x9C: 0x0E42', '0x9C: 0x0E32'),
    ('if w.word(w.data, record_at + 0x12) & 1:', 'if w.word(w.data, record_at + 0x12):'),
    ('joined = (copy(s, 1, index - 1) + source)', 'joined = (copy(s, 1, index) + source)'),
    ('index + min(count, 255)', 'index + min(count, 5)'),
    ('7 if 0x30 + d >= 0x3A else 0', '39 if 0x30 + d >= 0x3A else 0'),
    ('total = max(width, length)', 'total = length'),
    ('width = min(width, maxlen)', 'width = width'),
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
