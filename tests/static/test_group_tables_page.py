"""T264 (F259): the European Cup group tables page `01EF:487C` (`47EE`, `44D1`, `06E8:0000`): the listing, the table, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t264_check", ROOT / "runs/T264/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(160)] + [named[1:] for named in check.NAMED + check.EXTRA]


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the table

def test_the_listing_holds_every_pinned_routine_and_cited_instruction():
    assert check.listing_problems() == []


@pytest.mark.parametrize('key', sorted(check.PINS))
def test_a_changed_routine_is_found(key):
    name = check.PINS[key][0]
    lines = check.read_listing(name).splitlines()
    head = next(i for i, l in enumerate(lines) if l.startswith(f'; ---- routine {key[0]}:{key[1]}'))
    body = next(i for i in range(head + 1, len(lines)) if lines[i][:4].isalnum() and lines[i][4:6] == '  ')
    lines[body] = lines[body][:6] + ('00' if lines[body][6:8] != '00' else '01') + lines[body][8:]
    problems = check.listing_problems(read=lambda n: '\n'.join(lines) if n == name else check.read_listing(n))
    assert problems == [f'{key[0]}:{key[1]} in {name} changed']


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('01EF', '9999'): ('seg_01EF_07.asm', '0', 1)}, cited=[]) == ['01EF:9999 is not in seg_01EF_07.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_table_holds():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert len(check.table_problems(raw=bytes([17, 9]))) == 2
    assert check.table_problems(model=mutated_model("ROW_A, ROW_B = 8, 17", "ROW_A, ROW_B = 8, 18")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_pages_hold():
    assert check.named_problems() == []


def test_the_first_club_of_the_group_a_decides_both_tables():
    """`47EE` tests `DS:DCA6` for the two groups: a group B whose own first club is 0 is still drawn, and no table at all when `DS:DCA6` is 0."""
    by_claim = {c['claim']: c for c in RECORD['cases']}
    empty = by_claim['the first club 0 leaves both group tables empty (the test is on DS:DCA6 for the two groups)']
    assert [e for e in empty['events'] if e[0] == 'name'] == []
    drawn = by_claim['the group B is drawn though its own first club is 0']
    assert [e[2] for e in drawn['events'] if e[0] == 'name'] == [8, 9, 10, 11, 17, 18, 19, 20]


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("STORED_PAGE, STORED_PROMPT = 0x5666, 0x4EDA", "STORED_PAGE, STORED_PROMPT = 0x5667, 0x4EDA"),
    ("STORED_PAGE, STORED_PROMPT = 0x5666, 0x4EDA", "STORED_PAGE, STORED_PROMPT = 0x5666, 0x4EDB"),
    ("ROW_A, ROW_B = 8, 17", "ROW_A, ROW_B = 9, 17"),
    ("ROW_A, ROW_B = 8, 17", "ROW_A, ROW_B = 8, 16"),
    ("NAME_COLUMN = 7", "NAME_COLUMN = 8"),
    ("(0, 1, 26), (2, 1, 31)", "(0, 1, 27), (2, 1, 31)"),
    ("(2, 1, 31), (4, 1, 36)", "(3, 1, 31), (4, 1, 36)"),
    ("(4, 1, 36), (6, 1, 41)", "(4, 1, 37), (6, 1, 41)"),
    ("(6, 1, 41), (3, 1, 46)", "(6, 1, 41), (5, 1, 46)"),
    ("(3, 1, 46), (5, 1, 51)", "(3, 1, 47), (5, 1, 51)"),
    ("(5, 1, 51), (7, 1, 56)", "(5, 1, 51), (7, 1, 57)"),
    ("(7, 1, 56), (8, 2, 62)", "(7, 1, 56), (8, 1, 62)"),
    ("(8, 2, 62), (10, 2, 68)", "(8, 2, 63), (10, 2, 68)"),
    ("(10, 2, 68), (1, 1, 74)", "(10, 1, 68), (1, 1, 74)"),
    ("(10, 2, 68), (1, 1, 74)", "(10, 2, 68), (1, 1, 75)"),
    ("(1, 1, 74)]", "(0, 1, 74)]"),
    ("INSERT = 0xD", "INSERT = 0xE"),
    ("record[offset] + 256 * record[offset + 1] if size == 2", "record[offset] + 255 * record[offset + 1] if size == 2"),
    ("record[offset] + 256 * record[offset + 1] if size == 2", "record[offset + 1] + 256 * record[offset] if size == 2"),
    ("events.append(('cell', row_number & 0xFF, column))", "events.append(('cell', row_number & 0x7F, column))"),
    ("row_number = ROW_A if group_number == 1 else ROW_B", "row_number = ROW_A if group_number == 5 else ROW_B"),
    ("if clubs[0] == 0:", "if clubs[group_number - 1] == 0:"),
    ("if clubs[0] == 0:", "if clubs[1] == 0:"),
    ("for k in range(group_number, group_number + 4):", "for k in range(group_number, group_number + 3):"),
    ("for k in range(group_number, group_number + 4):", "for k in range(group_number - 1, group_number + 3):"),
    ("position = orders[k - 1]", "position = orders[k]"),
    ("records[12 * position:]", "records[12 * position - 12:]"),
    ("base if position == 0 else clubs[position - 1]", "clubs[position - 1]"),
    ("base if position == 0 else clubs[position - 1]", "base if position == 0 else clubs[position]"),
    ("row_number += 1", "row_number += 2"),
    ("group(events, 1, clubs, orders, records, base)\n        group(events, 5, clubs, orders, records, base)", "group(events, 5, clubs, orders, records, base)\n        group(events, 1, clubs, orders, records, base)"),
    ("if flag != 0:\n            events.append(('screen', STORED_PROMPT))", "if flag == 0:\n            events.append(('screen', STORED_PROMPT))"),
    ("events.append(('copy',))\n        if flag == 0:", "events.append(('copy',))\n        if flag != 0:"),
    ("if next(keys) != INSERT:", "if next(keys) == INSERT:"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['events'][1][1] += 1
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
