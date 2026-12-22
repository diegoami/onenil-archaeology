"""T567 (F562): the current rating, the term, the store, the release and the clear run as machine code against the model."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t567_check', ROOT / 'runs/T567/check.py')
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
    ('if peak <= age <= peak + 3:', 'if peak <= age <= peak + 4:'),
    ('else (peak - age) >> 1', 'else peak - age'),
    ('min(15, years)', 'min(16, years)'),
    ('if age > peak + 2:', 'if age > peak + 3:'),
    ('elif age < 22:', 'elif age <= 22:'),
    ('elif age < 25:', 'elif age <= 25:'),
    ('elif age <= peak or age == peak + 1:', 'elif age <= peak:'),
    ('int(rating > 0xB4)', 'int(rating >= 0xB4)'),
    ('if top & 0xFF:', 'if top:'),
    ('w.p15[q + 0x0B] &= 0xFE', 'pass'),
    ('w.p8[pid * 8:pid * 8 + 8] = bytes(8)', 'w.p8[pid * 8:pid * 8 + 7] = bytes(7)'),
    ('list_offset + 2 * slot - 2', 'list_offset + 2 * slot'),
    ('    w.clubs[at:at + 2] = bytes(2)', '    pass'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.probe_problems(model=mutated_model(old, new)) != []
