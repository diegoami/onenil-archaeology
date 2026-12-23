"""T547 (F542): the stored-screen call, the key read, the printers, the number string and the selection bar as machine code against the model."""
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t547_check', ROOT / 'runs/T547/check.py')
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
    ('attribute = last >> 8', 'pass'),
    ('(at - width + 0xA0) & 0xFFFF', '(at - width + 0xA2) & 0xFFFF'),
    ('while token == 0xFF and budget >= 0:', 'if token == 0xFF and budget >= 0:'),
    ('160 * row + 2 * col - 162', '160 * row + 2 * col - 160'),
    ('col & 0xFF)', 'col)'),
    ('w.put(w.ds, 0xDD64, colour & 0xFF)', 'w.ds[0xDD64] = colour & 0xFF'),
    ('paint(w, at, 0x70, count)', 'paint(w, at, 0x07, count)'),
    ('value - (1 << 32) if value & 0x80000000 else value', 'value'),
    ('if w.ds[0xDE88] != 0xCD:', 'if w.word(w.ds, 0xDE88) != 0xCD:'),
    ('if w.word(w.ds, 0xF872) != 0xC8:', 'if w.ds[0xF872] != 0xC8:'),
    ('w.put(ds, 0xDE8C, 0)', 'pass'),
    ('w.put(ds, 0xDE8A, key)', 'pass'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.probe_problems(model=mutated_model(old, new)) != []
