"""T513 (F508): the new game's squad builder `1B55:6284` and `56E7` run as machine code against the model."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t513_check', ROOT / 'runs/T513/check.py')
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
    ('0x7ABD', '0x7ABF'),
    ('range(1, 0xB1)', 'range(1, 0xB0)'),
    ('20 * (club - 1) + k', '20 * club + k'),
    ('index = k if k < 14', 'index = k if k < 13'),
    ('w.put(w.seed, 0, pid)\n        w.p8[p] = club & 0xFF', 'w.p8[p] = club & 0xFF'),
    ('- r2 + r1', '+ r2 - r1'),
    ('w.p8[p + 2] + 6 < w.p8[p + 1]', 'w.p8[p + 2] + 6 <= w.p8[p + 1]'),
    ('if peak <= age <= peak + 3:', 'if peak <= age <= peak + 2:'),
    ('years = (peak - age) >> 1', 'years = peak - age'),
    ('elif age <= peak or age == peak + 1:', 'elif age <= peak:'),
    ('if w.random(w.clubs[rec + 0x32]) == 1:', 'if w.random(w.clubs[rec + 0x32]) == 2:'),
    ('w.random(57)', 'w.random(56)'),
    ('if potential < 4:', 'if potential <= 4:'),
    ('w.p8[p + 1] > w.p8[p + 2] + 4', 'w.p8[p + 1] >= w.p8[p + 2] + 4'),
    ('total + more - less', 'total + less - more'),
    ('less = w.random(share // 2)', 'less = w.random(share // 4)'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.probe_problems(model=mutated_model(old, new)) != []
