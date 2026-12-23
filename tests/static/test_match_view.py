"""T643 (F638): the match view: what the records show, that a wrong grid, a wrong rule and a changed listing byte are
each refused, and that no stored screen's cell is written out."""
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
spec = importlib.util.spec_from_file_location('t643_check_under_test', ROOT / 'runs/T643/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
SCREENS = list(CHECK.STATES.SCREENS)
RECORDS = {name: CHECK.latest(name) for name in SCREENS}
MODEL_SOURCE = (ROOT / 'runs/T643/model.py').read_text()
STATE = {'board': 'kick-off', 'score': 'a goal for each side', 'clock': '45', 'talk': 'three lines, then a fourth',
         'line': 'hang on', 'pitch': 'the goalkeeper with the ball, in his area and out of it'}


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
    ('board', 0x0AB9 * 16 + 0xDB0F, b'\x02'),        # `DA41`'s row of the competition's label
    ('score', 0x1998 * 16 + 0x0307, b'\x14'),        # `02DF`'s column of the score
    ('pitch', 0x0AB9 * 16 + 0x6EC3, b'\x90'),        # in `6E28`'s draw of the new cell (`cwde` to `nop`)
    ('talk', 0x0AB9 * 16 + 0x0FE2, b'\x29'),         # `0F94`'s column of the commentary
])
def test_a_changed_listing_byte_is_refused(screen, address, byte, fresh):
    changed = CHECK.draw(screen, states=[STATE[screen]], patches=[(address, byte)])
    assert CHECK.differences(part(screen, fresh[screen]), changed)


@pytest.mark.parametrize('screen', SCREENS)
def test_no_stored_screen_cell_is_written_out(screen):
    assert CHECK.leaks(screen) == []


@pytest.mark.parametrize('screen', SCREENS)
def test_the_marks_are_the_cells(screen):
    for capture in RECORDS[screen]['states']:
        marked = {(r + 1, c + 1) for r, line in enumerate(capture['mask']) for c, mark in enumerate(line)
                  if mark in 'PCA'}
        assert {(row, column) for row, column, _, _ in capture['cells']} == marked and 'text' not in capture


def row_of(screen, state, step, row):
    return CHECK.printed_text(CHECK.captures(RECORDS[screen], state)[step], row)


def cells(screen, state, step):
    return {(r, c): (code, attribute) for r, c, code, attribute in CHECK.captures(RECORDS[screen], state)[step]['cells']}


def test_the_names_and_the_score():
    assert row_of('board', 'kick-off', 0, 2)[1:19].split() == ['MADE', 'UP', 'TOWN', '0']
    assert row_of('board', 'kick-off', 0, 4)[1:19].split() == ['NOWHERE', 'CITY', '0']
    assert row_of('score', 'ten, then a goal taken back', 0, 2)[17:19] == '19'       # the old `1` stays


def test_the_newest_line_is_at_the_bottom():
    state = 'three lines, then a fourth'
    for step in range(1, 4):
        assert row_of('talk', state, step, 3)[41:] == row_of('talk', state, step - 1, 4)[41:]


def test_the_line_on_row_25():
    shown = {s['name']: CHECK.printed_text(s, 25).strip() for s in RECORDS['line']['states'] if s['step'] == 0}
    assert shown['number 0'] == 'turbo' and shown['number 1'] == '29' and shown['number 31'] == '-1'
    assert row_of('line', 'hang on', 1, 25)[29:37] == 'HANG ON '


def test_the_keeper_with_the_ball():
    state = 'the goalkeeper with the ball, in his area and out of it'
    inside, outside = cells('pitch', state, 5), cells('pitch', state, 6)
    assert inside[15, 76][0] == 2 and not any(code in (7, 9) for code, _ in inside.values())
    assert outside[15, 64][0] == 2 and outside[15, 63] == (7, 0x0F)


