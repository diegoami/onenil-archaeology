"""T587 (F582): the contract dialog as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t587_check', ROOT / 'runs/T587/check.py')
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
    ('return w.table(v) * 100', 'return w.table(v) * 10'),
    ('int(w.byte(\'p8\', 8 * pid + 1) < 0x12)', 'int(w.byte(\'p8\', 8 * pid + 1) < 0x11)'),
    ('else w.random(4)', 'else w.random(3)'),
    ('if weeks > 10 else skill', 'if weeks >= 10 else skill'),
    ('max(4, min(255, skill + a - b))', 'max(4, min(255, skill - a + b))'),
    ('if weeks >= 0x3A and', 'if weeks > 0x3A and'),
    ("local['rounds'] = w.random(3) + 2", "local['rounds'] = w.random(3) + 1"),
    ('if key == 0x0D:', 'if key == 0x0C:'),
    ("if local['field'] == 1:\n                    return", "if local['field'] == 2:\n                    return"),
    ('swap = {5: 6, 6: 5}', 'swap = {5: 5, 6: 6}'),
    ('min(max(fee, 0), 1000000)', 'min(fee, 1000000)'),
    ('int(offer < want)', 'int(offer <= want)'),
    ("> 0xB4 and not w.local['flag']", "> 0xB4 and w.local['flag']"),
    ("-overdraft - 20000", "-overdraft + 20000"),
    ("sign_6507(w, pid, local['length'] * 58", "sign_6507(w, pid, local['length'] * 52"),
    ("w.long('money', at) + local['fee']", "w.long('money', at) + local['wage']"),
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
