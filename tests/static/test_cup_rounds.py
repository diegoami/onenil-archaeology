"""T262 (F257): the cup pages' round lists `06E8:14E6` and the first pages `15E2`, `1615`: the listing, the rule against the routines' machine code, the record."""
import copy
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t262_check", ROOT / "runs/T262/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(55)
    return [check.random_case(rng) for _ in range(160)] + [(w, a, o, c, k) for _, w, a, o, c, k in check.NAMED]


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing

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
    assert check.listing_problems(pins={('06E8', '9999'): ('seg_06E8_02.asm', '0', 1)}, cited=[]) == ['06E8:9999 is not in seg_06E8_02.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_pages_hold():
    assert check.named_problems() == []


def test_a_wrong_named_page_is_found():
    assert check.named_problems(model=mutated_model("HOME = 1 ", "HOME = 2 ")) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("events = [('clear', 0, 1, 80, 1, 24), ('label', kind, week), ('text', 7, 2, 1)]", "events = [('clear', 0, 1, 80, 1, 23), ('label', kind, week), ('text', 7, 2, 1)]"),
    ("events = [('clear', 0, 1, 80, 1, 24), ('label', kind, week), ('text', 7, 2, 1)]", "events = [('clear', 0, 1, 79, 1, 24), ('label', kind, week), ('text', 7, 2, 1)]"),
    ("events = [('clear', 0, 1, 80, 1, 24), ('label', kind, week), ('text', 7, 2, 1)]", "events = [('clear', 0, 1, 80, 1, 24), ('label', week, kind), ('text', 7, 2, 1)]"),
    ("('text', 7, 2, 1)]", "('text', 7, 1, 2)]"),
    ("('text', 7, 2, 1)]", "('text', 6, 2, 1)]"),
    ("FIRST_ROW, FIRST_COLUMN = 5, 0x13", "FIRST_ROW, FIRST_COLUMN = 4, 0x13"),
    ("FIRST_ROW, FIRST_COLUMN = 5, 0x13", "FIRST_ROW, FIRST_COLUMN = 5, 0x14"),
    ("LAST_ROW, SECOND_COLUMN = 0x15, 0x3B", "LAST_ROW, SECOND_COLUMN = 0x16, 0x3B"),
    ("LAST_ROW, SECOND_COLUMN = 0x15, 0x3B", "LAST_ROW, SECOND_COLUMN = 0x15, 0x3C"),
    ("HOME = 1 ", "HOME = 2 "),
    ("entry[1] != 0 and", "entry[1] == 0 and"),
    ("if entry and", "if not entry and"),
    ("entry[2] & 0xF == HOME", "entry[2] & 0x7 == HOME"),
    ("entry[2] & 0xF == HOME", "entry[2] & 0xFF == HOME"),
    ("and entry[0] == kind:", "and entry[0] != kind:"),
    ("if row > LAST_ROW:", "if row >= LAST_ROW:"),
    ("row, column = 6, SECOND_COLUMN", "row, column = 7, SECOND_COLUMN"),
    ("row += 1\n            if row", "row += 2\n            if row"),
    ("events.append(('line', club, week, row, column))", "events.append(('line', club, week, column, row))"),
    ("            if flag:\n                events.append(('second'", "            if not flag:\n                events.append(('second'"),
    ("events.append(('second', club, week, flag, row, column))", "events.append(('second', club, week, 0, row, column))"),
    ("events.append(('copy',))                         ", "pass                         "),
    ("events += round_list(value, 0, kind, order, calendar)", "events += round_list(value, 1, kind, order, calendar)"),
    ("events = [('screen', SCREEN)] if flag else []\n    events += round_list(value", "events = []\n    events += round_list(value"),
    ("SCREEN = 0x4EF4 ", "SCREEN = 0x4EF5 "),
    ("    if flag:\n        next(keys)", "    if not flag:\n        next(keys)"),
    ("events += round_list(10, 12, kind, order, calendar)", "events += round_list(11, 12, kind, order, calendar)"),
    ("events += round_list(10, 12, kind, order, calendar)", "events += round_list(10, 13, kind, order, calendar)"),
    ("        if not flag:\n            return events", "        if flag:\n            return events"),
    ("if next(keys) != 0xD:", "if next(keys) == 0xD:"),
    ("if next(keys) != 0xD:", "if next(keys) != 0xE:"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['events'].pop()
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the cases differ in number']


def test_the_record_holds_the_second_column_and_the_second_leg():
    lines = {c['claim']: [e for e in c['events'] if e[0] == 'line'] for c in RECORD['cases']}
    assert [e[3:] for e in lines['past the 16th tie the list goes on from the row 6 in the column 59']][14:18] == [[20, 19], [21, 19], [6, 59], [7, 59]]
    second = next(c for c in RECORD['cases'] if c['claim'].startswith('the European cups'))
    assert [e for e in second['events'] if e[0] == 'second'][0][1:] == [5, 10, 12, 6, 19]


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T262 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
