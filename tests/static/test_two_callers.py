"""T696 (F691): a youth hired abroad before the scout's test and the buyer search."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t696_check', ROOT / 'runs/T696/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
DATA = check.load()


def changed(key, value):
    claims = copy.deepcopy(check.CLAIMS)
    claims[key] = value
    return claims


def test_the_claims_hold_on_the_record():
    assert check.problems(DATA) == []


def test_wrong_claims_are_refused():
    for claims in (changed('youth', [3700, 30, 16, 16]),
                   changed('seed_word', '0000'),
                   changed('session', {**check.CLAIMS['session'], 'domestic': 1}),
                   changed('session', {**check.CLAIMS['session'], 'returned': check.EIGHT}),
                   changed('reload', {**check.CLAIMS['reload'], 'byte': 16}),
                   changed('reload', {**check.CLAIMS['reload'], 'second_draw': [42, *check.EIGHT]})):
        assert check.problems(DATA, claims)


def test_a_changed_record_is_refused():
    data = copy.deepcopy(DATA)
    data['reload']['buyers_club_country_ax_draws'][127][2] = 0
    assert any('reload returned' in p for p in check.problems(data))
