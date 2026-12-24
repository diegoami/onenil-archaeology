"""T689: the manager's own list (runs/T689): the records draw again, the bytes written are theirs, and `Return` does not turn the list."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t689_check', ROOT / 'runs/T689/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)
S = check.STATES


def test_the_records_draw_again_and_hold_no_stored_screens_cell():
    screens = list(S.SCREENS)
    assert check.record_problems(screens) == []
    assert check.leak_problems(screens) == []


def test_the_bytes_written_are_the_records():
    assert check.writes_problems() == []


def test_return_does_not_turn_the_list_and_codes_7_and_8_do():
    states = check.FORM.latest('turning')['states']
    def names(name, at):
        cells = [s for s in states if s['name'] == name][at]['cells']
        return ''.join(chr(c) for r, col, c, a in cells if r in (2, 3) and col > 57 and c)
    start = len(S.ON['youth'][1])
    assert 'YOUTH' in names('Return picks a row, a second Return swaps', start + 1)        # after one Return: still the own list
    assert 'YOUTH' in names('codes 7 and 8 turn between the lists', start)
    assert 'PLAYER' in names('codes 7 and 8 turn between the lists', start + 1)
    assert 'YOUTH' in names('codes 7 and 8 turn between the lists', start + 2)
