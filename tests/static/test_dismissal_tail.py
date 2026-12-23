"""T634 (F629): the last step of a dismissal (01EF:2A85-2AAC) over every person id, the map of DS:DCB9..E0A1, the record."""
import copy
import importlib.util
import json
import resource
import sys
from pathlib import Path

import pytest

from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t634_test_check', ROOT / 'runs/T634/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

# every 7th id and the edges of the parts
SAMPLE = [case for case in check.cases_of() if case[0] % 7 == 0 or case[0] in (1, 2, 3, 130, 1000)]

MUTANTS = [
    ('READ_BASE = 0xDCB9', 'READ_BASE = 0xDCBA'),
    ('address = READ_BASE + person', 'address = READ_BASE + i'),                        # the manager's slot
    ('cell = word(ds, STAFF) + ds[address] * ENTRY', 'cell = word(ds, STAFF) + person * ENTRY'),      # the id itself
    ('(staff[cell] >> 1) + 1', '(staff[cell] >> 1)'),
    ('(staff[cell] >> 1) + 1', 'staff[cell] // 2'),
    ('RATING = 2', 'RATING = 0'),
    ('JOB_WORD = 3', 'JOB_WORD = 5'),
]


def mutated_model(old, new):
    source = (check.HERE / 'model.py').read_text()
    assert source.count(old) == 1, old
    module = type(sys)('mutant')
    exec(compile(source.replace(old, new), 'mutant', 'exec'), module.__dict__)
    return module


def test_the_machine_and_the_rule_agree():
    assert check.comparison_problems(cases=SAMPLE) == []


def test_the_listing_is_pinned():
    assert check.listing_problems() == []


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SAMPLE) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def test_the_map_covers_the_bytes_and_holds_the_listed_writers():
    assert check.map_problems() == []


@pytest.mark.parametrize('change', ['gap', 'writer', 'short'])
def test_a_wrong_map_is_found(change):
    parts = list(check.PARTS)
    at = next(k for k, p in enumerate(parts) if p[0] == 0xDD64)
    if change == 'gap':
        del parts[at]
    elif change == 'writer':
        parts[at] = parts[at][:4] + (parts[at][4][1:],)
    else:
        parts = parts[:-1]
    assert check.map_problems(parts) != []


def test_the_record():
    assert check.record_problems() == []


@pytest.mark.parametrize('change', ['runs', 'entry', 'rating', 'save'])
def test_a_wrong_record_is_found(change):
    record = copy.deepcopy(json.loads(check.RECORD.read_text()))
    if change == 'runs':
        record['machine']['outcomes_sha256'] = '0' * 64
    elif change == 'entry':
        record['shipped']['shipped_entry']['number'] += 1
    elif change == 'rating':
        record['shipped']['shipped_entry']['rating_after'] += 1
    else:
        record['saves'][0]['managers'][0]['person'] = 1
    assert check.record_problems(record) != []
