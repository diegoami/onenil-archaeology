"""T555 (F550): the panel call, the tactics screen, the staff order, the bid gates and the two league screens as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t555_check', ROOT / 'runs/T555/check.py')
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
    ("'478C' if w.ds[0x9A2A] else '8D6F'", "'8D6F' if w.ds[0x9A2A] else '478C'"),
    ('rec + 0x39', 'rec + 0x3A'),
    ('if w.ds[0x0D91] and w.ds[0x0BEE] == 8:', 'if w.ds[0x0BEE] == 8:'),
    ('if human(w, club):\n        return\n', 'if False:\n        return\n'),
    ('<= staff[(s0 + 4 * first + 2) & 0xFFFF]:', '< staff[(s0 + 4 * first + 2) & 0xFFFF]:'),
    ('if free_slot(squad, rec) or free_slot', 'if free_slot(squad, rec) and free_slot'),
    ('> 0x11 and', '> 0x12 and'),
    ('below + 22', 'below + 21'),
    ('return int(buf[(rec + 0x32) & 0xFFFF] < size)', 'return int(buf[(rec + 0x32) & 0xFFFF] <= size)'),
    ('if w.ds[0xDE88] == 1 or (flag & 0xFF and w.ds[0xDE88] != 0x0D):', 'if w.ds[0xDE88] == 1:'),
    ("if w.ds[0xDE88] != 0x0D and not flag & 0xFF:", 'if not flag & 0xFF:'),
    ('if key in (2, 0x0C):', 'if key == 2:'),
    ("0x6C6C if flag & 0xFF else 0x4EDA", "0x4EDA if flag & 0xFF else 0x6C6C"),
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
