"""T695: the status colour of `1B55:724A` and what its callers print in it (runs/T695). The records draw again from the listings; a changed rule or grid is refused."""
import copy
import importlib.util
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('t695_check', ROOT / 'runs/T695/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

SCREENS = ['06E8-3B6B', '0AB9-ADD0', '1B55-1FF1']


def altered(**names):
    model = types.SimpleNamespace(colour=check.MODEL.colour, places=check.MODEL.places, SITES=check.MODEL.SITES)
    model.__dict__.update(names)
    return model


def test_the_listings_hold_the_fourteen_calls_and_no_other():
    assert check.caller_problems() == []


def test_the_records_draw_again_and_hold_no_stored_screens_cell():
    assert check.record_problems(SCREENS) == []
    assert check.leak_problems(SCREENS) == []


def test_the_squad_list_of_f624_holds_the_rule():
    assert check.list_problems() == []


def test_a_wrong_precedence_is_refused():
    def duty_first(fitness, status, position_colour):
        return 4 if status & 2 else check.MODEL.colour(fitness, status, position_colour)

    assert check.comparison_problems(altered(colour=duty_first))


def test_a_wrong_place_is_not_what_the_screen_colours():
    drawn = check.spans(check.tinted('1B55:201E', 'duty'))
    assert drawn == sorted(check.MODEL.places('1B55:201E', 20, 0x03))
    assert drawn != [[3, 59, 59], [3, 61, 69]]


def test_a_changed_record_is_refused():
    record = check.FORM.latest('1B55-1FF1')
    wrong = copy.deepcopy(record)
    state = [s for s in wrong['states'] if s['name'] == 'duty'][0]
    state['cells'][0][3] = 3
    assert check.FORM.differences(wrong, check.draw('1B55-1FF1'))


def test_another_colour_for_the_duty_is_refused():
    patches = [(0x1B55 * 16 + 0x72C2, b'\x03')]           # `mov byte ptr [bp-1], 4`
    record = check.FORM.latest('1B55-1FF1')
    assert check.FORM.differences(record, check.draw('1B55-1FF1', None, patches))
