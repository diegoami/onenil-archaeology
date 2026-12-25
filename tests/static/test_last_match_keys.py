"""T680 (F675): a saved view to the end of a match, Mark and the list's keys in play, two human managers."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t680_check', ROOT / 'runs/T680/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def changed(*path, value):
    claims = copy.deepcopy(check.CLAIMS)
    at = claims
    for key in path[:-1]:
        at = at[key]
    at[path[-1]] = value
    return claims


def test_the_claims_hold_on_the_records():
    assert check.problems(RECORDS) == []


def test_wrong_claims_are_refused():
    for claims in (changed('view_draws', value=176135),
                   changed('view_image', value='f3aa2e4f'),
                   changed('draws', 'mark-twice', value=164012),
                   changed('first_difference', 'mark-once', value=0),
                   changed('first_difference', 'r-place5', value=None),
                   changed('mark_byte', 'mark-once', value=0),
                   changed('marked', 'mark-twice', value=[]),
                   changed('list', 'c-place5', value=[[5, [2594, 6, 5]]]),
                   changed('list', 'r-place5', value=[])):
        assert check.problems(RECORDS, claims)


def test_a_view_record_that_parts_from_view_0_is_refused():
    records = copy.deepcopy(RECORDS)
    records['view']['result']['goals'] = [2, 0]
    assert 'view 2 and view 0: result differs' in check.problems(records)


def test_a_changed_listing_line_is_refused(monkeypatch):
    name, address, _ = check.PINS[0]
    monkeypatch.setattr(check, 'PINS', ((name, address, 'nop'),))
    assert check.pin_problems() == [f'{name} {address}: not `nop`']
