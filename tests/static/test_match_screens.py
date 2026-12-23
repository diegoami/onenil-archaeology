"""T640 (F635): the watched match's screens: what the records show, that a wrong grid, a wrong rule and a changed listing
byte are each refused, and that no stored screen's cell is written out."""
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
spec = importlib.util.spec_from_file_location('t640_check_under_test', ROOT / 'runs/T640/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
SCREENS = list(CHECK.STATES.SCREENS)
RECORDS = {name: CHECK.latest(name) for name in SCREENS}
MODEL_SOURCE = (ROOT / 'runs/T640/model.py').read_text()


def line25(screen, state):
    return [CHECK.printed_text(s, 25).strip('■ ') for s in CHECK.captures(RECORDS[screen], state)]


def as_json(value):
    return CHECK.json.loads(CHECK.json.dumps(value))


@pytest.fixture(scope='module')
def fresh():
    """One state of each screen, drawn again."""
    states = {'team': 'two substitutes left', 'squad': 'request a substitution, then cancel',
              'notice': 'forced, a key', 'line': 'n = 5, key 7', 'order': 'three picked',
              'result': 'Return: the team screen, and back', 'table': 'with a player of the match'}
    return {screen: (state, as_json(CHECK.draw(screen, states=[state]))) for screen, state in states.items()}


def part(screen, state, drawn):
    record = RECORDS[screen]
    return dict(record, states=copy.deepcopy(CHECK.captures(record, state)),
                stored_screens=copy.deepcopy(drawn['stored_screens']))


@pytest.mark.parametrize('screen', SCREENS)
def test_a_state_is_drawn_again(screen, fresh):
    state, drawn = fresh[screen]
    assert CHECK.differences(part(screen, state, drawn), drawn) == []


def change_cell(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][0][2] = (capture['cells'][0][2] or 0) ^ 1


def change_attribute(record):
    capture = next(c for c in record['states'] if c['cells'])
    capture['cells'][-1][3] ^= 0x10


def change_mask(record):
    capture = record['states'][-1]
    line = capture['mask'][3]
    capture['mask'][3] = ('P' if line[0] != 'P' else '.') + line[1:]


def change_cursor(record):
    record['states'][0]['cursor_before'] = dict(record['states'][0]['cursor_before'], **{'DS:037E': 9})


def change_key(record):
    record['states'][0]['key'] = 99


def drop_capture(record):
    del record['states'][-1]


def change_digest(record):
    if record['stored_screens']:
        record['stored_screens'][0]['cells_sha256'] = '0' * 64
    else:
        record['stored_screens'] = [{'ds': 0}]


@pytest.mark.parametrize('screen', SCREENS)
@pytest.mark.parametrize('wrong', [change_cell, change_attribute, change_mask, change_cursor, change_key, drop_capture,
                                   change_digest])
def test_a_wrong_grid_is_refused(screen, wrong, fresh):
    state, drawn = fresh[screen]
    record = part(screen, state, drawn)
    wrong(record)
    assert CHECK.differences(record, drawn)


def test_a_changed_listing_byte_is_refused(fresh):
    # `78B7`'s `push 0x19` at 7908: the row the view's line is printed on
    state, drawn = fresh['line']
    changed = as_json(CHECK.draw('line', states=[state], patches=[(0x0AB9 * 16 + 0x7909, b'\x18')]))
    assert CHECK.differences(part('line', state, drawn), changed)


@pytest.mark.parametrize('screen', ['line', 'order', 'table'])
def test_no_stored_screen_cell_is_written_out(screen):
    assert CHECK.leaks(screen) == []


@pytest.mark.parametrize('screen', SCREENS)
def test_the_marks_are_the_cells(screen):
    for capture in RECORDS[screen]['states']:
        marked = {(r + 1, c + 1) for r, line in enumerate(capture['mask']) for c, mark in enumerate(line)
                  if mark in 'PCA'}
        assert {(row, column) for row, column, _, _ in capture['cells']} == marked and 'text' not in capture


@pytest.mark.parametrize('screen, state, text', [
    ('team', 'no goalkeeper', 'MADE UP TOWN has no goalkeeper : hit any key'),
    ('team', 'two goalkeepers', 'MADE UP TOWN has too many goalkeepers : hit any key'),
    ('team', 'four of one position', 'MADE UP TOWN has too many centre backs : hit any key'),
    ('squad', 'refused: no player here', 'There is no player here : hit any key'),
    ('squad', 'refused: the final substitute must be a goalkeeper',
     'Your final substitute must be a goalkeeper : hit any key'),
    ('squad', 'refused: illegal substitution', 'Illegal substitution : hit any key'),
    ('squad', 'refused: two goalkeepers', 'You cannot have two goalkeepers on the pitch : hit any key'),
    ('squad', 'refused: cannot play', 'PLAYER M cannot play : hit any key'),
    ('squad', 'refused: nice try', 'Nice try : hit any key'),
    ('squad', 'H, a youth player', 'Cannot hire youths after match has started : hit any key'),
])
def test_messages(screen, state, text):
    assert text in line25(screen, state)


@pytest.mark.parametrize('state, words', [
    ('the list opens', 'REQUEST SUBSTITION'), ('request a substitution, then cancel', 'CANCEL SUB REQUESTED'),
    ('request, no substitutes left', 'NO MORE SUBS'), ('offered: pick off, pick on', 'MAKE SUBSTITUTION'),
])
def test_the_list_legend(state, words):
    assert any(line.startswith(words) for line in (x.lstrip('┘- ') for x in line25('squad', state)))


@pytest.mark.parametrize('state, count', [('opening, then Esc', '9'), ('two substitutes left', '2'),
                                          ('no substitutes left', '0')])
def test_the_substitutes_left(state, count):
    assert CHECK.printed_text(CHECK.captures(RECORDS['team'], state)[0], 10)[:20].strip() == count


def test_continue_when_the_match_is_over():
    over = CHECK.captures(RECORDS['team'], 'the match is over')[0]
    assert 'CONTINUE' in CHECK.printed_text(over, 17)
    assert 'CONTINUE' not in CHECK.printed_text(CHECK.captures(RECORDS['team'], 'opening, then Esc')[0], 17)


def test_the_view_line():
    shown = {s['name']: CHECK.printed_text(s, 25).strip() for s in RECORDS['line']['states']}
    assert shown['n = 0'] == 'turbo' and shown['n = 1'] == '29' and shown['n = 31'] == '-1'
    assert shown['n = 5, key R'].startswith('25') and 'HANG ON' in shown['n = 5, key R']


def test_the_complete_order_is_never_shown():
    last_read = CHECK.captures(RECORDS['order'], 'complete')[-2]
    assert len(last_read['cursor_before']['picked']) == 10


# ---- wrong rules: each a change of the model's text, refused by the comparison with the machine code -----------------
WRONG = [
    ('OUT_BITS = 0x80 | 0x20 | 0x04 | 0x02', 'OUT_BITS = 0x80 | 0x20 | 0x04'),
    ('not 0 < player', 'not 1 < player'),
    ('if keepers > 1:', 'if keepers > 2:'),
    ('if position and fit.count(position) > 3:', 'if position and fit.count(position) > 4:'),
    ('item, side, out, waiting = 3, 1, [], False', 'item, side, out, waiting = 1, 1, [], False'),
    ('side = 1 - side', 'side = side'),
    ("return 'NO MORE SUBS'", "return 'MAKE SUBSTITUTION'"),
    ("return state['mode'] + state['subs'] - state['used']", "return state['subs']"),
    ('return mode + (9, 2)[mode] + ELEVEN', 'return 20'),
    ("if state['subs'] == 0 and player['pos']:", "if state['subs'] == 0:"),
    ('if (first <= ELEVEN) == (row <= ELEVEN):', 'if (first < ELEVEN) == (row < ELEVEN):'),
    ("if place != off and not unavailable(other)", "if not unavailable(other)"),
    ("if squad[off]['status'] & SENT_OFF:", 'if False:'),
    ("state['used'] = 1", "state['subs'] -= 1"),
    ('row, first, message, out = 1, None, None, []', 'row, first, message, out = 2, None, None, []'),
    ('            selection = down(selection)\n        elif', '            pass\n        elif'),
    ('selection = settle(selection, -1)', 'selection = settle(selection, 1)'),
    ("shown = 'turbo' if not number else f'{30 - number}'", "shown = f'{30 - number}'"),
    ('if key == 7 and number < 30:', 'if key == 7:'),
]


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t640_wrong_model')
    exec(compile(MODEL_SOURCE.replace(old, new), 'wrong model', 'exec'), module.__dict__)
    CHECK.observe(('line', 0, None))                    # the module-level machines exist before the cap
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        problems = CHECK.comparison_problems(module)
    except MemoryError:
        problems = ['the wrong rule ran out of memory']
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert problems
