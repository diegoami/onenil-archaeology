"""T658: the claims of runs/T658/check.py hold for the records, and each refuses a wrong rule."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t658_check', ROOT / 'runs/T658/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
STADIUM = check.load('stadium')


def test_the_records_hold_the_claims():
    assert check.all_problems() == []


def test_a_wrong_price_or_length_of_work_is_refused():
    assert check.purchase(STADIUM, price=400000)
    assert check.purchase(STADIUM, weeks=30)
    assert check.purchase(STADIUM, units=2)


def test_a_look_that_wrote_a_byte_is_refused():
    assert check.nothing_written_without_work(STADIUM, written=1)


def test_a_wrong_countdown_is_refused():
    assert check.countdown(STADIUM, per_week=2)
    assert check.countdown(STADIUM, per_visit=0)
    assert check.countdown(STADIUM, built=4)


def test_another_point_of_divergence_is_refused():
    assert check.draws_against_control(STADIUM, equal_weeks=2)
    assert check.draws_against_control(STADIUM, equal_weeks=4)
