"""T607 (F602): five list and drawing routines of segment 06E8 as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t607_check', ROOT / 'runs/T607/check.py')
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
    ('for i in range(20):', 'for i in range(19):'),
    ('if not club:\n        return\n    w.cells', 'if club == 1:\n        return\n    w.cells'),
    ('6 if home == away else', '7 if home == away else'),
    ('(max(home, away) == home)', '(min(home, away) == home)'),
    ("if not second:", "if second == 1:"),
    ('line = bytes([w.byte(\'record\', 4)]) + w.cs(0x1E03)', 'line = bytes([w.byte(\'record\', 4)])'),
    ('w.r[\'clubs\'][at] + 1', 'w.r[\'clubs\'][at] + 2'),
    ('15 * pid + 4] = bytes(4)', '15 * pid + 2] = bytes(2)'),
    ('if get(-0x0E) == 1:', 'if get(-0x0E) == 0:'),
    ('if get(-2) >= 0x0E:', 'if get(-2) > 0x0E:'),
    ('status & 0x80 or status & 0x20', 'status & 0x80'),
    ('if status & 0x02:', 'if status & 0x04:'),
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