def test_the_balls_speed_is_a_product():
    speed = CHECK.MODEL.ball_speed
    assert speed(0, -1, 29) == 29 and speed(3, 4, 10) == 70 and speed(-200, 200, 200) == 14464
    assert speed(16384, 0, 4) == 0 and speed(0, 1, 2) == 2


def test_the_ball_is_beside_its_carrier():
    state = 'the ball at a player\'s feet, then carried up, down, left and right'
    for step, row, column in ((5, 15, 45), (6, 14, 45), (7, 15, 45), (8, 15, 44), (9, 15, 47)):
        assert cells('pitch', state, step)[row, column] == (7, 0x0F)


# ---- wrong rules: each a change of the model's text, refused by the comparison with the machine code -----------------
WRONG = [
    ('CENTRE_ROW, CENTRE_COLUMN = 15, 40', 'CENTRE_ROW, CENTRE_COLUMN = 15, 41'),
    ('NAME_COLUMN, NAME_ROWS = 2, 0x0CDE', 'NAME_COLUMN, NAME_ROWS = 3, 0x0CDE'),
    ('ending(screen, 2, SCORE_END, str(goals[1]), SCORE_ATTRIBUTE)', 'ending(screen, 2, SCORE_END, str(goals[0]), SCORE_ATTRIBUTE)'),
    ("if outfield[1] == outfield[0]:", 'if False:'),
    ('    elif outfield[1] == keeper[0]:\n        keeper[0] = first[1]\n', ''),
    ("if len(shown) == 2:", "if len(shown) >= 2:"),
    ("CLOCK_COLUMN = {'tens': 29, 'units': 35}", "CLOCK_COLUMN = {'tens': 29, 'units': 34}"),
    ("if state['wait']:", 'if False:'),
    ("code = FULL_TIME if over else HALF_TIME if state['left'] == mark else None", 'code = FULL_TIME if over else None'),
    ('NAME_CUT, LINE_WIDTH, LINE_COLUMN, BOTTOM_ROW = 10, 32, 42, 4', 'NAME_CUT, LINE_WIDTH, LINE_COLUMN, BOTTOM_ROW = 10, 31, 42, 4'),
    ('if index and ring.get(index) == entry:', 'if False:'),
    ("        for back in range(3):", "        for back in range(2):"),
    ("'turbo' if not number else f'{30 - number}    '", "'turbo' if not number else f'{30 - number}'"),
    ("if not state['D1CC']:", 'if True:'),
    ('return KEEPER_CHAR, keeper[side]', 'return KEEPER_CHAR, outfield[side]'),
    ('char = DIGITS_FROM + (slot - 1) % 11', 'char = DIGITS_FROM + slot % 11'),
    ('            code += 1\n', '            pass\n'),
    ("    if game['carrier'] == player['slot'] and not game['loose']:", "    if game['carrier'] == player['slot']:"),
    ("column += {3: -1, 4: 1}.get(heading, way)", 'column += way'),
    ('    if column == 38:\n        column = 36\n', ''),
    ("        if screen[at:at + 2] == background[at:at + 2]:\n", '        if True:\n'),
    ('if screen[at + 1] == OFFICIAL_ATTRIBUTE or', 'if True or'),
    ('return way * min([0] + [way * column for column in columns])', 'return way * min(way * column for column in columns)'),
    ('LINES, BOX_COLUMN, BOX_ROW = 8, 25, 5', 'LINES, BOX_COLUMN, BOX_ROW = 9, 25, 5'),
    # the ball's speed: F638 first read a quotient (F261 item 4, F641)
    ('return (abs(vx) + abs(vy)) * time & 0xFFFF', 'return (abs(vx) + abs(vy)) // time if time else 0'),
    ('return (abs(vx) + abs(vy)) * time & 0xFFFF', 'return (abs(vx) + abs(vy)) * time'),
]


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t643_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new), 'wrong model', 'exec'), module.__dict__)
    CHECK.observe(CHECK.score_cases()[0])                # the machine exists before the cap
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        problems = CHECK.comparison_problems(module)
    except MemoryError:
        problems = ['the wrong rule ran out of memory']
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert problems
