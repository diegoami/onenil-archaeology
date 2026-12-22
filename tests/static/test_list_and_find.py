"""T563 (F558): the list, message-line, string and file-search routines as machine code against the model."""
import importlib.util
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t563_check', ROOT / 'runs/T563/check.py')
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
    ('if index < count:', 'if index <= count:'),
    ('set_(cursor + 1, top) if cursor != page', 'set_(cursor + 1, top) if cursor < page'),
    ('if (page + 1) & 0xFFFF <= top else', 'if page & 0xFFFF <= top else'),
    ('set_(min(count, page), top)', 'set_(page, top)'),
    ('max(1, count - page + 1)', 'max(1, count - page)'),
    ('value = moved if moved <= signed(high) else', 'value = moved if moved < signed(high) else'),
    ('line = string[:width].ljust(width, b\' \')', 'line = string.ljust(width, b\' \')'),
    ('(room >> 1)', '((room + 1) >> 1)'),
    ('<= 0x19:', '< 0x19:'),
    ("b'ERROR: ' + message", "b'ERROR:' + message"),
    ('if answer and answer < count:', 'if answer < count:'),
    ('dta_at + 0x1E) & 0xFFFF', 'dta_at + 0x1F) & 0xFFFF'),
    ('taken = 0 if index > length else', 'taken = 0 if index >= length else'),
    ('if at < 0 or at >= dx & 0xFF:', 'if at < 0 or at > dx & 0xFF:'),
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
