"""T595 (F590): a result's rating moves, the gate, a cup round's winner and the staff raise as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t595_check', ROOT / 'runs/T595/check.py')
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
    ('max(1, min(0xB0,', 'max(1, min(0xC0,'),
    ('for k in range(2):', 'for k in range(1):'),
    ('+ won + 2 * lost', '+ won + lost'),
    ('if w.ds[0xD6DD]:\n        raise_4a8f', 'if True:\n        raise_4a8f'),
    ('(-50, 0, 20, 40, 80, 150, 300)', '(-50, 0, 20, 40, 80, 150, 250)'),
    ('if score > 5000:', 'if score > 6000:'),
    ('return 0 if value < 24 else -1', 'return 0'),
    ('min(0x20, signed8(value & 0xFF))', 'min(0x1F, signed8(value & 0xFF))'),
    ('if slot >= 12 and', 'if slot >= 11 and'),
    ('value += small - w.random(spread)', 'value -= w.random(spread)'),
    ('room + 1 - w.random(50)', 'room - w.random(50)'),
    ('0x1086 + (3 <= w.byte', '0x1086 + (2 <= w.byte'),
    ('31 - w.byte(', '30 - w.byte('),
    ('for m in (1, 2):', 'for m in (1,):'),
    ('if result & 0x0F > result >> 4:', 'if result & 0x0F >= result >> 4:'),
    ('manager = 1 + (w.ds[0xDCBA] != winner)', 'manager = 1'),
    ('if kind & 0xFF == 8:', 'if kind == 8:'),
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
