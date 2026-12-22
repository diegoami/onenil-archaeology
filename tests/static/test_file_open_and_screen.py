"""T591 (F586): the file open and the screen set-up as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t591_check', ROOT / 'runs/T591/check.py')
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
    ('name = name[:80]', 'name = name[:79]'),
    ('w.store(0xDF08, name)', 'w.store(0xDF08, name[:12])'),
    ('if flags & 1:', 'if flags & 2:'),
    ("if w.word(0xDF02) != 0x98:", "if w.word(0xDF02) != 0x99:"),
    ('if code in (0, 1):', 'if code in (0,):'),
    ('if code == 2:', 'if code == 3:'),
    ('& 0xFF:\n            return', ':\n            return'),
    ('open_10a4(w, name, 0x3D02)', 'open_10a4(w, name, 0x3D00)'),
    ('w.al = int(not w.word(0xDF02))', 'w.al = int(bool(w.word(0xDF02)))'),
    ('if 0x0FA0 > avail:', 'if 0x0FA0 >= avail:'),
    ('bytes(0x0FA0))', 'bytes(0x0F00))'),
    ("data[3:0x43].hex()", "data[0:0x40].hex()"),
    ("0x1100, 0x1000, 0x100,", "0x1100, 0x1000, 0x80,"),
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
