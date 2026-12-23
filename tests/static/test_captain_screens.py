"""T645 (F640): the captain and set-piece-taker screens: what is printed and where, the keys and the timed delay, that no
stored screen's cell is written out, and that the checker refuses a changed record, listing byte or rule."""
import copy
import importlib.util
import json
import resource
import sys
import types
from pathlib import Path

import pytest

from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t645_check_under_test', ROOT / 'runs/T645/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
RECORD = CHECK.latest()
DUTIES = {'captain': 'CAPTAIN', 'corner': 'CORNER', 'penalty': 'PENALTY', 'free kick': 'FREE KICK', 'goal kick': 'GOAL KICK'}
_FRESH = []


def fresh():
    if not _FRESH:
        _FRESH.append(json.loads(json.dumps(CHECK.draw())))
    return _FRESH[0]


def of(state):
    return CHECK.captures(RECORD, state)


def cell(capture, row, column):
    return next((c for c in capture['cells'] if c[0] == row and c[1] == column), None)


def highlighted(capture):
    """The rows of the list in attribute 70h at column 62."""
    return [row for row in range(2, 13) if (cell(capture, row, 62) or [0, 0, 0, 0])[3] == 0x70]


def test_the_record_is_drawn_again():
    assert CHECK.differences(RECORD, fresh()) == []


def test_the_pinned_bytes_are_the_listings():
    assert CHECK.pin_problems() == []


def test_a_changed_listing_byte_is_seen(monkeypatch):
    real = CHECK.ORACLE.BASE.image

    def changed():
        code = dict(real())
        code[0x0AB9 * 16 + 0xB6BD + 5] ^= 1
        return code
    monkeypatch.setattr(CHECK.ORACLE.BASE, 'image', changed)
    assert CHECK.pin_problems() == ['the bytes of 0AB9:B6BD differ']


@pytest.mark.parametrize('name', DUTIES)
def test_each_duty_is_named_and_waits_180_ticks(name):
    shot, = of(f'{name}, no key')
    assert (shot['kind'], shot['ticks'], shot['ends']['returned']) == ('delay', 181, True)
    assert CHECK.printed_text(shot, 20)[61:74].strip() == DUTIES[name]
    assert CHECK.printed_text(shot, 25)[10:22].strip() == DUTIES[name]
    assert highlighted(shot) == [5]                      # the holder, place 4, on row 5
    assert shot['cursor']['DS:9A2A'] == (0 if name == 'captain' else 1)


def test_the_eleven_are_printed_in_order_and_no_reserve():
    shot, = of('corner, no key')
    assert [CHECK.printed_text(shot, row)[61:69] for row in range(2, 13)] == [f'PLAYER {chr(65 + k)}' for k in range(11)]
    assert 'PLAYER L' not in ''.join(CHECK.printed_text(shot, row) for row in range(1, 26))


def test_the_cursor_moves_wraps_and_jumps():
    assert [s['cursor']['selection'] for s in of('captain, up past the top, Return')] == [1, 11]
    assert [s['cursor']['selection'] for s in of('captain, down past the bottom')] == [11, 1]
    assert [s['cursor']['selection'] for s in of('captain, the top and the bottom keys')] == [4, 11, 1, 1, 11]
    assert [s['cursor']['selection'] for s in of('captain, the other arrows')] == [4, 3, 4, 5]
    assert [highlighted(s) for s in of('captain, down twice, Return')] == [[5], [6], [7]]


@pytest.mark.parametrize('state, place', [
    ('captain, down twice, Return', 6), ('captain, up past the top, Return', 11), ('captain, Esc after moving', 4),
    ('captain, the time runs out after moving', 4), ('captain, C', 7), ('captain, c', 7),
    ('captain, Return on an injured player', 4), ('captain, the holder injured', 9),
    ('captain, the holder a reserve', 9), ('penalty, the holder injured', 11), ('penalty, nobody holds it', 11)])
def test_what_the_screen_ends_with(state, place):
    assert of(state)[-1]['ends']['ax'] == place


def test_the_time_runs_out_with_the_cursor_elsewhere():
    last = of('captain, the time runs out after moving')[-1]
    assert (last['cursor']['selection'], last['key'], last['ticks']) == (6, None, 181)


def test_a_key_on_the_last_tick_starts_a_new_delay():
    assert [(s['key'], s['ticks']) for s in of('captain, a key on the last tick')] == [(6, 180), (6, 180), (None, 181)]


def test_ins_turns_the_panel_and_the_captain_box_is_on_the_details_page():
    pages = [s['cursor']['DS:9A2A'] for s in of('captain, INS twice, then Esc')]
    assert pages == [0, 1, 0]
    box = [0x1D38 in s['screens'].values() for s in of('captain, down twice, Return')]
    assert box == [True, False, False]


