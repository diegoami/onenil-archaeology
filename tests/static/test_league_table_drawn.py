"""T647 (F642): the league table as drawn: its cells and attributes, what each key redraws, that no stored screen's cell
is written out, and that the checker refuses a changed record, listing byte or rule."""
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
spec = importlib.util.spec_from_file_location('t647_check_under_test', ROOT / 'runs/T647/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
RECORD = CHECK.latest()
ENDS = (26, 31, 36, 41, 46, 51, 56, 62, 68, 74)
OFFSETS = (0, 2, 4, 6, 3, 5, 7, 8, 10, 1)
COLOURS = (14, 3, 2, 12, 6)
_FRESH = []


def fresh():
    if not _FRESH:
        _FRESH.append(json.loads(json.dumps(CHECK.draw())))
    return _FRESH[0]


def of(state):
    return CHECK.reads(RECORD, state)


def world(state):
    return CHECK.STATES.league(**RECORD['states'][state]['world'])


def cell(capture, row, column):
    return next((c for c in capture['cells'] if c[0] == row and c[1] == column), None)


def attributes(capture, row, first, last):
    return {cell(capture, row, column)[3] for column in range(first, last + 1) if cell(capture, row, column)}


def test_the_record_is_drawn_again():
    assert CHECK.differences(RECORD, fresh()) == []


def test_the_pinned_bytes_are_the_listings():
    assert CHECK.pin_problems() == []


def test_a_changed_listing_byte_is_seen(monkeypatch):
    real = CHECK.ORACLE.BASE.image

    def changed():
        code = dict(real())
        code[0x01EF * 16 + 0x44D1 + 40] ^= 1
        return code
    monkeypatch.setattr(CHECK.ORACLE.BASE, 'image', changed)
    assert CHECK.pin_problems() == ['the bytes of 01EF:44D1 differ']


@pytest.mark.parametrize('state, level', [('the first league', 0), ('the second league', 1), ('the third league', 2),
                                          ('the fourth league', 3), ('the fifth league', 4), ('no club', 0)])
def test_the_title_is_the_leagues_name_in_its_colour_and_the_page_the_managers_league(state, level):
    shot, = of(state)
    name = CHECK.STATES.LEAGUES[level]
    assert shot['page'] == level + 1
    assert CHECK.printed_text(shot, 2)[6:6 + len(name)] == name
    assert attributes(shot, 2, 7, 6 + len(name)) == {COLOURS[level]}
    assert [c for c in shot['cells'] if c[0] == 2] == [[2, 7 + k, ord(ch), COLOURS[level]] for k, ch in enumerate(name)]


def test_a_row_is_the_dashed_name_and_ten_numbers_ending_on_their_columns():
    state = 'every number at its top, names of 15 letters'
    shot, = of(state)
    made = world(state)
    for k, row in enumerate(range(4, 20)):
        club = made['order'][16 + k]
        line = CHECK.printed_text(shot, row)
        assert line[6:21] == made['names'][club] and len(made['names'][club]) == 15
        record = made['records'][club]
        for end, offset in zip(ENDS, OFFSETS):
            text = str(int.from_bytes(record[offset:offset + (2 if offset > 7 else 1)], 'little'))
            assert line[end - len(text):end] == text
        assert line[74:] == ' ' * 6 and {c[1] for c in shot['cells'] if c[0] == row} >= set(range(7, 22))


def test_a_short_name_leaves_dashes_of_attribute_9():
    shot, = of('every number 0')
    made = world('every number 0')
    colour = COLOURS[1]
    mine = made['clubs_of'][1]
    for k, row in enumerate(range(4, 20)):
        club = made['order'][16 + k]
        assert CHECK.printed_text(shot, row)[6:21] == made['names'][club] + '-' * 14
        assert attributes(shot, row, 8, 21) == {9}
        assert attributes(shot, row, 7, 7) == {15 if club == mine else colour}
        assert attributes(shot, row, 26, 74) == {15 if club == mine else colour}
        assert [CHECK.printed_text(shot, row)[end - 1] for end in ENDS] == ['0'] * 10


@pytest.mark.parametrize('state, white', [('the second league', 1),
                                          ('two managers in one league, the second looking', 2),
                                          ('two managers, the second without a club', 0)])
def test_a_managers_club_is_attribute_15_in_name_and_numbers(state, white):
    shot, = of(state)
    made = world(state)
    page = shot['page']
    mine = set(made['clubs_of'].values())
    rows = {4 + k for k, club in enumerate(made['order'][16 * (page - 1):16 * page]) if club in mine}
    seen = {row for row in range(4, 20) if attributes(shot, row, 26, 74) == {15}}
    assert seen == rows and len(rows) == white
    for row in seen:
        assert 15 in attributes(shot, row, 7, 21)


def test_the_colour_follows_the_clubs_own_league_and_the_title_the_first_rows():
    state = 'clubs of several leagues on one page'
    shot, = of(state)
    made = world(state)
    first = made['order'][16]
    assert attributes(shot, 2, 1, 80) == {COLOURS[made['levels'][first]]}
    colours = []
    for k, row in enumerate(range(4, 20)):
        club = made['order'][16 + k]
        want = 15 if club == made['clubs_of'][1] else COLOURS[made['levels'][club]]
        assert attributes(shot, row, 26, 74) == {want}
        colours.append(want)
    assert len(set(colours)) > 2


def test_a_place_without_a_club_is_dashes_and_numbers_in_attribute_9():
    shot, = of('places without a club')
    for row in (6, 19):                                  # places 19 and 32 of the order: page 2, rows 6 and 19
        assert CHECK.printed_text(shot, row)[6:21] == '-' * 15
        assert attributes(shot, row, 7, 74) == {9}
        assert sum(1 for c in shot['cells'] if c[0] == row) > 15


def test_every_cell_is_accounted_for():
    for screen in RECORD['screens']:
        marks = ''.join(screen['mask'])
        assert len(screen['mask']) == 25 and len(marks) == 2000 and set(marks) <= set('abP')
        assert len(screen['cells']) == marks.count('P')
    shot, = of('the third league')
    assert shot['screens'] == {'a': 0x7766, 'b': 0x6C6C}
    look, = of('one look')
    assert look['screens'] == {'a': 0x7766, 'b': 0x4EDA}
    assert look['mask'][24] == 'b' * 80 and look['mask'][0] == 'a' * 80


@pytest.mark.parametrize('key, page', [('Return', 4), ('Down', 4), ('Right', 4), ('PgDn', 4), ('Up', 2), ('Left', 2),
                                       ('PgUp', 2), ('Del', 2), ('Backspace', 2), ('Home', 1), ('End', 5),
                                       ('Insert', 3), ('Tab', 3), ('Space', 3), ('a letter', 3)])
def test_what_each_key_redraws(key, page):
    first, second = of(f'key {key}')
    assert (first['page'], second['page']) == (3, page)
    difference = second['changed']
    if page == 3:
        assert difference == {'cells': 0, 'runs': []} and first['screen'] == second['screen']
        return
    assert difference['cells'] > 500
    rows = {run[0] for run in difference['runs']}
    assert rows <= {2} | set(range(4, 20)) and {2} < rows
    assert all(7 <= one and two <= 74 for _, one, two in difference['runs'])


def test_esc_ends_and_nothing_is_drawn_again():
    assert len(of('key Esc')) == 1 and RECORD['states']['key Esc']['returned']


def test_the_pages_wrap():
    assert [s['page'] for s in of('down past the last page')] == [5, 1, 2, 1]
    assert [s['page'] for s in of('up past the first page')] == [1, 5, 4, 5]
    assert [s['page'] for s in of('all five pages')] == [1, 2, 3, 4, 5, 1]
    assert RECORD['states']['all five pages']['returned']


@pytest.mark.parametrize('key', ['Return', 'Down', 'Up', 'Esc', 'a letter', 'End'])
def test_one_look_ends_on_any_key_but_insert(key):
    assert len(of(f'one look, key {key}')) == 1 and RECORD['states'][f'one look, key {key}']['returned']


def test_one_look_draws_again_on_insert():
    first, second = of('one look, key Insert')
    assert second['changed']['cells'] == 0 and not RECORD['states']['one look, key Insert']['returned']


def test_the_print_question_is_on_row_25_and_the_answers_marked():
    before, asked, ignored, answered, _ = of('print, another key, n')
    assert asked['changed']['runs'] == [[25, 1, 80]] and ignored['changed']['cells'] == 0
    assert answered['changed']['runs'] == [[25, 1, 80]] and answered['screen'] == before['screen']
    line = CHECK.printed_text(asked, 25)
    mark = line.index('? (')
    assert line[mark:mark + 7] == '? (Y/N)'
    assert [c[1] for c in asked['cells'] if c[0] == 25 and c[3] == 0x87] == [mark + 4, mark + 6]
    assert {c[3] for c in asked['cells'] if c[0] == 25} == {3, 0x87}


def test_yes_prints_the_screen_and_no_key_is_handed_back():
    assert RECORD['states']['print, y']['printed_bytes'] == 1971 == RECORD['states']['print, Y']['printed_bytes']
    assert RECORD['states']['print, y']['handed'] == [6] and RECORD['states']['print, Y']['handed'] == []
    for state in ('print, N', 'print, Esc at the question'):
        assert RECORD['states'][state]['handed'] == [0] and RECORD['states'][state]['printed_bytes'] == 0
        assert not RECORD['states'][state]['returned']
    assert RECORD['states']['one look, print, n']['returned']


def test_no_stored_screen_cell_is_written_out():
    assert CHECK.leak_problems(RECORD) == []
    for stored in RECORD['stored_screens']:
        assert set(stored) == {'ds', 'length', 'bytes_sha256', 'cells', 'cells_sha256'}
        assert stored == CHECK.stored_screen(stored['ds'])
    for screen in RECORD['screens']:
        for row, column, code, _ in screen['cells']:
            assert screen['mask'][row - 1][column - 1] == 'P' and code is not None


def _a_printed_cell(record):
    record['screens'][0]['cells'][0][2] += 1


def _an_attribute(record):
    record['screens'][0]['cells'][0][3] ^= 1


def _a_page(record):
    record['states']['one look']['reads'][0]['page'] += 1


def _a_change_count(record):
    record['states']['key Down']['reads'][1]['changed']['cells'] += 1


def _an_ending(record):
    record['states']['key Esc']['returned'] = False


def _a_digest(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


def _a_dropped_state(record):
    del record['states']['one look']


@pytest.mark.parametrize('change', [_a_printed_cell, _an_attribute, _a_page, _a_change_count, _an_ending, _a_digest,
                                    _a_dropped_state])
def test_a_changed_record_is_refused(change):
    wrong = copy.deepcopy(RECORD)
    change(wrong)
    assert CHECK.differences(wrong, fresh())


def test_the_model_is_the_machine_codes():
    assert CHECK.comparison_problems() == []


MODEL_SOURCE = (ROOT / 'runs/T647/model.py').read_text()
WRONG = [
    ('page = page - 1 or PAGES', 'page = max(page - 1, 1)'),
    ('page = page % PAGES + 1', 'page = min(page + 1, PAGES)'),
    ("return world['levels'][club] + 1 if club else 1", "return world['levels'][club] + 1 if club else 2"),
    ('if key != INS and not browse:', 'if not browse:'),
    ('return key != ESC, page', 'return True, page'),
    ('return set(world[\'clubs_of\'].values())', 'return {world[\'clubs_of\'][world[\'manager\']]}'),
    ('attribute = OWN if club in humans(world) else', 'attribute ='),
    ("put(out, row, NAME_COLUMN, b'-' * DASHES, BARE)", "pass"),
    ('size = 2 if offset >= WORDS else 1', 'size = 1'),
    ('end - len(text) + 1', 'end - 3'),
    ('                key = 0                          #', '                pass                             #'),
    ('AS_NEXT, AS_BEFORE = (2, 12), (11, 14, 15)', 'AS_NEXT, AS_BEFORE = (2, 12), (11, 14)'),
]


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t647_wrong_model')
    source = MODEL_SOURCE.replace(old, new)
    exec(compile(source, 'wrong model', 'exec'), module.__dict__)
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
