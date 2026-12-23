"""T603 (F598): the file routines of segment 232A as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t603_check', ROOT / 'runs/T603/check.py')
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
    ('if not error:', 'if error == 0xFF:'),
    ('if error != 0xFF:', 'if error != 0xFE:'),
    ('if stop & 0xFF:', 'if stop:'),
    ("w.env.take('06E5', 0) & 0xFF", "w.env.take('06E5', 0)"),
    ('open_10a4(w, name[:80], 0x3C00)', 'open_10a4(w, name[:80], 0x3D02)'),
    ('if w.word(0xDF02) != 0x98:\n            break', 'if w.word(0xDF02) != 0x99:\n            break'),
    ('open_10a4(w, name[:80], 0x3D02)\n    w.al', 'open_10a4(w, name[:80], 0x3D00)\n    w.al'),
    ('if size and handle:', 'if handle:'),
    ('min(ax, size) if ax else size', 'min(ax, size)'),
    ('if flags & 1:\n            w.put(0xDF02, ax)', 'if ax:\n            w.put(0xDF02, ax)'),
    ("w.env.record('close', 0x3E, handle)", "w.env.record('close', 0x3F, handle)"),
    ('(w.cs(0x1380) + name)', '(w.cs(0x1077) + name)'),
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
