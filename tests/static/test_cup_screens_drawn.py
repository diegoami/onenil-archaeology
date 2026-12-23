"""T649 (F644): the cup screens as drawn: what the records show, that a wrong grid, a wrong rule of the keys and a
changed listing byte are each refused, and that no stored screen's cell is written out."""
import copy
import importlib.util
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t649_check_under_test', ROOT / 'runs/T649/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
SCREENS = list(CHECK.STATES.SCREENS)
RECORDS = {name: CHECK.latest(name) for name in SCREENS}
FIRST_STATE = {name: next(iter(CHECK.STATES.SCREENS[name][3])) for name in SCREENS}
MODEL_SOURCE = (ROOT / 'runs/T649/model.py').read_text()


def part(screen, state):
    record = RECORDS[screen]
    return dict(record, states=copy.deepcopy([s for s in record['states'] if s['name'] == state]))


@pytest.mark.parametrize('screen', SCREENS)
def test_a_state_is_drawn_again(screen):
    state = FIRST_STATE[screen]
    drawn = CHECK.draw(screen, states=[state])
    record = dict(part(screen, state), stored_screens=drawn['stored_screens'])
    assert CHECK.differences(record, drawn) == []


def lines(screen, state, at=-1):
    captures = [s for s in RECORDS[screen]['states'] if s['name'] == state]
    return CHECK.printed_lines(captures[at])


def test_one_leg_ties_fill_two_columns_of_sixteen():
    page = lines('league-first', 'twenty ties, two columns', 0)
    assert [n for n, line in enumerate(page, 1) if len(line) > 40] == [6, 7, 8, 9]
    assert sum(line.count(' v ') for line in page) == 20


def test_from_the_thirty_third_tie_the_second_column_is_written_over():
    page = lines('league-first', 'forty ties, rows written over', 0)
    assert sum(line.count(' v ') for line in page) == 32
    thirty_third = f'CLUB {CHECK.STATES.order(33):03d}'
    assert page[5].index(thirty_third) > 40


def test_with_two_legs_a_column_holds_eight_ties():
    page = lines('uefa-first', 'twenty ties, rows written over')
    assert sum(line.count('1st leg') for line in page) == 16


def change_character(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][0][2] = (capture['cells'][0][2] or 0) ^ 1


def change_attribute(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][-1][3] ^= 0x10


def change_mask(record):
    line = record['states'][-1]['mask'][3]
    record['states'][-1]['mask'][3] = ('P' if line[0] != 'P' else '.') + line[1:]


def change_stored(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


def drop_capture(record):
    del record['states'][-1]


@pytest.mark.parametrize('change', [change_character, change_attribute, change_mask, change_stored, drop_capture])
def test_a_wrong_grid_is_refused(change):
    screen, state = 'european-second', 'week 55, the groups and the final'
    drawn = CHECK.draw(screen, states=[state])
    record = dict(part(screen, state), stored_screens=copy.deepcopy(drawn['stored_screens']))
    change(record)
    assert CHECK.differences(record, drawn)


def test_a_changed_listing_byte_is_refused():
    screen, state = 'league-first', 'twenty ties, two columns'
    second_column = (0x06E8 * 16 + 0x1583, b'\x3c')          # `06E8:1580`: the second column, 3Bh
    drawn = CHECK.draw(screen, states=[state], patches=[second_column])
    assert any('cells differs' in line or 'mask differs' in line
               for line in CHECK.differences(part(screen, state), drawn))


@pytest.mark.parametrize('screen', ['league-first', 'tables-draw', 'round-draw'])
def test_no_stored_screens_cell_is_written_out(screen):
    assert CHECK.leaks(screen) == []


def test_the_leak_checks_alteration_reaches_the_grid():
    """The changed characters do show on the screen, in the cells the record leaves to the stored screen."""
    screen, state = 'tables-draw', 'the prompt, INS and a key'
    patches = CHECK.altered_stored_screens({0x4EDA})
    plain = CHECK.run(CHECK.machine(), screen, state)['shots'][0]['screen']
    altered = CHECK.run(CHECK.ORACLE.Machine(), screen, state, patches)['shots'][0]['screen']
    changed = {(at // 160, at % 160 // 2) for at in range(0, 4000, 2) if plain[at] != altered[at]}
    mask = RECORDS[screen]['states'][0]['mask']
    assert changed and all(mask[row][column] not in 'PCA.' for row, column in changed)


WALKS = [CHECK.key_cases()[i] for i in (1, 10, -2, -1)] + [(0, (6, 6, 6, 6, 6, 10, 5, 1)), (8, (5, 6, 10, 1)),
                                                  (12, (10, 6, 1)), (22, (ord('F'), 6, 1))]
DRAWS = [(name, code) for name in CHECK.STATES.PROMPTS for code in (1, 2, 12, 13, 32)]


def test_the_model_of_the_keys_agrees():
    assert CHECK.comparison_problems(walks=WALKS, draws=DRAWS) == []


def wrong(old, new):
    assert old in MODEL_SOURCE, old
    module = types.ModuleType('t649_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new, 1), 'wrong', 'exec'), module.__dict__)
    return module


WRONG_RULES = {
    'the FA second page from the week 22': ('4: 23', '4: 22'),
    'the League second page from the week 0': ('2: 8', '2: 0'),
    'the last page from the week 12': ('11: 22}', '11: 12}'),
    'Return goes up': ('{2: 6, 12: 6', '{2: 5, 12: 6'),
    'PgUp goes down': ('11: 5, 14: 5', '11: 6, 14: 5'),
    'U is the fourth cup': ("'U': 5, 'C': 7", "'U': 7, 'C': 5"),
    'small letters do nothing': ("chr(code).upper() if ord('a') <= code <= ord('z') else chr(code)", 'chr(code)'),
    'End goes to the last page always': ("return LAST_PAGE if week >= FROM_WEEK[LAST_PAGE] else FIRST_PAGE",
                                         'return LAST_PAGE'),
    'a page not there is not skipped': ('    while week < FROM_WEEK[page]:\n        page = (page - 1 + step) % PAGES + 1\n', ''),
    'the pages do not wrap': ('page = (page - 1 + step) % PAGES + 1', 'page = max(1, min(PAGES, page + step))'),
    'Return draws a draw screen again': ('code == INSERT', 'code == 2'),
    'the first page at a draw takes Insert too': ("routine != '06E8:15E2' and ", ''),
}


@pytest.mark.parametrize('name', WRONG_RULES)
def test_a_wrong_rule_is_refused(name):
    assert CHECK.comparison_problems(model=wrong(*WRONG_RULES[name]), walks=WALKS, draws=DRAWS)
