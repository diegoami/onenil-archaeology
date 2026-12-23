"""T651 (F646): the new game's screens (season list, players, club browser, nationality list): what is printed and where,
every key, that no stored screen's cell is written out, and that the checker refuses a changed record, listing byte or
rule."""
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
spec = importlib.util.spec_from_file_location('t651_check_under_test', ROOT / 'runs/T651/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
RECORD = CHECK.latest()
_FRESH = []


def fresh():
    if not _FRESH:
        _FRESH.append(json.loads(json.dumps(CHECK.draw())))
    return _FRESH[0]


def of(screen, name):
    return CHECK.captures(RECORD, screen, name)


def waits(screen, name):
    """The captures at a wait for a key (not the screen of the search for the files)."""
    return [c for c in of(screen, name) if c['kind'] == 'wait']


def state(screen, name):
    return CHECK.state_of(RECORD, screen, name)


def cell(capture, row, column):
    return next((c for c in capture['cells'] if c[0] == row and c[1] == column), None)


def barred(capture, column):
    """The rows whose cell at `column` is printed in attribute 70h."""
    return [c[0] for c in capture['cells'] if c[1] == column and c[3] == 0x70]


def stored(capture):
    return set(capture['screens'].values())


def test_the_record_is_drawn_again():
    assert CHECK.differences(RECORD, fresh()) == []


def test_the_pinned_bytes_are_the_listings():
    assert CHECK.pin_problems() == []


def test_a_changed_listing_byte_is_seen(monkeypatch):
    real = CHECK.ORACLE.image

    def changed():
        code = dict(real())
        code[0x0006 * 16 + 0x07A1 + 5] ^= 1
        return code
    monkeypatch.setattr(CHECK.ORACLE, 'image', changed)
    assert CHECK.pin_problems() == ['the bytes of 0006:07A1 differ']


def test_the_search_is_shown_before_the_list():
    search, listed = of('season', 'opens')
    assert search['kind'] == 'find' and 'Finding data files...' in CHECK.printed_text(search, 25)
    assert {cell(search, 25, column)[3] for column in range(1, 81)} == {0x82}
    assert [CHECK.printed_text(listed, row)[27:44].rstrip() for row in range(15, 20)] == [
        'ENGLAND  1993/94', 'ENGLAND  1994/95', 'ITALY    1993/94', 'SCOTLAND 1993/94', '']
    assert barred(listed, 27) == [15] and stored(listed) == {0x6AE8, 0x8238}


def test_twelve_files_scroll_and_the_page_keys():
    assert [c['cursor'] for c in waits('season', 'twelve files, down past the ninth')][-5:] == [
        [9, 1], [9, 2], [9, 3], [9, 4], [9, 4]]
    assert [c['cursor'] for c in waits('season', 'twelve files, the page keys')] == [
        [1, 1], [1, 4], [9, 4], [8, 4], [8, 1], [1, 1], [9, 4], [1, 1], [2, 1], [2, 4], [2, 1]]


def test_escape_does_nothing_on_the_season_list():
    shots = waits('season', 'keys that change nothing')
    assert shots[0]['key'] == 1 and {tuple(c['cursor']) for c in shots} == {(1, 1)}
    assert len({c['grid'] for c in shots}) == 1


@pytest.mark.parametrize('name, ons', [('one file, no list', ['players']), ('no file', ['message'])])
def test_one_file_and_no_file(name, ons):
    assert [c['on'] for c in waits('season', name)] == ons
    assert state('season', 'no file')['ended'] == 'halt'
    assert 'Cannot find any data files : hit any key' in CHECK.printed_text(of('season', 'no file')[-1], 25)


def test_the_players_box_opens_on_one_and_the_arrows_flip_it():
    shots = of('players', 'every arrow')
    assert [c['cursor'] for c in shots] == [1, 2, 1, 2, 1, 2, 1, 2, 1]
    assert [CHECK.printed_text(c, 24)[35:38] for c in shots[:2]] == ['ONE', 'TWO']
    assert [c[1] for c in shots[0]['cells'] if c[0] == 21 and c[3] == 0x70] == list(range(33, 40))
    assert [c[1] for c in shots[1]['cells'] if c[0] == 21 and c[3] == 0x70] == list(range(41, 48))
    assert stored(shots[0]) == {0x6AE8, 0x7B96}
    assert [c['cursor'] for c in of('players', 'home, end, the page keys')] == [1, 2, 1, 2, 1]


@pytest.mark.parametrize('screen', ['players', 'browser'])
def test_escape_ends_the_program(screen):
    assert state(screen, 'Esc')['ended'] == 'halt'


def test_the_browser_of_a_new_manager_opens_on_the_second_page():
    shot, = of('browser', 'opens')
    assert shot['cursor'] == [17, 1, 3, 3]
    assert CHECK.printed_text(shot, 3)[2:17].rstrip() == CHECK.STATES.DIVISIONS[1]
    assert [CHECK.printed_text(shot, row)[2:17] for row in range(5, 21)] == [
        name + '-' * (15 - len(name)) for name in CHECK.STATES.CLUBS[16:32]]
    assert barred(shot, 3) == [5] and cell(shot, 25, 78)[2:] == [ord('1'), 0x4F]
    assert {0x4E12, 0x3B82, 0x3D72, 0x4F20, 0x132E, 0x7148} == stored(shot)


def test_the_browsers_keys():
    assert [c['cursor'][:2] for c in of('browser', 'the cursor')] == [
        [17, 1], [17, 2], [17, 3], [17, 2], [17, 1], [17, 16], [17, 1]]
    assert [c['cursor'][:2] for c in of('browser', 'the pages')] == [
        [p, 1] for p in (17, 1, 65, 49, 65, 1, 17, 33, 49, 65)]
    assert [c['cursor'][:2] for c in of('browser', 'the ends of the page')] == [[17, 1], [65, 1], [1, 1], [1, 16], [1, 1]]
    assert [c['cursor'][2] for c in of('browser', 'INS, the middle box')] == [3, 1, 1, 2, 3]
    assert [c['cursor'][3] for c in of('browser', 'Tab, the points for a win')] == [3, 2, 3]
    assert len({c['grid'] for c in of('browser', 'Tab, the points for a win')}) == 1
    assert len({c['grid'] for c in of('browser', 'keys that do nothing')}) == 1


@pytest.mark.parametrize('view, screens', [(1, {0x23D8, 0x2522}), (2, {0x39AA}), (3, {0x3B82})])
def test_the_three_middle_boxes(view, screens):
    shot = next(c for c in of('browser', 'INS, the middle box') if c['cursor'][2] == view)
    assert screens <= stored(shot)
    assert not stored(shot) & ({0x23D8, 0x2522, 0x39AA, 0x3B82} - screens)


def test_space_opens_the_squad_and_return_takes_the_club():
    shots = of('browser', 'Space, the squad, and back')
    assert [c['on'] for c in shots] == ['club browser', 'club browser', 'squad', 'club browser']
    assert 0x1D5E in stored(shots[2]) and shots[3]['grid'] == shots[1]['grid']
    taken = state('browser', 'Return, the club')
    assert taken['game']['clubs'][0] == 19 and of('browser', 'Return, the club')[-1]['on'] == 'manager name'


def test_the_second_manager_cannot_take_the_first_managers_club():
    shots = of('browser', "the second manager, the first's club")
    assert [c['on'] for c in shots] == ['club browser', 'message', 'club browser']
    assert "You can't choose the same team : hit any key" in CHECK.printed_text(shots[1], 25)
    assert cell(shots[0], 25, 78)[2] == ord('2') and shots[2]['grid'] == shots[0]['grid']
    assert state('browser', 'the second manager, another club')['game']['clubs'] == [17, 18]


@pytest.mark.parametrize('name, default, cursor', [('opens on England', 9, [1, 9]), ('opens on Italy', 16, [1, 16]),
                                                   ('opens on Scotland', 25, [17, 9])])
def test_the_nationality_opens_on_the_leagues_country(name, default, cursor):
    shot, = of('nation', name)
    assert shot['cursor'] == cursor and state('nation', name)['game']['nationalities'][0] == default
    assert CHECK.printed_text(shot, 3 + cursor[1])[57:72].rstrip() == CHECK.NAMES[default]
    assert barred(shot, 58) == [3 + cursor[1]]


def test_the_arrows_and_the_ends_of_the_list():
    shots = of('nation', 'the page keys')
    assert [c['cursor'] for c in shots] == [[1, 9], [17, 9], [1, 9], [1, 9], [113, 16], [113, 16], [113, 16],
                                            [1, 1], [1, 1], [1, 1]]
    for shot in shots:
        first = shot['cursor'] == [1, 1]
        assert (cell(shot, 21, 58) is None) == first and cell(shot, 21, 59)[3] == 0x0E


def test_return_stores_the_nationality_and_escape_does_not_leave():
    assert state('nation', 'chosen: the next')['game']['nationalities'][0] == 10
    shots = of('nation', 'keys that change nothing')
    assert shots[0]['key'] == 1 and len({c['grid'] for c in shots}) == 1


def test_the_manager_name_screen():
    shot, = of('nation', 'the name of the manager')
    assert shot['on'] == 'manager name' and {0x226C, 0x49B2} <= stored(shot)


def test_no_stored_screen_cell_is_written_out():
    assert CHECK.leak_problems(RECORD) == []
    for s in RECORD['stored_screens']:
        assert set(s) == {'ds', 'length', 'bytes_sha256', 'cells', 'cells_sha256'}
        assert s == CHECK.stored_screen(s['ds'])
    for grid in RECORD['grids']:
        for row, column, code, _ in grid['cells']:
            mark = grid['mask'][row - 1][column - 1]
            assert mark in 'PCA' and (code is None) == (mark == 'A')


def _a_printed_cell(record):
    record['grids'][0]['cells'][0][2] += 1


def _an_attribute(record):
    record['grids'][0]['cells'][0][3] ^= 1


def _a_mask(record):
    record['grids'][1]['mask'][0] = '.' * 80


def _a_cursor(record):
    record['states'][0]['captures'][0]['cursor'] = [2, 1]


def _an_ending(record):
    record['states'][0]['ended'] = 'halt'


def _a_digest(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


def _a_dropped_capture(record):
    del record['states'][-1]['captures'][-1]


@pytest.mark.parametrize('change', [_a_printed_cell, _an_attribute, _a_mask, _a_cursor, _an_ending, _a_digest,
                                    _a_dropped_capture])
def test_a_changed_record_is_refused(change):
    wrong = copy.deepcopy(RECORD)
    change(wrong)
    assert CHECK.differences(wrong, fresh())


def test_the_model_is_the_machine_codes():
    assert CHECK.comparison_problems() == []


MODEL_SOURCE = (ROOT / 'runs/T651/model.py').read_text()
WRONG = [
    ('SHOWN = 9\n', 'SHOWN = 8\n'),
    ('    return cursor, None                                         # `Esc` too\n\n\ndef season_text',
     '    return SEASON_START, None\n\n\ndef season_text'),
    ('return (bar, max(1, top - SHOWN)), None', 'return (bar, 1), None'),
    ('return 3 - sel, None', 'return min(2, sel + 1), None'),
    ("return sel, 'exit'", 'return sel, None'),
    ('PLAYERS_START = 1', 'PLAYERS_START = 2'),
    ('FIRST_PAGE_OF_A_NEW_MANAGER = 17', 'FIRST_PAGE_OF_A_NEW_MANAGER = 1'),
    ('return (page, cursor - 1 or ROWS, view, win), None', 'return (page, max(1, cursor - 1), view, win), None'),
    ('return (LAST_PAGE if page == 1 else page - ROWS, cursor, view, win), None',
     'return (max(1, page - ROWS), cursor, view, win), None'),
    ('return (page, cursor, view % 3 + 1, win), None', 'return (page, cursor, view, win), None'),
    ("return state, 'exit'", 'return state, None'),
    ('if manager == 2 and club == other:', 'if manager == 1 and club == other:'),
    ('return (number > 1, True)', 'return (True, True)'),
    ('row = (default - 1) % NAMES_SHOWN + 1', 'row = 1'),
    ('return ((start + NAMES_SHOWN, 1) if start < LAST_START else cursor), None', 'return (1, 1), None'),
]


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t651_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new), 'wrong model', 'exec'), module.__dict__)
    CHECK.comparison_problems()                          # the machine and its snapshots exist before the cap
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        problems = CHECK.comparison_problems(module)
    except MemoryError:
        problems = ['the wrong rule ran out of memory']
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert problems
