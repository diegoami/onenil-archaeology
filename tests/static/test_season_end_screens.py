"""T630 (F625): the leaving screen, the job offer and the saved-game screens: machine code against the model, the grid records, and each control changed is found."""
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
spec = importlib.util.spec_from_file_location('t630_check', ROOT / 'runs/T630/check.py')
check = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = check
spec.loader.exec_module(check)


@pytest.fixture(scope='module')
def record():
    return json.loads(check.RECORD.read_text())


def grids(part):
    return json.loads(check.GRIDS.path(part).read_text())


def test_the_listing_is_the_one_read(record):
    assert check.listing_problems(record) == []


def test_the_model_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_grid_records_are_what_the_code_draws():
    assert check.grid_problems() == []


def test_the_record_holds(record):
    assert check.record_problems(record) == []


@pytest.mark.parametrize('name', ['01EF:291E', '01EF:3A21', '232A:1194', '24BC:10A4'])
def test_a_changed_listing_line_is_found(record, name):
    first = check.routine_lines(*name.split(':'))[0]

    def read(path):
        return path.read_text().replace(first, first + ' ', 1)
    assert check.listing_problems(record, read) == [f'{name}: the listing changed']


def test_a_changed_record_is_found(record):
    assert check.record_problems({**record, 'machine_sha256': '0' * 64}) != []


def test_a_cell_of_a_stored_screen_written_out_is_found():
    good = grids('leaving')
    changed = copy.deepcopy(good)
    changed['states'][0]['cells'] = [[1, 1, 65, 7]]
    problems = check.grid_problems(['leaving'], lambda path: check.GRIDS.text(changed))
    assert any('a cell of a stored screen is written out' in p for p in problems)


def test_a_changed_grid_cell_is_found():
    changed = grids('offer')
    changed['states'][0]['cells'][0][3] ^= 1
    assert check.grid_problems(['offer'], lambda path: check.GRIDS.text(changed)) == ['offer: the record is not what the machine code draws']


def mutated_model(old, new):
    """The model with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


MUTANTS = [     # each is a wrong reading
    ("return 15 if club in humans else table[level]", "return table[level]"),
    ("if club_byte else 7", "if club_byte else 15"),
    ("text(cells, 1, 1, surname, colour)", "pass"),
    ("at = 52 if announce else 39", "at = 39"),
    ("person(cells, 25, 19, *sender, colour + 128)", "person(cells, 25, 19, *sender, colour)"),
    ("        if key == ESC:\n            return k + 1, True", "        if key in (ESC, RETURN):\n            return k + 1, True"),
    ("if key in (ord('N'), ord('Y'), ord('n'), ord('y')):", "if key in (ESC, ord('N'), ord('Y'), ord('n'), ord('y')):"),
    ("        if said:\n", "        if True:\n"),
    ("if not again and not create:", "if not again:"),
    ("            if not self.ask('try again'):\n                return", "            return"),
    ("                    raise Halted", "                    break"),
    ("        if not self.files:", "        if False:"),
    ("if len(self.files) == 1:", "if False:"),
    ("            if key == RETURN:", "            if key in (RETURN, ESC):"),
    ("        while True:\n            if self.file(True, name):", "        while True:\n            if name not in self.files and self.file(True, name):"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    old_limit = resource.getrlimit(resource.RLIMIT_AS)
    resource.setrlimit(resource.RLIMIT_AS, (mutant_cap(old_limit), old_limit[1]))
    try:
        found = check.comparison_problems(model=mutated_model(old, new)) != []
    except (MemoryError, IndexError):          # a runaway or broken mutant: the rule is found wrong
        found = True
    finally:
        resource.setrlimit(resource.RLIMIT_AS, old_limit)
    assert found