def test_space_shows_the_pitch_for_a_taker_and_an_arrow_there_moves():
    first, pitch, after = of('corner, Space, then down')
    assert pitch['kind'] == 'wait' and pitch['cells'] == [] and list(pitch['screens'].values()) == [0x4EDA]
    assert pitch['mask'][:24] == ['.' * 80] * 24
    assert (first['cursor']['selection'], after['cursor']['selection']) == (4, 5)
    for state in ('corner, Space, then Return', 'corner, Space, then Esc'):
        shots = of(state)
        assert len(shots) == 3 and shots[-1]['key'] is None and shots[-1]['cursor']['selection'] == 4
    assert [s['kind'] for s in of('captain, Space')] == ['delay', 'delay']


def test_the_print_question_stays_until_answered():
    shots = of('captain, the print-screen key')
    assert [(s['kind'], s['key']) for s in shots] == [('delay', 0xCD), ('wait', 6), ('wait', ord('N')), ('delay', 1)]
    for shot in shots[1:3]:
        assert 'Do you want to print out this screen? (Y/N)' in CHECK.printed_text(shot, 25)


@pytest.mark.parametrize('state, screens', [
    ('after the team screen, no captain yet', 1), ('after the team screen, the captain off the pitch', 1),
    ('after the team screen, the captain on the pitch', 0), ('before the team screen of a new match', 0),
    ('after the team screen, two managers', 2), ('after the team screen, auto select on', 0),
    ('captain, auto select on', 0), ('goal kick, auto select on', 0), ('penalty in play, auto select on', 0),
    *[(f'{duty} in play, the {who} side', int(who == "manager's")) for duty in ('corner', 'penalty', 'free kick', 'goal kick')
      for who in ("manager's", "computer's")]])
def test_when_a_screen_opens(state, screens):
    assert len([s for s in of(state) if s['capture'] is not None]) == screens


def test_no_stored_screen_cell_is_written_out():
    assert CHECK.leak_problems(RECORD) == []
    for stored in RECORD['stored_screens']:
        assert set(stored) == {'ds', 'length', 'bytes_sha256', 'cells', 'cells_sha256'}
        assert stored == CHECK.stored_screen(stored['ds'])
    for capture in RECORD['states']:
        for row, column, code, _ in capture.get('cells', ()):
            mark = capture['mask'][row - 1][column - 1]
            assert mark in 'PCA' and (code is None) == (mark == 'A')


def _a_printed_cell(record):
    record['states'][0]['cells'][0][2] += 1


def _an_attribute(record):
    record['states'][0]['cells'][0][3] ^= 1


def _a_tick(record):
    record['states'][0]['ticks'] = 180


def _an_ending(record):
    record['states'][0]['ends']['ax'] += 1


def _a_digest(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


def _a_dropped_capture(record):
    del record['states'][-1]


@pytest.mark.parametrize('change', [_a_printed_cell, _an_attribute, _a_tick, _an_ending, _a_digest, _a_dropped_capture])
def test_a_changed_record_is_refused(change):
    wrong = copy.deepcopy(RECORD)
    change(wrong)
    assert CHECK.differences(wrong, fresh())


def test_the_model_is_the_machine_codes():
    assert CHECK.comparison_problems() == []


MODEL_SOURCE = (ROOT / 'runs/T645/model.py').read_text()
WRONG = [
    ('WAIT = 10 ', 'WAIT = 9 '),
    ('return wait * UNIT + 1', 'return wait * UNIT'),
    ('return shots, answer\n        ticks', 'return shots, selection\n        ticks'),
    ('return shots, selection if selection in fit else answer', 'return shots, selection'),
    ('return shots, computer', 'return shots, answer'),
    ('return selection - 1 or ELEVEN', 'return max(selection - 1, 1)'),
    ('return selection % ELEVEN + 1', 'return min(selection + 1, ELEVEN)'),
    ('chosen = holder if holder in fit else computer', 'chosen = holder if holder else computer'),
    ('return 1, 0', 'return 0, 0'),
    ('panel = 0 if duty == CAPTAIN else 1', 'panel = 0'),
    ('elif key == SPACE and duty != CAPTAIN:', 'elif key == SPACE:'),
    ('            selection = move(selection, second)\n', '            pass\n'),
    ('while second not in NO:', 'while second is None:'),
    ('if human and playing and captain not in fit and not auto:', 'if human and captain not in fit and not auto:'),
    ('return bool(human) and not auto', 'return bool(human)'),
]


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t645_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new), 'wrong model', 'exec'), module.__dict__)
    CHECK.machine()                                      # the module-level machine exists before the cap
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        problems = CHECK.comparison_problems(module)
    except MemoryError:
        problems = ['the wrong rule ran out of memory']
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert problems
