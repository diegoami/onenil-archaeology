"""T551 (F546): the screen, key and file-write routines of 232A as machine code against the model."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t551_check', ROOT / 'runs/T551/check.py')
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
    ('value + delta - high + low - 1', 'value + delta - high + low'),
    ('if string:\n        w.df = 1', 'w.df = 1'),
    ('if key in (9, 0x0B):', 'if key in (9,):'),
    ('col - len(string) + 1', 'col - len(string)'),
    ('if members[key >> 3] >> (key & 7) & 1:', 'if members[key >> 3] >> (key & 7) & 1 or key == 1:'),
    ("line[:1] != b' '", 'True'),
    ('left = (80 - len(line)) // 2', 'left = (81 - len(line)) // 2'),
    ("colour = 0x82 if b'..' in line", "colour = 0x82 if b'...' in line"),
    ("== b'Y')", "== b'y')"),
    ('if count < 10:', 'if count < 9:'),
    ('elif answer != count and handle != 4:', 'elif answer != count:'),
    ('if count and handle:', 'if handle:'),
    ('range(4000)', 'range(3999)'),
    ('if not w.ds[0xA336] or w.word(w.ds, 0xF872) != 0x19:', 'if not w.ds[0xA336]:'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.probe_problems(model=mutated_model(old, new)) != []
