"""T684: the statistics and the player and team histories as drawn (runs/T684). The records draw again from the listings, and a changed rule or key set is refused."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t684_check', ROOT / 'runs/T684/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


def refused(screen, state, patches):
    """The patched code's drawing differs from the record's captures of that state."""
    want = [s['cells'] for s in check.FORM.latest(screen)['states'] if s['name'] == state]
    return [s['cells'] for s in check.draw(screen, [state], patches)['states']] != want


def test_the_records_draw_again_and_hold_no_stored_screens_cell():
    screens = list(check.STATES.SCREENS)
    assert check.record_problems(screens) == []
    assert check.leak_problems(screens) == []


def test_another_first_week_for_the_statistics_is_refused():
    assert not refused('statistics-locked', 'before league match 4', [])
    assert refused('statistics-locked', 'before league match 4', [(0x01EF * 16 + 0x1D8B, b'\x08')])


def test_another_lowest_age_in_the_history_is_refused():
    assert not refused('history', 'ages 14 and 15', [])
    assert refused('history', 'ages 14 and 15', [(0x0006 * 16 + 0x0CBC, b'\x0f')])


def test_escape_on_the_team_page_ends_the_list_too():
    routine, words, near, _ = check.STATES.SCREENS['history']
    ds, regions = check.STATES.world(check.ORACLE, week=50, entries=9)
    machine = check.ORACLE.Machine()
    result = machine.run(routine, words, ds, regions, [check.STATES.RETURN, check.STATES.ESC, check.STATES.ESC], near=near)
    assert result['returned'] and len(result['shots']) == 2 and len(machine.keys) == 1
