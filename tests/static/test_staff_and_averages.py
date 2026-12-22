"""T537 (F532): ten routines of segment 1B55 as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t537_check', ROOT / 'runs/T537/check.py')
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
    ("max(w.byte('staff', 4 * entry + 3), 1)", "max(w.byte('staff', 4 * entry + 3), 2)"),
    ("min(w.byte('staff', 4 * entry + 2), 0xB0)", "min(w.byte('staff', 4 * entry + 2), 0xC0)"),
    ('w.ds[0xDCD8] == 9', 'w.ds[0xDCD8] == 8'),
    ('(rating - 1) / 8', '(rating - 1) / 16'),
    ('12 * signed8(role) + step', '11 * signed8(role) + step'),
    ("column - (w.byte('people', at) + 1)", "column - w.byte('people', at)"),
    ('row = 4 + 4 * k', 'row = 4 + 3 * k'),
    ('row + 1, 0x35)', 'row + 2, 0x35)'),
    ("min(signed8(w.byte('p15', row + 6)), 32)", "min(signed8(w.byte('p15', row + 6)), 33)"),
    ('// 11 for t', '// 10 for t'),
    ('averages[0] = max(averages[0], 1)', 'averages[0] = max(averages[0], 0)'),
    ('if age < 18:', 'if age < 17:'),
    ('return w.ds[0xD9E5 + club] * 1000', 'return w.ds[0xD9E5 + club] * 100'),
    ('w.ds[0xD935 + club] // 18', 'w.ds[0xD935 + club] // 16'),
    ('if not (always or human or club in', 'if not (human or club in'),
    ('money_101e(w, 2 * chairman_35f5(w, club)', 'money_101e(w, chairman_35f5(w, club)'),
    ('values[:1] + [v >> 2 for v in values[1:]]', '[v >> 2 for v in values]'),
    ("w.byte('p8', 8 * pid + 1) > 0x11", "w.byte('p8', 8 * pid + 1) > 0x10"),
    ('on = tactics >> (i - 1) & 1', 'on = tactics >> (8 - i) & 1'),
    ('return chairman_half(w, club) * 2500', 'return chairman_half(w, club) * 5000'),
    (') * 800 & 0xFFFFFFFF', ') * 400 & 0xFFFFFFFF'),
    ('(0xC1 - club_byte(w, club, 0x33) - taken)', '(0xC1 - taken)'),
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
