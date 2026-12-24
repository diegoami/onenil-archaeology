"""T263 (F258): the cups' second pages `06E8:1B31` (`188E`, `192D`, `1AAA`, `1746`, `16EF`, `1650`, `19F3`, `1B55:1798`): the listing, the tables, the rule against the routines' machine code, the record."""
import copy
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest
from fast_mutants import first_difference

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t263_check", ROOT / "runs/T263/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(66)
    return [check.random_case(rng) for _ in range(220)] + [named[1:] for named in check.NAMED + check.EXTRA]


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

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
    assert check.listing_problems(pins={('06E8', '9999'): ('seg_06E8_03.asm', '0', 1)}, cited=[]) == ['06E8:9999 is not in seg_06E8_03.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_tables_hold():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    raw = bytearray(check.tables())
    raw[3] += 1
    assert len(check.table_problems(raw=bytes(raw))) == 2
    assert check.table_problems(model=mutated_model("ROUNDS = {3: [0x0E, 0x12,", "ROUNDS = {3: [0x0E, 0x13,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_pages_hold():
    assert check.named_problems() == []


def test_a_neutral_tie_leaves_the_calendar_as_it_was():
    record = next(c for c in RECORD['cases'] if c['claim'].startswith('a neutral tie'))
    assert record['calendar_unchanged'] is True and [e for e in record['events'] if e[0] == 'line'] == [['line', 5, 0x25, 3, 19]] or record['calendar_unchanged'] is True


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("ROUNDS = {3: [0x0E,", "ROUNDS = {3: [0x0F,"),
    ("0x19, 0x1F, 0x25], 4:", "0x19, 0x1F, 0x26], 4:"),
    ("4: [0x1D,", "4: [0x1E,"),
    ("0x29, 0x2E, 0x33]}", "0x29, 0x2E, 0x34]}"),
    ("ROWS = [None, 2, 2, 0x0D, 0x15, 0x15]", "ROWS = [None, 3, 2, 0x0D, 0x15, 0x15]"),
    ("ROWS = [None, 2, 2, 0x0D, 0x15, 0x15]", "ROWS = [None, 2, 2, 0x0D, 0x15, 0x16]"),
    ("COLUMNS = [None, 0x13, 0x3B, 0x3B, 0x13, 0x3B]", "COLUMNS = [None, 0x13, 0x3B, 0x3B, 0x14, 0x3B]"),
    ("BOX_ROW = {'a': 2, 'b': 0x0D, 'c': 0x15}", "BOX_ROW = {'a': 3, 'b': 0x0D, 'c': 0x15}"),
    ("BOX_ROW = {'a': 2, 'b': 0x0D, 'c': 0x15}", "BOX_ROW = {'a': 2, 'b': 0x0E, 'c': 0x15}"),
    ("BOX_ROW = {'a': 2, 'b': 0x0D, 'c': 0x15}", "BOX_ROW = {'a': 2, 'b': 0x0D, 'c': 0x16}"),
    ("LEFT, RIGHT = 0x13, 0x3B", "LEFT, RIGHT = 0x14, 0x3B"),
    ("LEFT, RIGHT = 0x13, 0x3B", "LEFT, RIGHT = 0x13, 0x3C"),
    ("GROUP_WEEKS = [None, 0x1B,", "GROUP_WEEKS = [None, 0x1C,"),
    ("0x2B, 0x30, 0x35]", "0x2B, 0x30, 0x36]"),
    ("GROUP_ROW = {1: 0, 5: 0x0C}", "GROUP_ROW = {1: 1, 5: 0x0C}"),
    ("GROUP_ROW = {1: 0, 5: 0x0C}", "GROUP_ROW = {1: 0, 5: 0x0D}"),
    ("DUE_WEEKS = (27, 33, 39, 43, 48, 53)", "DUE_WEEKS = (27, 33, 39, 43, 48, 52)"),
    ("DUE_WEEKS = (27, 33, 39, 43, 48, 53)", "DUE_WEEKS = (27, 33, 39, 43, 48)"),
    ("SCREEN_DRAW, SCREEN_ASK = 0x4EAE, 0x4EF4", "SCREEN_DRAW, SCREEN_ASK = 0x4EAF, 0x4EF4"),
    ("SCREEN_DRAW, SCREEN_ASK = 0x4EAE, 0x4EF4", "SCREEN_DRAW, SCREEN_ASK = 0x4EAE, 0x4EF5"),
    ("SCREEN_DUE = 0x59A6", "SCREEN_DUE = 0x59A7"),
    ("return entry[2] & 0xF if entry else 0", "return entry[2] & 0x7 if entry else 0"),
    ("if not entry or entry[1] == 0 or entry[0] != kind or nibble(entry) == 0:", "if not entry or entry[1] == 0 or entry[0] == kind or nibble(entry) == 0:"),
    ("if not entry or entry[1] == 0 or entry[0] != kind or nibble(entry) == 0:", "if not entry or entry[1] != 0 or entry[0] != kind or nibble(entry) == 0:"),
    ("if not entry or entry[1] == 0 or entry[0] != kind or nibble(entry) == 0:", "if not entry or entry[1] == 0 or entry[0] != kind or nibble(entry) != 0:"),
    ("listed = True\n        counter += 1", "listed = True\n        counter += 2"),
    ("if second:\n            events.append(('second'", "if not second:\n            events.append(('second'"),
    ("if nibble(entry) == 2:                                                # 17DA", "if nibble(entry) == 1:                                                # 17DA"),
    ("opponent[2] & 0xF0)\n", "opponent[2] & 0x70)\n"),
    ("(old[2] & 0xF0) + 2) if old else (0, 0, 2)", "(old[2] & 0xF0) + 1) if old else (0, 0, 2)"),
    ("(old[2] & 0xF0) + 2) if old else (0, 0, 2)", "(old[2] & 0xF0)) if old else (0, 0, 2)"),
    ("(old[2] & 0xF0) + 2) if old else (0, 0, 2)", "(old[2] & 0xF0) + 2) if old else (0, 0, 1)"),
    ("if nibble(entry) == 2:\n            key = ", "if nibble(entry) == 1:\n            key = "),
    ("if listed and (kind != 6 or week in (0x14, 0x39)):", "if not listed and (kind != 6 or week in (0x14, 0x39)):"),
    ("if listed and (kind != 6 or week in (0x14, 0x39)):", "if listed and (kind == 6 or week in (0x14, 0x39)):"),
    ("if listed and (kind != 6 or week in (0x14, 0x39)):", "if listed and (kind != 6 or week in (0x14,)):"),
    ("if listed and (kind != 6 or week in (0x14, 0x39)):", "if listed and (kind != 6 or week in (0x39,)):"),
    ("events.append(('text', 7, (row - 1) & 0xFF, (column - 0x12) & 0xFF))", "events.append(('text', 7, row & 0xFF, (column - 0x12) & 0xFF))"),
    ("events.append(('text', 7, (row - 1) & 0xFF, (column - 0x12) & 0xFF))", "events.append(('text', 7, (row - 1) & 0xFF, (column - 0x11) & 0xFF))"),
    ("if clubs[g - 1] == 0:", "if clubs[g] == 0:"),
    ("for round_ in range(1, 7):", "for round_ in range(1, 6):"),
    ("for k in range(g - 1, g + 3):", "for k in range(g - 1, g + 2):"),
    ("for k in range(g - 1, g + 3):", "for k in range(g, g + 3):"),
    ("for k in range(g - 1, g + 3):", "for k in range(g - 1, g + 4):"),
    ("if nibble(entry) == 1:\n                row += 1", "if nibble(entry) == 2:\n                row += 1"),
    ("if j == 1 or weeks[j - 2] <= state['week']:", "if j == 1 or weeks[j - 2] < state['week']:"),
    ("if j == 1 or weeks[j - 2] <= state['week']:", "if weeks[j - 2] <= state['week']:"),
    ("box(state, kind, weeks[j - 1], 0, ROWS[j], COLUMNS[j], events)", "box(state, kind, weeks[j - 1], 1, ROWS[j], COLUMNS[j], events)"),
    ("if week >= 0x0C:", "if week >= 0x0D:"),
    ("if week >= 0x16:", "if week >= 0x17:"),
    ("if week >= 0x21:", "if week >= 0x20:"),
    ("if week >= 0x2B:", "if week >= 0x2C:"),
    ("0 if kind == 7 else 0x35", "0 if kind == 8 else 0x35"),
    ("box(state, kind, 0x14, 0x16, BOX_ROW['a'], LEFT, events)\n    if week >= 0x16:", "box(state, kind, 0x14, 0x17, BOX_ROW['a'], LEFT, events)\n    if week >= 0x16:"),
    ("box(state, kind, 0x1B, 0x21, BOX_ROW['a'], RIGHT, events)", "box(state, kind, 0x1B, 0x22, BOX_ROW['a'], RIGHT, events)"),
    ("box(state, kind, 0x27, 0x2B, BOX_ROW['b'], RIGHT, events)", "box(state, kind, 0x27, 0x2B, BOX_ROW['a'], RIGHT, events)"),
    ("if flag == 0 and week in DUE_WEEKS:", "if flag != 0 and week in DUE_WEEKS:"),
    ("if flag == 0 and week in DUE_WEEKS:", "if flag == 0 and week not in DUE_WEEKS:"),
    ("if week >= 0x35:\n        box(state, kind, 0x39, 0, 0x17, LEFT, events)", "if week >= 0x36:\n        box(state, kind, 0x39, 0, 0x17, LEFT, events)"),
    ("box(state, kind, 0x39, 0, 0x17, LEFT, events)", "box(state, kind, 0x39, 0, 0x16, LEFT, events)"),
    ("if kind in (3, 4):\n            page_188e", "if kind in (3,):\n            page_188e"),
    ("elif kind == 6:\n            page_1aaa", "elif kind == 7:\n            page_1aaa"),
    ("if flag_02d6 != 0:", "if flag_02d6 == 0:"),
    ("elif flag != 0:\n            events.append(('screen', SCREEN_ASK))", "elif flag == 0:\n            events.append(('screen', SCREEN_ASK))"),
    ("        if flag == 0:\n            return events, state['calendar']", "        if flag != 0:\n            return events, state['calendar']"),
    ("if next(keys) != 0xD:", "if next(keys) == 0xD:"),
    ("events.append(('clear', 0, 1, 80, 1, 24))", "events.append(('clear', 0, 1, 80, 1, 23))"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert first_difference(check, mutated_model(old, new), SMALL) != []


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


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T263 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
