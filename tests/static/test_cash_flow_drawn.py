"""T648 (F643): the cash-flow statement as drawn: its cells and attributes, how a number is written, what each key does from both ways in, that no stored screen's cell is written out, and that the checker refuses a
changed record, listing byte or rule."""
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
spec = importlib.util.spec_from_file_location('t648_check_under_test', ROOT / 'runs/T648/check.py')
CHECK = importlib.util.module_from_spec(spec)
spec.loader.exec_module(CHECK)
RECORD = CHECK.latest()
CALLERS = json.loads(CHECK.callers_path().read_text())
LEFT = {'gate': 6, 'prize': 8, 'tv': 10, 'radio': 12, 'sold': 14, 'sponsor': 16, 'handout': 18, 'total_in': 20}
RIGHT = {'salaries': 4, 'bonuses': 6, 'staff': 8, 'ground': 10, 'bought': 12, 'contracts': 14, 'interest': 16, 'sundries': 18, 'total_out': 20}
_FRESH = []


def fresh():
    if not _FRESH:
        _FRESH.append(json.loads(json.dumps(CHECK.draw())))
    return _FRESH[0]


def of(state):
    return CHECK.reads(RECORD, state)


def world(state):
    return CHECK.STATES.world(**RECORD['states'][state]['world'])


def cells(capture, row, first=1, last=80):
    return [c for c in capture['cells'] if c[0] == row and first <= c[1] <= last]


def written(capture, row, end):
    """The number printed to end on column `end`: digits and minus every second column, commas between."""
    by = {c[1]: (c[2], c[3]) for c in cells(capture, row)}
    out, column, attributes = '', end, set()
    while column in by:
        out = chr(by[column][0]) + out
        attributes.add(by[column][1])
        column -= 2
        if column + 1 in by and by[column + 1][0] == ord(','):
            assert by[column + 1][1] == 7 and column in by
            out = ',' + out
    return out, attributes


def shown(state, field):
    w = world(state)
    fields = w['fields'][w['manager']]
    value = fields.get(field, 0)
    return f'{value:,}'


def test_the_record_is_drawn_again():
    assert CHECK.differences(RECORD, fresh()) == []


def test_the_pinned_bytes_are_the_listings():
    assert CHECK.pin_problems() == []


def test_a_changed_listing_byte_is_seen(monkeypatch):
    real = CHECK.ORACLE.BASE.image

    def changed():
        code = dict(real())
        code[0x1B55 * 16 + 0x38EF + 100] ^= 1
        return code
    monkeypatch.setattr(CHECK.ORACLE.BASE, 'image', changed)
    assert CHECK.pin_problems() == ['the bytes of 1B55:38EF differ']


@pytest.mark.parametrize('state', ['the ordinary statement', 'every number 0', 'every number -1', 'one number of each width', 'one negative number of each width',
                                   'every number at the top of 32 bits', 'every number at the bottom of 32 bits', 'numbers around a comma', 'the second manager'])
def test_every_field_is_printed_in_its_row_ending_on_its_column(state):
    shot = of(state)[0]
    for field, row in LEFT.items():
        assert written(shot, row, 38) == (shown(state, field), {0x70}), field
    for field, row in RIGHT.items():
        assert written(shot, row, 79) == (shown(state, field), {0x40}), field
    assert written(shot, 23, 38) == (shown(state, 'funds'), {0x50})
    assert written(shot, 23, 79)[1] == {0x50}
    assert {c[0] for c in shot['cells']} == {2, 23} | set(LEFT.values()) | set(RIGHT.values())


def test_the_widest_numbers_reach_columns_18_and_59():
    shot = of('every number at the bottom of 32 bits')[0]
    assert written(shot, 6, 38)[0] == '-2,147,483,648'
    assert min(c[1] for c in cells(shot, 6)) == 18 and min(c[1] for c in cells(shot, 6, 41)) == 59
    assert written(shot, 8, 79)[0] == '0'                      # the staff word holds 16 bits: 0 of -2**31


@pytest.mark.parametrize('state, text', [('the ordinary statement', '820,000'), ('a negative overdraft', '-3,160,000'), ('the largest overdraft', '4,460,000'), ('every number 0', '820,000')])
def test_the_overdraft_ends_on_column_79(state, text):
    assert written(of(state)[0], 23, 79)[0] == text


@pytest.mark.parametrize('state', ['the ordinary statement', 'a short club name', 'a club name of 15 letters', 'a club of league 0', 'a club of league 4'])
def test_the_clubs_name_is_white_over_fifteen_dashes(state):
    shot = of(state)[0]
    name = world(state)['name']
    assert CHECK.printed_text(shot, 2)[20:35] == name + '-' * (15 - len(name))
    assert [c[3] for c in cells(shot, 2)] == [15] * len(name) + [9] * (15 - len(name)) and [c[1] for c in cells(shot, 2)] == list(range(21, 36))


