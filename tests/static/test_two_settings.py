"""T675: the claims of runs/T675/check.py hold for the records, and each refuses a wrong rule."""
import copy
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t675_check', ROOT / 'runs/T675/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
SETTINGS = check.load('settings')
WEEK = check.load('week12')


def test_the_records_hold_the_claims():
    assert check.all_problems() == []


def test_another_account_of_week_12_is_refused():
    assert check.week12(WEEK, seconds=5)
    assert check.week12(WEEK, notices=9)
    assert check.week12(WEEK, end=11)


def test_another_account_of_the_friendly_is_refused():
    assert check.friendlies(SETTINGS, asked_on=0)
    assert check.friendlies(SETTINGS, weeks_ahead=27)


def test_another_account_of_the_captain_screen_is_refused():
    assert check.auto_select(SETTINGS, screens_per_week=2)
    assert check.auto_select(SETTINGS, ticks=4)
    assert check.auto_select(SETTINGS, mode=2)


def test_another_byte_or_step_for_the_stray_key_is_refused():
    assert check.stray_key(SETTINGS, offset=24)
    assert check.stray_key(SETTINGS, step=2)


def test_a_value_in_a_name_is_refused():
    changed = copy.deepcopy(SETTINGS)
    changed['pairs']['autoselect-off / autoselect-off-picks'][0]['changes'].append(['[DS:DCCC]', 0, 1, 2, 3])
    assert check.no_names(changed)
