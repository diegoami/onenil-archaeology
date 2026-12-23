"""T654 (F649): the staff message of `01EF:36E5`: the recorded grids drawn again, the rule against the routines' machine code,
no stored screen's cell written out, and wrong grids and rules refused."""
import copy
import importlib.util
import json
import re
import resource
import sys
from pathlib import Path

import pytest

from mutant_cap import mutant_cap

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t654_test_check', ROOT / 'runs/T654/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)

RECORD = check.latest()
SAMPLE = [c for i, c in enumerate(check.cases_of()) if i % 7 == 0 or c[1] in ((), (205,))]      # the mutants run on a slice
MUTANTS = [
    ('return b + TEXT + a', 'return a + TEXT + b'),
    ("' : hit any key'", "' hit any key'"),
    ('WIDTH = 80', 'WIDTH = 81'),
    ('// 2', '// 3'),
    ('ATTRIBUTE = 3', 'ATTRIBUTE = 4'),
    ('return club_b in humans', 'return club_b not in humans'),
    ('return club_b in humans', 'return club_b == humans[0]'),
    ('return 0, 0, True', 'return 1, 1, True'),
    ('return 1, 0, False', 'return 1, 0, True'),
    ('return 1, 1, True', 'return 1, len(keys), True'),
    ('return 1, 1, True', 'return (2, 2, True) if keys[0] == 205 else (1, 1, True)'),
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
    assert check.comparison_problems() == []


def test_the_message_is_row_25_alone_and_every_key_answers_it():
    for state in RECORD['states']:
        if state['capture'] is None or state['name'] == 'over the manager of the month box':
            continue
        assert state['mask'] == ['.' * 80] * 24 + ['P' * 80], state['name']
    f5 = check.captures(RECORD, 'F5 answers it: no print question')
    assert len(f5) == 1 and f5[0]['key'] == 205 and f5[0]['ends']['returned']
    waiting = check.captures(RECORD, 'no key yet: it waits')
    assert waiting[0]['key'] is None and not waiting[0]['ends']['returned']
    silent = check.captures(RECORD, 'a computer club B: nothing is shown')
    assert [s['capture'] for s in silent] == [None] and silent[0]['ends']['keys_used'] == 0


def test_the_staff_move_after_the_key():
    """While the message waits B still has both; after the key B's assistant word is 0 (`2DDA`, `2E1C`)."""
    state = check.captures(RECORD, 'manager 1 told')[0]
    before, after = state['staff_at_read']['3'], state['ends']['staff_after']['3']
    assert before[1] != 0 and after == [before[0], 0]
    first, second = check.captures(RECORD, 'one pass of 37A6 tells both managers')
    assert 'MADE UP TOWN' in check.printed_text(first, 25) and 'NOWHERE CITY' in check.printed_text(second, 25)
    assert second['staff_at_read']['3'][1] == 0 and second['staff_at_read']['5'][1] != 0


def test_what_stays_around_it_and_what_comes_back():
    """Over the manager of the month box: the rows 1 to 24 are the box's, row 25 is `press any key` again after the key."""
    ds, regions = check.STATES.world(check.ORACLE, leagues=True)
    m = check.machine_of()
    award = m.call('1B55:7164', [], ds, regions, [13])
    box = award['shots'][0]['screen']
    assert 'press any key' in box[3840::2].decode('cp437') and 'MANAGER OF THE MONTH' in box[16 * 160:17 * 160:2].decode('cp437')
    result, origin = check.run_named('over the manager of the month box')
    shot = result['shots'][0]['screen']
    assert shot[:3840] == box[:3840] and shot[3840:] != box[3840:]
    assert result['screen'] == box


def test_it_has_one_caller_and_that_one_has_one():
    code = ''.join(p.read_text() for p in sorted((ROOT / 'static/1-0-exe/code').glob('seg_01EF_*.asm')))
    for target, at in (('36e5', '38A9'), ('37a6', '4EF5')):
        assert re.findall(rf'^([0-9A-F]{{4}}) .*\bcall 0x{target}\b', code, re.M) == [at]


def test_a_wrong_grid_is_refused():
    fresh = json.loads(json.dumps(check.draw(names=['manager 1 told'])))
    kept = {**RECORD, 'stored_screens': [], 'states': check.captures(RECORD, 'manager 1 told')}
    assert check.differences(kept, fresh) == []
    for field, change in (('cells', lambda s: s['cells'][0].__setitem__(2, ord('#'))),
                          ('mask', lambda s: s['mask'].__setitem__(4, 'P' * 80)),
                          ('staff_at_read', lambda s: s['staff_at_read']['3'].__setitem__(1, 0))):
        wrong = copy.deepcopy(kept)
        change(wrong['states'][0])
        assert any(field in x for x in check.differences(wrong, fresh)), field


def test_a_changed_byte_of_the_text_changes_what_is_drawn():
    at = 0x01EF * 16 + 0x36C8 + 3                    # the third character of the pstr `cs:36C8`
    assert bytes([check.ORACLE.BASE.image()[at]]) == b'y'
    fresh = json.loads(json.dumps(check.draw(names=['manager 1 told'], patches=((at, b'Y'),))))
    assert any('cells differs' in x for x in check.differences(RECORD, fresh))


def test_the_stored_screens_are_given_by_digests():
    assert RECORD['stored_screens']
    for screen in RECORD['stored_screens']:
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