def test_the_statement_is_one_stored_screen_and_the_printed_cells():
    for screen in RECORD['screens']:
        marks = ''.join(screen['mask'])
        assert len(screen['mask']) == 25 and len(marks) == 2000 and set(marks) <= set('abP.')
        assert len(screen['cells']) == marks.count('P')
    shot = of('the ordinary statement')[0]
    assert shot['screens'] == {'a': 0x7CC4} and set(''.join(shot['mask'])) == {'a', 'P'}


@pytest.mark.parametrize('state', ['a manager without a club', 'the second manager without a club'])
def test_without_a_club_nothing_is_drawn_and_no_key_is_read(state):
    record = RECORD['states'][state]
    assert record['reads'] == [] and record['returned'] and record['left']['fields'] == {}
    assert set(''.join(CHECK.final(RECORD, state)['mask'])) == {'.'}


@pytest.mark.parametrize('name', list(CHECK.STATES.EVERY_KEY))
def test_every_key_leaves_the_statement(name):
    state = RECORD['states'][f'key {name}']
    assert state['reads'][0]['key'] == CHECK.STATES.EVERY_KEY[name]
    if name != 'Insert':
        assert len(state['reads']) == 1 and state['returned'] and state['left']['fields'] == {}


def test_insert_and_not_return_opens_the_stadium_work():
    assert CHECK.STATES.RETURN == 2 and CHECK.STATES.INSERT == 13
    assert len(of('key Return')) == 1
    assert of('key Insert')[1]['screens']['b'] == 0x331E
    assert len(of('work in progress, key Return')) == 1
    message = of('work in progress, Insert')[1]
    assert CHECK.printed_text(message, 25).strip() == 'Your stadium will be ready in 4 weeks : hit any key'
    listing = (ROOT / 'static/1-0-exe/code/seg_1B55_05.asm').read_text().splitlines()
    for at in ('2E38', '2E7B'):
        line, = [row for row in listing if row.startswith(at)]
        assert line.endswith('cmp byte ptr [0xde88], 0xd')


@pytest.mark.parametrize('state, work', [('key Return', None), ('work in progress, key Return', 4), ('work in progress, key Esc', 4), ('work in progress, key a letter', 4), ('F5 then n with work in progress', 4)])
def test_leaving_counts_down_a_week_of_work(state, work):
    assert RECORD['states'][state]['left']['fields'].get('work') == work


def test_the_last_week_shows_the_notice_until_esc_and_adds_the_seats():
    state = 'the last week of work, only Esc leaves the notice'
    record = RECORD['states'][state]
    reads = of(state)
    assert [r['key'] for r in reads] == [13, 2, 13, 120, 1]
    assert all(r['screens']['b'] == 0x32DA for r in reads[1:]) and record['returned']
    assert record['left'] == {'fields': {'work': 0, 'seats': 0}, 'capacity': 60}
    assert CHECK.printed_text(reads[1], 25).rstrip() == 'J JO INVENT' and {c[3] for c in cells(reads[1], 25)} == {15}
    assert RECORD['states']['the last week of work, capacity past a byte']['left']['capacity'] == (40 + 250) % 256


def test_row_25_after_the_messages():
    def last_row(state):
        screen = CHECK.final(RECORD, state)
        return screen['mask'][24], cells(screen, 25)
    assert set(last_row('work in progress, Insert')[0]) == {'a'}
    assert set(last_row('the last week of work, key Return')[0]) == {'a'}
    # the print question saves row 25 again, so what is restored is the notice's row
    assert 'b' in last_row('the last week of work, F5 then n in the notice')[0]
    # the message after a purchase saves the purchase's row, and that is what stays
    assert 'b' in last_row('Insert, then Return buys')[0]


@pytest.mark.parametrize('state, text', [('Insert, the stadium is full', "Your stadium is as big as it's going to get!!"), ('Insert, the stadium is past full', "Your stadium is as big as it's going to get!!"),
                                         ('Insert, no money', "You don't have enough money"), ('Insert, money for nothing more, to the pound', "You don't have enough money")])
def test_the_refusals(state, text):
    record = RECORD['states'][state]
    assert CHECK.printed_text(of(state)[1], 25).strip() == f'{text} : hit any key'
    assert record['returned'] and record['left']['fields'] == {}


def test_the_purchase_row_and_its_keys():
    state = 'Insert, the arrows and Home and End'
    reads = of(state)
    # the key given at each read and the thousands of seats shown when it was read
    offered = [r['seats_offered'] for r in reads[1:]]
    most = max(offered)
    assert most == 5 and offered == [1, 2, 1, most, most - 1, most, 1, most, 1, most, 1, 1]
    for read in reads[1:]:
        count = read['seats_offered']
        row = CHECK.printed_text(read, 25)
        assert row[15:].startswith(f'{count * 1000:,}') and row[41:].startswith(f'{count * 500000:,}')
        assert {c[3] for c in cells(read, 25)} == {0x0B} and read['screens']['b'] == 0x331E
    assert RECORD['states'][state]['left']['fields'] == {}


