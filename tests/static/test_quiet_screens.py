"""T667: the claims of runs/T667/check.py hold for the records, and each refuses a wrong rule."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t667_check', ROOT / 'runs/T667/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
SCREENS = check.load('screens')
CONFIG = check.load('config')


def test_the_records_hold_the_claims():
    assert check.all_problems() == []


def test_a_writing_screen_called_quiet_is_refused():
    assert check.quiet_rows(SCREENS, rows=('fixture-list-watch',))


def test_a_wrong_order_table_account_is_refused():
    assert check.order_table(SCREENS, size=32)
    assert check.order_table(SCREENS, rows=())


def test_wrong_byte_counts_for_the_acting_keys_are_refused():
    assert check.acting_keys(SCREENS, seed_bytes=0)
    assert check.acting_keys(SCREENS, marks=1)


def test_a_viewer_that_writes_another_file_or_loads_nothing_is_refused():
    assert check.seasonal_history(SCREENS, written='SAVE1.96')
    assert check.seasonal_history(SCREENS, loaded='DS:DCBA')


def test_settings_at_other_bytes_are_refused():
    assert check.toggles(CONFIG, first=0xF3)


def test_another_week_effect_is_refused():
    assert check.weeks_of_settings(CONFIG, weeks=9)
    assert check.weeks_of_settings(CONFIG, counter_per_week=0)
    assert check.friendlies_long(CONFIG, weeks=12)
