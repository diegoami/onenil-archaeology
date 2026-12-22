"""T579 (F574): the weekly finance and its steps as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t579_check', ROOT / 'runs/T579/check.py')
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
    ("int(signed32(total) / 5) & MASK", "int(signed32(total) / 4) & MASK"),
    ('kind not in (1, 2, 9)', 'kind not in (1, 2)'),
    ('if result & 0x0F > result >> 4:', 'if result & 0x0F >= result >> 4:'),
    ('return played != 0 and not 1 <= kind <= 2', 'return played != 0'),
    ("if w.byte('game', 0) % 6:", "if w.byte('game', 0) % 4:"),
    ('if kind != 0 or w.chance(w.ds[(0x2E8', 'if w.chance(w.ds[(0x2E8'),
    ('* 1000 // 4)', '* 1000 // 2)'),
    ('if place > 3:', 'if place >= 3:'),
    ('int(value / 120) - 7000', 'int(value / 100) - 7000'),
    ('max(value, 500)', 'max(value, 0)'),
    ('if funds > 0x05E69EC0:', 'if funds > 0x05F5E100:'),
    ('if funds >= -660 else', 'if funds >= 0 else'),
    ("((0x1E, 0x1A), (0x26, 0x22)", "((0x1E, 0x1A), (0x26, 0x2A)"),
    ("if w.byte('game', 0) == 0x3A:", "if w.byte('game', 0) == 0x39:"),
    ("w.calls.append(['38EF', w.byte('game', 4)])", "pass"),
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
