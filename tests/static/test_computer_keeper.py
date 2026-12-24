"""T693: the computer's keeper going out (runs/T693). The records hold the finding's claims, and a changed claim or record is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t693_check', ROOT / 'runs/T693/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def test_the_records_hold_the_claims():
    assert check.problems() == []


def test_a_count_that_does_not_wrap_is_refused():
    wrong = {**check.EXPECTED, 'injury-no-keeper-count-0': ([check.OUTFIELD], 0, 0)}
    assert check.problems(expected=wrong)


def test_an_outfield_player_charged_to_the_keepers_slot_is_refused():
    wrong = {**check.EXPECTED, 'injury-no-keeper': ([check.OUTFIELD], 2, 1)}
    assert check.problems(expected=wrong)


def test_an_altered_record_is_refused():
    doc = copy.deepcopy(check.load('injury-keeper-on-bench'))
    next(e for e in doc['events'] if e['kind'] == 'returned')['after']['counts']['D6DE'] = [0, 0]
    assert check.problems(['injury-keeper-on-bench'], docs={'injury-keeper-on-bench': doc})
