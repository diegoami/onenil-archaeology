"""T490 (F485): the current-directory routine and the DOS wrapper under it run as machine code against the model."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t490_check', ROOT / 'runs/T490/check.py')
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


MUTANTS = [     # each is a wrong reading of the two routines
    ("number = drive & 0xFF", "number = drive"),
    ("(current + 1) & 0xFF", "current & 0xFF"),
    ("bytes([(0x40 + number) & 0xFF])", "bytes([(0x41 + number) & 0xFF])"),
    (".split(b'\\0')[0]", ""),
    ("whole[:maxlen or len(whole)]", "whole[:maxlen]"),
    ("drive_directory(path, current, 0, 0x44)", "drive_directory(path, current, 0, 0x43)"),
    ("text[-1:] != b'\\\\'", "True"),
    ("(text + b'\\\\')[:0x44]", "text + b'\\\\'"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.probe_problems(model=mutated_model(old, new)) != []
