"""T644 (F639): the tactics screen as drawn: what the records show, that a wrong grid, a wrong rule and a changed
listing byte are each refused, and that no stored screen's cell is written out."""
import copy
import importlib.util
import resource
import sys
import types
from pathlib import Path

import pytest

from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t644_check_under_test', ROOT / 'runs/T644/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
SCREENS = list(CHECK.STATES.SCREENS)
RECORDS = {name: CHECK.latest(name) for name in SCREENS}
MODEL_SOURCE = (ROOT / 'runs/T644/model.py').read_text()
STATE = {'tactics': 'the rows, down and up', 'menu': 'T, and back', 'team': 'T, and back',
         'inplay': 'T, and back', 'print': 'the question, no'}


@pytest.fixture(scope='module')
def fresh():
    """One state of each screen, drawn again."""
    return {screen: CHECK.draw(screen, states=[state]) for screen, state in STATE.items()}


def part(screen, drawn):
    record = RECORDS[screen]
    return dict(record, states=copy.deepcopy(CHECK.captures(record, STATE[screen])),
                stored_screens=copy.deepcopy(drawn['stored_screens']))


@pytest.mark.parametrize('screen', SCREENS)
def test_a_state_is_drawn_again(screen, fresh):
    assert CHECK.differences(part(screen, fresh[screen]), fresh[screen]) == []


def change_character(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][0][2] = (capture['cells'][0][2] or 0) ^ 1


def change_attribute(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][-1][3] ^= 0x10


def change_mask(record):
    line = record['states'][-1]['mask'][3]
    record['states'][-1]['mask'][3] = ('P' if line[0] != 'P' else '.') + line[1:]


def drop_capture(record):
    del record['states'][-1]


def change_digest(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


@pytest.mark.parametrize('screen', SCREENS)
@pytest.mark.parametrize('wrong', [change_character, change_attribute, change_mask, drop_capture, change_digest])
def test_a_wrong_grid_is_refused(screen, wrong, fresh):
    record = part(screen, fresh[screen])
    wrong(record)
    assert CHECK.differences(record, fresh[screen])


@pytest.mark.parametrize('screen, address, byte', [
    ('tactics', 0x0AB9 * 16 + 0x96B1, b'\x0e'),      # the highlighted line `15 + row`
    ('menu', 0x0006 * 16 + 0x1CC6, b'\x55'),         # the main menu's `T`
    ('team', 0x0AB9 * 16 + 0xD84C, b'\x55'),         # the team screen's `T` before a match
    ('inplay', 0x0AB9 * 16 + 0xD84C, b'\x55'),       # and in play
    ('print', 0x232A * 16 + 0x0753, b'\x4e'),        # the answer that prints
])
def test_a_changed_listing_byte_is_refused(screen, address, byte, fresh):
    state = 'the question, yes' if screen == 'print' else STATE[screen]
    changed = CHECK.draw(screen, states=[state], patches=[(address, byte)])
    record = RECORDS[screen]
    wanted = dict(record, states=CHECK.captures(record, state), stored_screens=changed['stored_screens'])
    assert CHECK.differences(wanted, changed)


@pytest.mark.parametrize('screen', SCREENS)
def test_no_stored_screen_cell_is_written_out(screen):
    assert CHECK.leaks(screen) == []


@pytest.mark.parametrize('screen', SCREENS)
def test_the_marks_are_the_cells(screen):
    for capture in RECORDS[screen]['states']:
        marked = {(r + 1, c + 1) for r, line in enumerate(capture['mask']) for c, mark in enumerate(line)
                  if mark in 'PCA'}
        assert {(row, column) for row, column, _, _ in capture['cells']} == marked and 'text' not in capture


def highlight(capture):
    return sorted({row for row, column, _, attribute in capture['cells'] if attribute == 0x70 and column == 22})


def test_the_highlight_follows_the_row():
    shown = CHECK.captures(RECORDS['tactics'], 'the rows, down and up')
    assert [highlight(c) for c in shown[:-1]] == [[15 + c['cursor_before']['row']] for c in shown[:-1]]
    assert [c['cursor_before']['row'] for c in shown] == [1, 2, 3, 4, 5, 6, 7, 8, 1, 8, 7, 8]


def test_return_changes_the_text_of_the_row():
    shown = CHECK.captures(RECORDS['tactics'], 'each tactic flipped')
    assert CHECK.printed_text(shown[0], 16)[21:54].strip() == 'stay back'
    assert CHECK.printed_text(shown[1], 16)[21:54].strip() == 'push forward'


def test_coming_back_is_the_screen_as_it_was_but_for_the_view():
    for screen in ('menu', 'team', 'inplay'):
        same = CHECK.captures(RECORDS[screen], 'T, and back')
        assert (same[0]['mask'], same[0]['cells']) == (same[2 if screen != 'menu' else 3]['mask'],
                                                       same[2 if screen != 'menu' else 3]['cells'])
    view = CHECK.captures(RECORDS['menu'], 'from the first view')
    assert view[0]['cursor_before']['view'] == 1 and view[2]['cursor_before']['view'] == 3
    assert view[0]['cells'] != view[2]['cells']


def test_without_a_club_and_on_a_computers_side_nothing_opens():
    for screen, name in (('menu', 'without a club, T does nothing'), ('team', 'the other side, a computer: nothing opens'),
                         ('inplay', 'the other side, a computer: nothing opens')):
        assert all(c['tactics_entered'] == [] for c in CHECK.captures(RECORDS[screen], name))


# ---- wrong rules: each a change of the model's text, refused by the comparison with the machine code -----------------
WRONG = [
    ('byte ^= 1 << (row - 1)', 'byte ^= 1 << row'),
    ('row = ROWS if row == 1 else row - 1', 'row = max(1, row - 1)'),
    ('row = 1 if row == ROWS else row + 1', 'row = min(ROWS, row + 1)'),
    ('FIRST, LAST = (9, 11), (10, 12)', 'FIRST, LAST = (9, 10), (11, 12)'),
    ("return code in (ord('T'), ord('t'))", "return code == ord('T')"),
    ('if humans[side]:', 'if True:'),
    ('if code == ESC and playing:', 'if code == ESC:'),
    ('elif is_t(code) and club:', 'elif is_t(code):'),
    ('VIEW_AFTER = 3', 'VIEW_AFTER = 1'),
    ('ANSWERS = (ESC, ', 'ANSWERS = (RETURN, ESC, '),
    ('status & 0x40 or status & 0x20', 'status & 0x40'),
    ('return (said + [FAILED], False) if write_fails else (said, True)', 'return said, True'),
]


def cases():
    """A part of the check's cases, enough for every wrong rule above."""
    status = [('print', s, ord('Y'), False) for s in (0x90, 0x00, 0x98, 0xB0, 0xD0)]
    return (CHECK.key_cases(range(1, 9, 7))[::5] + [('key', row, 0, 2) for row in (1, 2, 8)]
            + [('key', row, 0, code) for row in (1, 8) for code in range(1, 13)]
            + [('team', 1, 0, False, 'the items'), ('team', 0, 0, False, 'the items'), ('team', 1, 0, False, 'the other side')]
            + CHECK.menu_cases() + CHECK.view_cases() + status
            + [('answers',), ('print', 0x90, ord('Y'), True), ('print', 0x90, 2, False)])


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t644_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new), 'wrong model', 'exec'), module.__dict__)
    wanted = cases()
    assert CHECK.comparison_problems(cases=wanted) == []          # the machine's answers are cached before the cap
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        problems = CHECK.comparison_problems(module, wanted)
    except MemoryError:
        problems = ['the wrong rule ran out of memory']
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert problems
