"""T517 (F512): six helpers of segment 1B55 as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t517_check', ROOT / 'runs/T517/check.py')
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
    ('energy < 1', 'energy < 0'),
    ('for bit in (8, 6, 2, 3)', 'for bit in (8, 6, 2, 4)'),
    ('rest >> 1 if', 'rest >> 2 if'),
    ('< 0x15 else rest', '<= 0x15 else rest'),
    ('return club in (w.ds[0xDCBA], w.ds[0xDCBB])', 'return club in (w.ds[0xDCBA],)'),
    ('if not club:\n        return', 'if club == 1:\n        return'),
    ('p8[6] = 0x0E', 'p8[6] = 0'),
    ('if rank(j) < rank(j - 1):', 'if rank(j) <= rank(j - 1):'),
    ('name + cs(0x12AF) + stage_11c2', 'name + stage_11c2'),
    ('if week in FINALS and kind == 7:', 'if week in FINALS:'),
    ('if of_week == low:', 'if of_week != low:'),
    ('if day <= 0x16 else', 'if day < 0x16 else'),
    ('return name[:-1] if name.endswith(b\' \') else name', 'return name'),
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
