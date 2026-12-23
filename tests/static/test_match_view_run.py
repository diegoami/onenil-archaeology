"""T646 (F641): the screens of a watched match against F638's model: what the records show, that a wrong record and a
wrong order are each refused, and that no stored screen's cell is written out."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

from mutant_cap import mutant_cap  # noqa: F401 (the mutation tests' cap; no model is mutated here)

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t646_check_under_test', ROOT / 'runs/T646/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
REPLAY = CHECK.REPLAY
SUMMARY, WINDOWS = CHECK.latest()
MODEL = REPLAY.Model(CHECK.DATA, CHECK.CELLS)
PRODUCT = REPLAY.Model(CHECK.DATA, CHECK.CELLS, speed=REPLAY.speed_product)


def kick_off():
    return copy.deepcopy(WINDOWS['kick-off'])


def first(window, routine, test=lambda c: True):
    return next(c for c in window['calls'] if c['f'] == routine and test(c))


def test_the_records_agree_with_the_check():
    assert CHECK.problems(SUMMARY, WINDOWS) == []


def test_the_kick_off_is_the_original_s_screen_cell_for_cell():
    window = WINDOWS['kick-off']
    assert CHECK.replay(window, MODEL) == []
    assert CHECK.turns(window)[0] == []
    assert CHECK.turns(window)[1]['whole_ticks'] >= 2


def test_with_the_speed_of_0b3f_nothing_differs():
    """F638 §6.3's speed is a quotient; the original multiplies. With the product no window differs."""
    assert any(CHECK.replay(w, MODEL) for w in WINDOWS.values())
    assert [(name, d) for name, w in WINDOWS.items() for d in CHECK.replay(w, PRODUCT)] == []


def test_the_card_and_its_putting_away():
    window = copy.deepcopy(WINDOWS['card yellow'])
    assert CHECK.replay(window, MODEL) == []
    assert [c['m']['shape'] for c in window['calls'] if c['f'] == '09A3'] == [[0xFE, 0x0E]]
    first(window, '09A3')['m']['shape'] = [0xFE, 0x0C]                   # a red card where the yellow one was drawn
    assert CHECK.replay(window, MODEL)


@pytest.mark.parametrize('key', ['rows', 'screens'])
def test_a_stopped_run_that_left_the_recorded_week_is_refused(key):
    run = copy.deepcopy(SUMMARY['card_runs'][0])
    assert CHECK.prefix_problems(run) == []
    run[key].pop(1)
    assert CHECK.prefix_problems(run)


def test_the_two_speeds():
    ball = {'vx': 0, 'vy': -1, 't': 29}
    assert REPLAY.speed_f638(ball) == 0 and REPLAY.speed_product(ball) == 29
    assert REPLAY.speed_product({'vx': -300, 'vy': 300, 't': 200}) == 600 * 200 % 65536


def change_a_character(window):
    call = first(window, '6E28', lambda c: c['diff'] and len(c['diff'][-1]) == 3)
    call['diff'][-1][1] ^= 1


def change_an_attribute(window):
    call = first(window, '0F94', lambda c: c['diff'])
    call['diff'][0][2] ^= 0x10


def drop_a_changed_cell(window):
    first(window, '6E28', lambda c: c['diff'])['diff'].pop()


def move_a_player(window):
    call = first(window, '6E28', lambda c: c['diff'])
    call['m']['player']['position'][1] += 1


def change_the_memory_left(window):
    first(window, '0A16')['after']['ball_previous'][0] += 1


def change_the_background(window):
    cell = next(e for e in first(window, 'DA41')['background'] if len(e) == 3)
    cell[1] ^= 1


def change_the_screen_between_calls(window):
    first(window, '6E28', lambda c: c['tick'] == 2)['between'] = [[900, 65, 7]]


def change_an_official(window):
    first(window, '033E')['after']['glyphs'][0][0] ^= 1


def change_a_linesman(window):
    first(window, '760C')['after']['columns'][0] += 1


@pytest.mark.parametrize('wrong', [change_a_character, change_an_attribute, drop_a_changed_cell, move_a_player,
                                   change_the_memory_left, change_the_background, change_the_screen_between_calls,
                                   change_an_official, change_a_linesman])
def test_a_wrong_record_is_refused(wrong):
    window = kick_off()
    wrong(window)
    assert CHECK.replay(window, MODEL)


def index_of(window, routine, tick=2, which=0):
    return [i for i, c in enumerate(window['calls']) if c['f'] == routine and c['tick'] == tick][which]


def swap(window, i, j):
    window['calls'][i], window['calls'][j] = window['calls'][j], window['calls'][i]


@pytest.mark.parametrize('one, other', [(('0A16', 0), ('78B7', 0)), (('6E28', 0), ('0A16', 0)),
                                        (('087B', 0), ('087B', 2)), (('087B', 2), ('6E28', 3))])
def test_a_wrong_order_is_refused(one, other):
    window = kick_off()
    swap(window, index_of(window, one[0], which=one[1]), index_of(window, other[0], which=other[1]))
    assert CHECK.turns(window)[0]


def test_a_missing_turn_is_refused():
    window = kick_off()
    del window['calls'][index_of(window, '78B7')]
    assert CHECK.turns(window)[0]


@pytest.mark.parametrize('key, value', [('draws', 176133), ('image_sha256', '0' * 64)])
def test_another_week_is_refused(key, value):
    assert CHECK.problems(dict(SUMMARY, **{key: value}), WINDOWS)


def test_a_missing_window_is_refused():
    assert CHECK.problems(SUMMARY, {k: v for k, v in WINDOWS.items() if k != 'kick-off'})


def test_no_stored_screen_cell_is_written_out():
    assert [e for w in WINDOWS.values() for e in CHECK.stored_cells_written_out(w)] == []
    window = kick_off()
    cell, pairs = next((c, p) for c, p in sorted(CHECK.STORED.items()) if any(code not in (0, 32) for code, _ in p))
    window['screen'].append([cell, *next(p for p in pairs if p[0] not in (0, 32))])
    assert CHECK.stored_cells_written_out(window)
