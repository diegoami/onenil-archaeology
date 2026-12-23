"""T628 (F623): the main menu and the season viewer by the current manager's club, as machine code against the model, the drawn grids and the records; each control changed is found."""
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
spec = importlib.util.spec_from_file_location('t628_check', ROOT / 'runs/T628/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


@pytest.fixture(scope='module')
def grids():
    return {s['name']: check.GRIDS.grid(s) for s in check.STATES.GRID_STATES}


@pytest.fixture(scope='module')
def records():
    return json.loads(check.RECORD.read_text()), json.loads(check.GRID_RECORD.read_text())


def test_the_listing_is_the_one_read():
    assert check.listing_problems() == []
    assert check.stub_problems() == []


def test_the_model_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_claims_about_the_drawing_hold(grids):
    assert check.claim_problems(grids) == []


def test_the_records_hold(records):
    assert check.record_problems(*records) == []


def test_a_changed_instruction_is_found():
    name, address, text = next(c for c in check.CITED if c[1] == '1C2E')
    changed = [(n, a, 'nop' if a == address and n == name else t) for n, a, t in check.CITED]
    assert check.listing_problems(cited=changed) == [f'{name} {address}: {text!r} is not \'nop\'']


@pytest.mark.parametrize('routine', ['1B52', '14E2', '2EFA'])
def test_a_changed_routine_is_found(routine):
    key = next(k for k in check.PINS if k[1] == routine)
    name, _, count = check.PINS[key]
    assert check.listing_problems(pins={**check.PINS, key: (name, '0' * 64, count)}) == [f'{key[0]}:{routine} in {name} changed']


def test_a_stub_that_pops_otherwise_is_found():
    seg, off, _, near, params, extra = check.ORACLE.STUBS['345A']
    assert check.stub_problems({'345A': (seg, off, 2, near, params, extra)}) == ['345A: the routine returns [\'retf 4\'], the stub retf 2']


def mutated_model(old, new):
    """The model with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


MUTANTS = [     # each is a wrong reading of the menu
    ("if key in (0x54, 0x74) and club:", "if key in (0x54, 0x74):"),
    ("return row, turn, [('CBF0', 1)] if club else []", "return row, turn, [('CBF0', 1)]"),
    ("        if not club:\n            return row, turn, []\n", ""),
    ("return row, turn, [('3524',)] if club else []", "return row, turn, [('3524',)]"),
    ("row, key = 3, 2", "key = 2"),
    ("if row == 2 and turn != 2:", "if False:"),
    ("return BOTTOM_WITH_CLUB if s['club'] else BOTTOM_WITHOUT", "return BOTTOM_WITH_CLUB"),
    ("    if s['offer']:", "    if not s['offer']:"),
    ("    if not s['club']:\n        return head", "    if False:\n        return head"),
    ("return level + 1 if club else 1", "return level + 1 if club else 0"),
    ("return [FIRST_CALL[row_routine]] if club else []", "return [FIRST_CALL[row_routine]]"),
    ("return 0 if viewer_flag or own == chosen or not own else 2", "return 0 if viewer_flag or own == chosen else 2"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new)) != []
    except MemoryError:                     # a runaway mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found


def cell_changed(grid, row, col, code=65, mark='P'):
    out = copy.deepcopy(grid)
    out['cells'] = [c for c in out['cells'] if c[:2] != [row, col]] + [[row, col, code, 7]]
    line = out['mask'][row - 1]
    out['mask'][row - 1] = line[:col - 1] + mark + line[col:]
    return out


@pytest.mark.parametrize('name,row,col', [('main menu without a club, no offer', 7, 5), ('main menu without a club, no offer', 30 - 16, 30), ('main menu with a club', 9, 60),
                                          ('main menu without a club, an offer', 15, 29), ('viewer without a club', 9, 5)])
def test_a_grid_drawn_otherwise_is_found(grids, name, row, col):
    assert check.claim_problems({**grids, name: cell_changed(grids[name], row, col)}) != []


def test_a_changed_key_record_is_found(records):
    record = copy.deepcopy(records[0])
    record['keys'][0]['without']['calls'] = [['966F', 0]]
    assert check.record_problems(record, records[1]) == ['the record\'s keys differs']


def test_a_changed_grid_record_is_found(records):
    grid_record = copy.deepcopy(records[1])
    grid_record['states'][0]['cells'][0][3] ^= 1
    assert check.record_problems(records[0], grid_record) == ['the grid record differs from what the routines draw']


def test_the_grid_record_holds_no_stored_cell(records):
    """A cell is written out only when something printed it: a `C` or `P` cell has a code, an `A` cell none, and no other mark has an entry."""
    for state in records[1]['states']:
        marked = {(r + 1, c + 1): m for r, line in enumerate(state['mask']) for c, m in enumerate(line) if m in 'PCA'}
        assert {(r, c) for r, c, _, _ in state['cells']} == set(marked)
        assert all((code is None) == (marked[r, c] == 'A') for r, c, code, _ in state['cells'])
