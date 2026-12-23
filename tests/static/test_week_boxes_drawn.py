"""T653 (F648): the week's boxes and questions: the recorded grids drawn again, the key rule against the routines' machine
code, no stored screen's cell written out, and wrong grids and rules refused."""
import copy
import importlib.util
import json
import resource
import sys
from pathlib import Path

import pytest

from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t653_test_check', ROOT / 'runs/T653/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

RECORDS = {name: check.latest(name) for name in check.NAMED}
# every code of each box's own sweep that does something, its neighbours, and a slice of everything else
CODES = {0, 1, 2, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 32, 78, 89, 110, 121, 204, 205, 206}
ALL = check.cases_of()
SAMPLE = [c for i, c in enumerate(ALL) if i % 41 == 0 or (len(c[2]) == 1 and c[2][0] in CODES) or (c[2][:1] in ([205], [ord('n')], [9], [10], [13]) and len(c[2]) > 1 and c[2][1] in CODES)
          or (c[0] == 'youth' and len(c[2]) > 3 and c[2][-2:] == [2, ord('x')])]

MUTANTS = [
    ('return 1 if code == 255 else code + 1', 'return code + 1'),
    ('if key in (5, 8):', 'if key in (6, 8):'),
    ("NO = (ord('N'), ord('n'), ESC)", "NO = (ord('N'), ord('n'), RETURN)"),
    ("return ('overrules', None, page, code) if debt else", "return ('overrules', None, page, code) if not debt else"),
    ("return None, 'sold', page, code\n    if phase == 'offer':", "return phase, None, page, code\n    if phase == 'offer':"),
    ('return phase, None, 0, code', 'return phase, None, page, code'),
    ('(None, \'closed\', page, code) if key == ESC', '(None, \'closed\', page, code) if key != ESC'),
    ("return ('not enough' if code < demand else 'signed')", "return ('not enough' if code <= demand else 'signed')"),
    ("return phase not in ('overrules', 'not enough')", 'return True'),
    ('key = 0 ', 'key = INSERT '),
]


def mutated_model(old, new):
    source = (check.HERE / 'model.py').read_text()
    assert source.count(old) == 1, old
    module = type(sys)('mutant')
    exec(compile(source.replace(old, new), 'mutant', 'exec'), module.__dict__)
    return module


def test_the_records_are_what_the_listings_draw():
    assert check.records_problems() == []


def test_no_stored_screen_cell_is_written_out():
    assert check.leak_problems() == []


def test_the_machine_and_the_rule_agree():
    assert check.comparison_problems(cases=SAMPLE) == []


def test_the_contract_dialog_is_named_and_not_recorded_again():
    dialog = [s for s in RECORDS['season']['states'] if s['phase'] == 'contract']
    assert dialog and all(s['recorded_in'] == 'F624' and 'cells' not in s and 'mask' not in s for s in dialog)


def test_the_boxes_write_the_whole_screen_and_the_debt_notice_row_25_alone():
    for name in ('offer', 'youth', 'season'):
        for s in RECORDS[name]['states']:
            if s['phase'] not in ('contract', 'print?'):
                assert not any('.' in line for line in s['mask']), (s['name'], s['capture'])
    for s in RECORDS['debt']['states']:
        if s['phase'] == 'debt':
            assert s['mask'][:24] == ['.' * 80] * 24 and '.' not in s['mask'][24]


def test_row_25_is_given_back_after_the_debt_notice():
    routine, words, ds, regions, near, frame = check.STATES.build(check.ORACLE, 'debt', **check.WORLDS['debt'])
    before = bytes(range(33, 113)) + bytes(80)
    before = bytes(b for pair in zip(before[:80], [0x1F] * 80) for b in pair)
    screen = bytearray(regions['screen'])
    screen[24 * 160:25 * 160] = before
    result = check.machine_of(True).call(routine, words, ds, {**regions, 'screen': bytes(screen)}, [1], near=near, frame=frame)
    assert result['returned'] and result['final'][0][24 * 160:25 * 160] == before


@pytest.mark.parametrize('world', [{'age': 17}, {'mark': 2}], ids=['17 or less', 'already listed'])
def test_no_notice_when_no_player_is_newly_listed(world):
    result = check.run('debt', {**check.WORLDS['debt'], **world}, [1])
    assert result['returned'] and result['shots'] == []


def test_a_computer_list_shows_no_box_at_the_season_end():
    for box in ('keep', 'retired'):
        result = check.run(box, {**check.WORLDS[box], 'flag': 0}, [1])
        assert result['returned'] and result['shots'] == []


def test_the_ages_of_the_three_season_boxes():
    """`a` is the age after the season's year is added, `r` the row's byte 2."""
    def shown(age, limit, mark=1):
        result = check.run('keep', {'age': age, 'limit': limit, 'mark': mark}, [])
        return check.phases(result['shots'])

    assert shown(28, 25) == ['keep'] and shown(29, 25) == ['retiring'] and shown(30, 25) == ['retired']
    assert shown(16, 30) == [] and shown(17, 30) == ['keep'] and shown(20, 30, mark=0) == []


def test_a_wrong_grid_is_refused():
    record = RECORDS['offer']
    wrong = copy.deepcopy(record)
    wrong['states'][0]['cells'][0][2] ^= 1
    assert check.differences(wrong, json.loads(json.dumps(check.draw('offer', names=['contract: no'])))) != []
    moved = copy.deepcopy(record)
    moved['states'][0]['mask'][4] = '.' + moved['states'][0]['mask'][4][1:]
    assert any('mask' in x for x in check.differences(moved, record))


def test_a_changed_instruction_changes_what_is_drawn():
    at = 0x06E8 * 16 + 0x3847 + 0      # `36EA` pushes the sum before the number printer: the low word's local moved by two
    code = check.ORACLE.image()
    assert bytes(code[at + i] for i in range(3)) == bytes([0xFF, 0x76, 0xF8])
    record = RECORDS['offer']
    fresh = json.loads(json.dumps(check.draw('offer', names=['contract: no'], patches=((at + 2, bytes([0xF6])),))))
    assert any('cells differs' in x for x in check.differences(record, fresh))


def test_the_stored_screens_are_given_by_digests():
    for record in RECORDS.values():
        for screen in record['stored_screens']:
            assert set(screen) == {'ds', 'length', 'bytes_sha256', 'cells', 'cells_sha256'}
            assert screen == check.stored_screen(screen['ds'])


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new), cases=SAMPLE) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found
