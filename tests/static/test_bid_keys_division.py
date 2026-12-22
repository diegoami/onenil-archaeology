"""T624 (F619): the bid screen's key loop `01EF:0B1F` and the library's signed division `26C9:0A67` as machine code against the model."""
import importlib.util
import json
import resource
import sys
from pathlib import Path

import pytest
from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t624_check', ROOT / 'runs/T624/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def test_the_machine_code_equals_the_model():
    assert check.comparison_problems() == []


def test_every_instruction_of_both_routines_runs():
    check.comparison_problems()
    assert check.coverage_problems() == []


def test_an_instruction_not_run_is_found():
    cov = {'0B1F': {'instructions': 169, 'missing': ['0BF1']}, '0A67': {'instructions': 78, 'missing': []}}
    assert check.coverage_problems(cov) == ["0B1F: the cases do not execute ['0BF1']"]


def test_the_listing_holds():
    assert check.listing_problems() == []


def test_a_changed_listing_is_found():
    name, address, text = check.CITED[0]
    assert check.listing_problems(cited=[(name, address, text + ' x')])


def test_the_divisors_of_the_callers():
    assert check.caller_problems() == []


def test_a_zero_divisor_at_a_call_site_is_found():
    sites = check.divisor_sites()
    constant = next(k for k, v in sites.items() if v is not None)
    assert check.caller_problems({**sites, constant: 0}) == ['a constant divisor is not positive']


def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(check.RECORD.read_text())
    record['division'][0]['dividend'] += 1
    assert check.record_problems(record)


def mutated_model(old, new):
    """The model with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


MUTANTS = [     # each is a wrong reading of the routines
    ('7: 1000, 8: -1000', '7: -1000, 8: 1000'),            # Left raises the bid and Right lowers it
    ('9: 100000, 10: -100000, 11: 10000, 12: -10000', '9: 10000, 10: -10000, 11: 100000, 12: -100000'),
    ('TOP = 99999999', 'TOP = 100000000'),
    ('bid = max(0, min(s32(bid + STEPS[key] & MASK), TOP))', 'bid = min(s32(bid + STEPS[key] & MASK), TOP)'),
    ('key = word & 0xFF', 'key = word'),
    ('view = int(not view)', 'view = 1'),
    ('int(s32(bid) >= s32(price))', 'int(s32(bid) > s32(price))'),
    ('int(s32(bid) >= s32(price))', '0'),                  # the flag is set only by an accepted contract
    ('        if done:\n', '        if False:\n'),            # the screen ignores the flag the club's answer sets
    ('if not next(chairman):', 'if next(chairman) is not None:'),
    ('    if not b:\n        return (\'error\', 200)\n', '    if not b:\n        return (\'ok\', 0, 0)\n'),
    ('q = math.trunc(Fraction(a, b))', 'q = a // b'),
    ('if q == 2 ** 31 and cpu >= 2:', 'if q == 2 ** 31:'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new)) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found
