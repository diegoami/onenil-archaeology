"""T521 (F516): the player panel's routines as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t521_check', ROOT / 'runs/T521/check.py')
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
    ('for k in range(1, 12):', 'for k in range(1, 11):'),
    ('int(club == w.word(w.ds, 0xD6E6))', 'int(club != w.word(w.ds, 0xD6E6))'),
    ('if w.ds[0x0D91] and man:', 'if man:'),
    ('if w.p8(pid, 6) < 2:', 'if w.p8(pid, 6) < 1:'),
    ('if bit(8, flags) or bit(6, flags):', 'if bit(8, flags):'),
    ('own = bit(i + 4, w.p15(pid, 0x0A))', 'own = bit(i, w.p15(pid, 0x0A))'),
    ('w.ds[0x8608:0x8708] = saved', 'pass'),
    ('w.p8(pid, 1) < 18', 'w.p8(pid, 1) < 17'),
    ('value = max(0, min(value, 0x100))', 'value = min(value, 0x100)'),
    ('signed(value) >= limit', 'signed(value) > limit'),
    ('value % 100:02d', 'value % 100:d'),
    ('position in wrong or (position == 0) != (first == 0)', 'position in wrong'),
    ('% 6 +', '% 5 +'),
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
