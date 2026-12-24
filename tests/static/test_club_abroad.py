"""T673 / F668: a human at a club abroad. The claims hold on the committed record, each wrong claim is refused, and
the record holds no name."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t673_check', ROOT / 'runs/T673/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = check.load()


def test_the_claims_hold():
    assert check.problems(RECORD) == []


def test_no_name_is_recorded_as_a_value():
    for run in RECORD['scenarios'].values():
        assert not {row[0] for row in run['changes']} & {'[DS:DCCC]', '[DS:DCD4]', '[DS:D7AA]'}
        assert not [row for row in run['changes'] if row[0] == 'best' and row[2] in (32, 38, 44)]
        for hidden in run['changes_in_names']:
            assert set(hidden) == {'block', 'offset', 'length', 'digest_of', 'before', 'after'}


def scenario(name, index, new):
    def change(c):
        row = list(c['scenarios'][name])
        row[index] = new
        c['scenarios'][name] = tuple(row)
    return change


WRONG_CLAIMS = {
    'a new game refuses a club abroad': scenario('newgame', 2, 9),
    'the job abroad is refused': scenario('job', 2, 9),
    'a youth at a home club is written': scenario('home-youth', 3, (9, 16)),
    'a youth abroad keeps the byte': scenario('newgame-youth', 3, (9, 9)),
    'the nationality survives a reload': lambda c: c.__setitem__('byte_after_reload', 16),
    'clubs abroad stand in places 17 to 80': lambda c: c.__setitem__('abroad_in_places_17_80', 16),
    'a club of 36h 3 takes the manager': lambda c: c.__setitem__('job_club', (30, 3)),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORD, claims)


def test_a_record_that_differs_is_refused():
    record = copy.deepcopy(RECORD)
    record['scenarios']['job-youth']['youth_reads'] = {}
    assert check.problems(record)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_1B55_09.asm', '5F59', 'je 0x5f7a'),))
    assert check.pin_problems()
