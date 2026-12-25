"""T699: the three words outside the save and the weeks played with them (runs/T699). The listing and the records hold; a changed one is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t699_check', ROOT / 'runs/T699/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

RECORDS, CONTROL = check.records()


def changed(edit):
    records = copy.deepcopy(RECORDS)
    edit(records)
    return check.record_problems(records, CONTROL)


def test_the_listing_the_save_map_and_the_records_hold():
    assert check.cited_problems() == []
    assert check.saved_problems() == []
    assert check.record_problems(RECORDS, CONTROL) == []


def test_a_wrong_instruction_and_a_saved_word_are_refused():
    assert check.cited_problems([('0AB9', 'EAC1', 'A344D2')])
    assert check.saved_problems((0xD936,))


def test_a_week_31_that_differs_is_refused():
    assert changed(lambda r: r['week31-carried'].update(draws=593)) == ['week 31 is not the same with the words set']


def test_a_week_2_unlike_the_carried_one_is_refused():
    assert changed(lambda r: r['load']['weeks'][0].update(image_sha256='0' * 64)) == ["the loaded week 2 is not T478's"]


def test_an_old_word_at_the_read_is_refused():
    def edit(r):
        next(e for e in r['load']['events'] if e['at'] == '01EF:021C')['D144'] = 2590
    assert changed(edit) == ['D144 or D146 is not 0 at the clearing or at a read']
