"""T700: the keys tried from more than one row and the two attendance records (runs/T700) are what the corrected findings say."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t700_check', ROOT / 'runs/T700/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def groups(place):
    return check.latest('keys')['screens'][place]['changes']


def test_home_and_page_up_go_to_the_first_configuration_row():
    assert [5, 7] in groups('configuration, the third row')
    assert [9, 11] in groups('configuration, the third row') and [10, 12] in groups('configuration, the third row')
    assert check.STAFF.outcomes('configuration, the third row') == check.latest('keys')['screens']['configuration, the third row']


def test_a_longer_first_attendance_keeps_its_head():
    record = check.latest('attendance')
    assert check.attendance_text(record, 'longer first') == '118,961'
    assert check.attendance_text(record, 'shorter first') == '118,532'


def test_the_attendances_draw_again():
    assert check.attendance_problems() == []