def test_return_buys():
    assert RECORD['states']['Insert, then Return buys']['left']['fields'] == {'seats': 1, 'work': 29, 'funds': 382027 - 500000, 'ground': 504200, 'total_out': 988741}
    assert RECORD['states']['Insert, then Esc']['left']['fields'] == {}
    assert RECORD['states']['Insert, End, then buy the whole stadium']['left']['fields']['seats'] == 150
    bought = of('Insert, then Return buys')[-1]
    assert CHECK.printed_text(bought, 25).strip() == 'Ok...improvements will take a few months : hit any key'


def test_the_print_question():
    asked = of('F5, other keys leave the question standing')
    assert len({r['screen'] for r in asked[1:-1]}) == 1 and CHECK.printed_text(asked[1], 25).count('? (Y/N)') == 1
    assert [c[3] for c in cells(asked[1], 25) if c[3] != 3] == [0x87, 0x87]
    for state in ('F5 then n', 'F5 then N', 'F5 then Esc'):
        assert RECORD['states'][state]['returned'] and RECORD['states'][state]['printed_bytes'] == 0
    for state in ('F5 then y, then a key', 'F5 then Y, then a key'):
        assert RECORD['states'][state]['printed_bytes'] == 1971 and len(of(state)) == 3
    assert not RECORD['states']['F5 then y then Insert']['left']['fields']


def test_both_ways_in_count_down_a_week():
    assert CHECK.call_sites() == ['0006:1E78', '06E8:0891']
    assert CHECK.caller_problems() == []
    for name, case in CALLERS['cases'].items():
        before, after = case['work_before'], case['work_after']
        if 'without a club' in name and name.startswith('menu'):
            assert case['statement_keys'] == [] and after == before
            continue
        views = {'menu row 18, opened three times': 3}.get(name, 1)
        assert after['1'] == max(before['1'] - views, 0), name
        assert after['2'] == (before['2'] - 1 if name == 'week, two managers, both with work' else before['2']), name
    assert CALLERS['cases']['week, the last week of work']['capacity'] == CALLERS['cases']['menu row 18, the last week of work']['capacity'] == 60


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


def _a_key(record):
    record['states']['key Esc']['reads'][0]['key'] += 1


def _a_field(record):
    record['states']['Insert, then Return buys']['left']['fields']['work'] += 1


def _an_ending(record):
    record['states']['key Esc']['returned'] = False


def _a_digest(record):
    record['stored_screens'][0]['cells_sha256'] = '0' * 64


def _a_dropped_state(record):
    del record['states']['key Esc']


@pytest.mark.parametrize('change', [_a_printed_cell, _an_attribute, _a_key, _a_field, _an_ending, _a_digest, _a_dropped_state])
def test_a_changed_record_is_refused(change):
    wrong = copy.deepcopy(RECORD)
    change(wrong)
    assert CHECK.differences(wrong, fresh())


def test_the_model_is_the_machine_codes():
    assert CHECK.comparison_problems() == []


def test_the_number_printer_is_the_models():
    assert CHECK.number_problems() == []


MODEL_SOURCE = (ROOT / 'runs/T648/model.py').read_text()
WRONG = [
    ("for character in reversed(f'{value:,}'):", "for character in reversed(f'{value}'):"),
    ('            column -= 2', '            column -= 1'),
    ('grid[row, column + 1] = (ord(character), COMMA)', 'grid[row, column + 1] = (ord(character), attribute)'),
    ('return int(total / 2) * 20000', 'return total // 2 * 20000'),
    ('OWN)     # the club', 'BARE)     # the club'),
    ('            return 0\n', '            continue\n'),
    ('        elif key == INSERT:\n            screen.message', '        elif key == RETURN:\n            screen.message'),
    ('        fields[\'work\'] -= 1\n', '        fields[\'work\'] -= key == INSERT\n'),
    ('            while screen.read() != ESC:\n                pass\n', '            screen.read()\n'),
    ('<= -overdraft(world)', '< -overdraft(world)'),
    ('        return count + 1 if count < most else 1', '        return min(count + 1, most)'),
    ('    screen.shown = {**screen.shown, **screen.saved}\n', ''),
]


@pytest.mark.parametrize('old, new', WRONG, ids=[f'rule {i}' for i in range(len(WRONG))])
def test_a_wrong_rule_is_refused(old, new):
    assert MODEL_SOURCE.count(old) == 1
    module = types.ModuleType('t648_wrong_model')
    source = MODEL_SOURCE.replace(old, new)
    exec(compile(source, 'wrong model', 'exec'), module.__dict__)
    CHECK.machine()                                      # the module-level machine exists before the cap
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        problems = CHECK.comparison_problems(module)
        if not problems:
            problems = CHECK.number_problems(module)
    except MemoryError:
        problems = ['the wrong rule ran out of memory']
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert problems
