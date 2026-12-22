"""T583 (F578): the save, load and start routines as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t583_check', ROOT / 'runs/T583/check.py')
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
    ('str(year % 100)', 'str(year % 1000)'),
    ("text = b'0' + text", "text = text + b'0'"),
    ("stem if dot else b''", 'stem'),
    ('< 0x28:', '<= 0x28:'),
    ('(frame + count - 0x6B) & 0xFFFF), 1)', '(frame + count - 0x6A) & 0xFFFF), 1)'),
    ('w.word(0x0EAC) - 1)', 'w.word(0x0EAC))'),
    ('elif w.byte(frame - 2, SS_SEG):', 'else:'),
    ('(0xD7BA, 0x7A88, True), (0xD7BE, 0xE5BF, True)', '(0xD7BE, 0xE5BF, True), (0xD7BA, 0x7A88, True)'),
    ('if w.byte(0x0EC4) and read:', 'if w.byte(0x0EC4):'),
    ('w.text(0xD6EC) + w.text(0xD731), 0x50', 'w.text(0xD731) + w.text(0xD6EC), 0x50'),
    ('if count == 0:', 'if count == 0xFFFF:'),
    ('if count == 1:', 'if count <= 2:'),
    ('if code == 2:', 'if code == 3:'),
    ('if w.byte(0xDE8A) == 1:', 'if w.byte(0xDE8A) == 2:'),
    ('elif read:', 'elif not read:'),
    ('w.put(0xDF02, 0x00FF, size=2)', 'w.put(0xDF02, 0x0100, size=2)'),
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
