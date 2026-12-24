"""T678: the claims of runs/T678/check.py hold for the records, and each refuses a wrong rule."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t678_check', ROOT / 'runs/T678/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
BENCH = check.load('bench')
COMPUTER = check.load('computer')


def test_the_records_hold_the_claims():
    assert check.all_problems() == []


def test_charging_the_player_taken_off_is_refused():
    assert check.charge(BENCH, by='off')


def test_another_refusal_at_the_end_of_the_allowance_is_refused():
    assert check.run_out(BENCH, third='cannot-play')
    assert check.run_out(BENCH, taken_off='illegal')


def test_a_count_that_does_not_wrap_is_refused():
    assert check.wrap(BENCH, value=0)
    assert check.wrap(BENCH, shown=0)


def test_leaving_the_screen_without_a_keeper_is_refused():
    assert check.keeper_taken_off(BENCH, message='illegal')


def test_a_sent_off_starter_replaced_is_refused():
    assert check.unable(BENCH, messages={'starter-sent-off': []})


def test_a_kick_off_without_the_reduction_is_refused():
    assert check.kickoff(BENCH, per_unfit=0)
    assert check.kickoff(BENCH, window=3)
    assert check.kickoff(BENCH, rec_computer={'jobs': {'friendly': {'events': [{'kind': 'kickoff', 'D6E0': 9}, {'kind': 'kickoff', 'D6E0': 9}]}}})


def test_a_tenth_change_in_a_friendly_is_refused():
    assert check.friendly(BENCH, changes=10)


def test_a_computer_change_at_a_spent_count_is_refused():
    assert check.computer(COMPUTER, stops_at=1)
