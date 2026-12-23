"""T571 (F566): the text field and its helpers as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t571_check', ROOT / 'runs/T571/check.py')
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
    ('if first:', 'if False:'),
    ('== 0x20 else code)', '== 0x2E else code)'),
    ('or len(s) < self.pos)', 'or len(s) <= self.pos)'),
    ('max(1, self.pos - self.width + 1)', 'max(1, self.pos - self.width)'),
    ("b'\\xb1' * (self.width - len(s))", "b'\\xb0' * (self.width - len(s))"),
    ('self.pos = min(data[self.at] + 1, self.maxlen)', 'self.pos = data[self.at] + 1'),
    ('if data[self.at] == self.pos and', 'if data[self.at] >= self.pos and'),
    ('word = saved if (tick & 0xFFFF) // 3 & 1 else cursor', 'word = saved if tick // 3 & 1 else cursor'),
    ('(above < last, column + 1)', '(above <= last, column + 1)'),
    ('if value > 1:', 'if value > 0:'),
    ('top - 0x10000 if top & 0x8000 else top', 'top'),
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
