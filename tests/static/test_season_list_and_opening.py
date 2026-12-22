"""T599 (F594): the season list and the opening question as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t599_check', ROOT / 'runs/T599/check.py')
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
    ('< 0x28:', '<= 0x28:'),
    ('w.word(0x0EAC) - 1) & 0xFFFF', 'w.word(0x0EAC)) & 0xFFFF'),
    ("(b'0' + short)[-2:]", 'short'),
    ('str((year - 1) & 0xFFFF)', 'str(year - 1)'),
    ('if count == 1:', 'if count == 2:'),
    ('if not count:', 'if count > 40:'),
    ('range(top, top + 9), 0x0F', 'range(top, top + 8), 0x0F'),
    ('if w.byte(0xDE88) == 2:', 'if w.byte(0xDE88) != 2:'),
    ("w.call(0x232A, 0x06E5, w.cs(0x0C99)) & 0xFF", "w.call(0x232A, 0x06E5, w.cs(0x0C99))"),
    ('w.call(0x1B55, 0x0730, 0)', 'w.call(0x1B55, 0x0730, 1)'),
    ('w.call(0x1B55, 0x0C3A, 1, 0)', 'w.call(0x1B55, 0x0C3A, 1, 1)'),
    ('if not load:\n        w.call(0x1B55, 0x0BA1)', 'if load:\n        w.call(0x1B55, 0x0BA1)'),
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
