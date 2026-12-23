"""T650 (F645): the season-end screens as drawn: what the records show, that a wrong grid, a wrong rule of the keys and a
changed listing byte are each refused, and that no stored screen's cell is written out."""
import copy
import importlib.util
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t650_check_under_test', ROOT / 'runs/T650/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
SCREENS = list(CHECK.STATES.SCREENS)
RECORDS = {name: CHECK.latest(name) for name in SCREENS}
MODEL_SOURCE = (ROOT / 'runs/T650/model.py').read_text()


def part(screen, state):
    record = RECORDS[screen]
    return dict(record, states=copy.deepcopy([s for s in record['states'] if s['name'] == state]))


def redraw(screen, state):
    drawn = CHECK.draw(screen, states=[state])
    return dict(part(screen, state), stored_screens=drawn['stored_screens']), drawn


@pytest.mark.parametrize('screen', SCREENS)
def test_a_state_is_drawn_again(screen):
    record, drawn = redraw(screen, next(iter(CHECK.STATES.SCREENS[screen][3])))
    assert CHECK.differences(record, drawn) == []


def lines(screen, state, at=0):
    return CHECK.printed_lines([s for s in RECORDS[screen]['states'] if s['name'] == state][at])


def test_the_question_is_on_the_last_row_only():
    page = lines('question', 'yes')
    assert page[:24] == [''] * 24 and 'Do you want to save the full seasonal information? (Y/N)' in page[24]
    assert [c['ends']['al'] for c in RECORDS['question']['states'] if 'ends' in c] == [1, 1, 0, 0, 0, 0]


def test_no_past_season_is_a_notice_on_the_last_row():
    page = lines('list', 'no past season')
    assert page[:24] == [''] * 24 and page[24].strip().endswith('hit any key')


def test_the_own_club_that_wins_a_cup_reads_winners():
    page = lines('pages', 'the own club wins the three European cups')
    assert page[6].endswith('WINNERS') and page[7].endswith('WINNERS') and page[5].endswith('Group Stage')


def test_thirty_seasons_stop_at_both_ends():
    years = [lines('list', 'thirty seasons, the ends', at)[0].split()[-1] for at in range(6)]
    assert years == ['2024/25', '1995/96', '1995/96', '2024/25', '2024/25', '1995/96']


def change_character(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][0][2] = (capture['cells'][0][2] or 0) ^ 1


def change_attribute(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][-1][3] ^= 0x10


def change_mask(record):
    line = record['states'][0]['mask'][3]
    record['states'][0]['mask'][3] = ('P' if line[0] != 'P' else '.') + line[1:]


def change_stored(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


def drop_capture(record):
    del record['states'][-1]


def change_file(record):
    record['states'][-1]['ends']['viewer_called_with'][0][1] = 'SAVE1.99'


@pytest.mark.parametrize('change', [change_character, change_attribute, change_mask, change_stored, drop_capture,
                                    change_file])
def test_a_wrong_grid_is_refused(change):
    record, drawn = redraw('list', 'full seasonal info')
    record = copy.deepcopy(record)
    change(record)
    assert CHECK.differences(record, drawn)


def test_a_changed_listing_byte_is_refused():
    state = 'the own club wins the League Cup and the FA Cup'
    column = (0x0006 * 16 + 0x19C5, b'\x4b')                 # `0006:19C4`: the column the place ends at, 4Ch
    drawn = CHECK.draw('pages', states=[state], patches=[column])
    assert any('cells differs' in line or 'mask differs' in line
               for line in CHECK.differences(part('pages', state), drawn))


@pytest.mark.parametrize('screen', ['question', 'list', 'pages'])
def test_no_stored_screens_cell_is_written_out(screen):
    assert CHECK.leaks(screen) == []


WALKS = [(count, keys) for count, keys in CHECK.walk_cases() if count in (0, 1, 3) and len(keys) < 100]
ANSWERS = [1, 2, 13, ord('Y'), ord('y'), ord('N'), ord('n'), ord('x')]


def test_the_model_of_the_keys_agrees():
    assert CHECK.comparison_problems(walks=WALKS, answers=ANSWERS) == []


def wrong(old, new):
    assert old in MODEL_SOURCE, old
    module = types.ModuleType('t650_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new, 1), 'wrong', 'exec'), module.__dict__)
    return module


WRONG_RULES = {
    'Up goes to an older season': ('NEWER, OLDER = (5, 7), (6, 8)', 'NEWER, OLDER = (6, 8), (5, 7)'),
    'the cursor wraps at the newest': ('return max(1, cursor - 1)', 'return (cursor - 2) % count + 1'),
    'the cursor wraps at the oldest': ('return min(count, cursor + 1)', 'return cursor % count + 1'),
    'Home does nothing': ('if code in FIRST:\n        return 1', 'if code in FIRST:\n        return cursor'),
    'the file takes the drawn first year': ('(year - 2) % 100:02d}"\n', '(year - 3) % 100:02d}"\n'),
    'the label is the year itself': ("return f'{year - 3}/", "return f'{year}/"),
    'Escape is not an answer': (", ESC: False}", '}'),
    'Return answers yes': ('ord(\'Y\'): True,', 'ord(\'Y\'): True, 2: True,'),
}


@pytest.mark.parametrize('name', WRONG_RULES)
def test_a_wrong_rule_is_refused(name):
    assert CHECK.comparison_problems(model=wrong(*WRONG_RULES[name]), walks=WALKS, answers=ANSWERS)
