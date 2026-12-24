"""T681: the league results and the fixture list as drawn (runs/T681). The records draw again from the listings, and a changed rule, record or key set is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t681_check', ROOT / 'runs/T681/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def refused(screen, state, patches):
    """The patched code's drawing differs from the record's captures of that state."""
    record = check.FORM.latest(screen)
    want = [s for s in record['states'] if s['name'] == state]
    got = check.draw(screen, [state], patches)['states']
    return [s['cells'] for s in got] != [s['cells'] for s in want]


def test_two_screens_draw_again_and_hold_no_stored_screens_cell():
    screens = ['results-week', 'results-no-round']
    assert check.record_problems(screens) == []
    assert check.leak_problems(screens) == []


def test_the_viewer_draws_what_the_running_season_draws():
    assert check.viewer_problems() == []
    states = copy.deepcopy(check.FORM.latest('viewer-fixtures')['states'])
    next(s for s in states if s['name'] == 'viewer')['cells'][0][2] ^= 1
    assert check.viewer_problems({'viewer-fixtures': states})


def test_another_tick_in_the_fixture_list_is_refused():
    assert not refused('fixtures', 'opened', [])
    assert refused('fixtures', 'opened', [(0x0006 * 16 + 0x02C9, b'*')])


def test_away_sides_listed_first_in_the_results_are_refused():
    assert refused('results-week', 'the week just played: Insert draws it again, any other key ends', [(0x01EF * 16 + 0x3EA0, b'\0')])


def test_another_set_of_keys_is_refused():
    assert check.key_problems(['results-week']) == []
    record = check.stored_latest('keys')['screens']['results-week']
    assert check.outcomes('results-week') != {**record, 'same': []}
