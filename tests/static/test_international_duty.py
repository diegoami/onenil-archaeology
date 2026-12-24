"""T679 / F674: international duty. The sites derived from the listing and the records bear the finding out, and each
wrong rule, site, value or record is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t679_check', ROOT / 'runs/T679/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
ROWS, SEEN = check.load()
SURVEY = check.SITES.survey()


def test_the_claims_hold():
    assert check.static_problems(SURVEY) == []
    assert check.problems(ROWS) == []
    assert SEEN == check.DIGESTS


WRONG_RULES = {
    'a call-up every fifth week': ('every', 5),
    'the rest block takes every club': ('rest_from_place', 1),
    'the rest block takes no club': ('rest_from_place', 177),
    'the rest block runs in cup weeks': ('rest_class', 5),
    'the duty ends without a match': ('clears_without_match', True),
    'the own list is cleared without a match': ('own_list_needs_match', False),
    'the call-up needs no clause bit': ('callable_bit', 3),
    'the duty is bit 3': ('duty_bit', 3),
}


@pytest.mark.parametrize('name', WRONG_RULES)
def test_a_wrong_rule_is_refused(name):
    key, wrong = WRONG_RULES[name]
    assert check.problems(ROWS, rules={**check.RULES, key: wrong})


def drop(key, site):
    def change(s):
        del s[key][site]
    return change


def put(key, site, value):
    def change(s):
        s[key][site] = value
    return change


WRONG_SITES = {
    'the squad screen does not read the byte': drop('reads', '0AB9:CA77'),
    'the rating step does not read the duty': put('reads', '1998:157C', ('1998:154E', 3)),
    'a season writer': put('bit_ops', '01EF:2CD1', ('01EF:2CD1', 'clear', 2)),
    'one clear fewer': drop('bit_ops', '1998:12DA'),
    'the release keeps the record': drop('whole', '1B55:61B5'),
    'a direct write': lambda s: s.__setitem__('writes_direct', [('1B55:4F89', '1B55:4F89')]),
}


@pytest.mark.parametrize('name', WRONG_SITES)
def test_a_wrong_list_of_sites_is_refused(name):
    survey = copy.deepcopy(SURVEY)
    WRONG_SITES[name](survey)
    assert check.static_problems(survey)


def test_a_cited_instruction_that_is_not_there_is_refused():
    assert check.static_problems(SURVEY, cited=[('seg_1998_03.asm', '185C  E8 5F FA        call 0x12bf')])


def week(rows, name, n=0):
    return check.weeks(rows[name])[n]


def no_clear(rows):
    week(rows, 'natural', 1)['events'] = []


def cleared_without_match(rows):
    week(rows, 'no-match', 1)['events'].append(['clear', 2, check.A, 3, 1, '1998:12DF', 1])


def called_in_week_19(rows):
    week(rows, 'natural', 1)['events'].append(['set', 2, 2596, 1, 3, '1B55:6DD0', 1])


def a_point_lost_on_duty(rows):
    call = next(c for c in week(rows, 'rating-duty', 1)['calls'] if c[0] == '154E' and c[1] == check.B)
    call[5] = call[4] - 1


def an_unlisted_reader(rows):
    rows['natural']['sites'].append(['read', '06E8:2BA1', 1])


def an_announcement(rows):
    week(rows, 'natural')['screens'].insert(3, ['space', '0' * 64])


def the_clause_ignored(rows):
    events = week(rows, 'clause-no')['events']
    events.append(['set', 2, check.B, 0, 2, '1B55:6DD0', 1])


@pytest.mark.parametrize('change', [no_clear, cleared_without_match, called_in_week_19, a_point_lost_on_duty,
                                    an_unlisted_reader, an_announcement, the_clause_ignored])
def test_a_wrong_record_is_refused(change):
    rows = copy.deepcopy(ROWS)
    change(rows)
    assert check.problems(rows)
