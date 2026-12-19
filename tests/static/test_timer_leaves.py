"""T307 (F302): the match engine's timer and status-line leaves `1998:0096`, `00AB`, `0338`, `039A`, `03DB`: the listing, the tables, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t307_check", ROOT / "runs/T307/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng) for _ in range(count)]
    return cases + [named[1:] for named in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_03.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_03.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_tables_hold():
    assert check.table_problems() == []


def test_no_table_is_pinned():
    assert check.table_problems() == []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('SPEAKER = 0x43', 'SPEAKER = 0x42'),
    ('TIMER = 0x40', 'TIMER = 0x41'),
    ('MODE = 0x36', 'MODE = 0x37'),
    ('FORCED = 0xFFFF', 'FORCED = 0xFFFE'),
    ('TICK = 0x1C', 'TICK = 0x1B'),
    ('TICK_WORDS = (0xD1D0, 0xD1D2)', 'TICK_WORDS = (0xD1D2, 0xD1D0)'),
    ('STATUS = (0xD0C7, 0xD0C6)', 'STATUS = (0xD0C6, 0xD0C7)'),
    ('UNSET = 0xFF', 'UNSET = 0xFE'),
    ('SCREEN_VAR = 0xDD5C', 'SCREEN_VAR = 0xDD5E'),
    ('SOURCES = (0x1B10, 0x1CDC)', 'SOURCES = (0x1CDC, 0x1B10)'),
    ('NUMBER_COLUMNS = (0xE, 0x10)', 'NUMBER_COLUMNS = (0xF, 0x10)'),
    ('NUMBER_COLUMNS = (0xE, 0x10)', 'NUMBER_COLUMNS = (0xE, 0x11)'),
    ('NUMBER_WIDTH = 6', 'NUMBER_WIDTH = 7'),
    ('NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}', 'NAMES = {0xC: 0xB, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}'),
    ('NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}', 'NAMES = {0xC: 0xA, 0x16: 0x15, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}'),
    ('NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}', 'NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1C, 0x2B: 0x27, 0x35: 0x30}'),
    ('NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}', 'NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x28, 0x35: 0x30}'),
    ('NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x30}', 'NAMES = {0xC: 0xA, 0x16: 0x14, 0x21: 0x1B, 0x2B: 0x27, 0x35: 0x31}'),
    ('TEAM_ROW = 0x3A', 'TEAM_ROW = 0x39'),
    ('TEAM_WORD = 0xD6E6', 'TEAM_WORD = 0xD6E4'),
    ('ROW_BACK = 0x3B', 'ROW_BACK = 0x3A'),
    ('STATUS_ID = 0x4B', 'STATUS_ID = 0x4A'),
    ('STATUS_FLAG = 6', 'STATUS_FLAG = 5'),
    ('BAR = (0xD0C9, 0xD0C8)', 'BAR = (0xD0C8, 0xD0C9)'),
    ('BAR_LENGTH = 0x18', 'BAR_LENGTH = 0x19'),
    ('ROW_BYTES = 0xA0', 'ROW_BYTES = 0xA2'),
    ('LEFT_BACK = 0x5C', 'LEFT_BACK = 0x5D'),
    ('RIGHT_BACK = 0xA2', 'RIGHT_BACK = 0xA3'),
    ('RIGHT_START = 0x23', 'RIGHT_START = 0x24'),
    ("        divisor(FORCED)\n        calls.append(('0094'", "        calls.append(('0094'"),
    ('        out(TIMER, word & 0xFF)\n        out(TIMER, (word >> 8) & 0xFF)', '        out(TIMER, (word >> 8) & 0xFF)\n        out(TIMER, word & 0xFF)'),
    ('        if ds[STATUS[0]] < UNSET:', '        if ds[STATUS[0]] <= UNSET:'),
    ("            calls.append(('07C9', ds[STATUS[0]], 0))\n            calls.append(('030C'", "            calls.append(('07C9', ds[STATUS[1]], 0))\n            calls.append(('030C'"),
    ("            calls.append(('07C9', ds[STATUS[1]], 0))\n            calls.append(('039D'", "            calls.append(('07C9', ds[STATUS[0]], 0))\n            calls.append(('039D'"),
    ('        at = (w16(ds, TEAM_WORD) * TEAM_ROW + column(table2[0]) - ROW_BACK) & 0xFFFF', '        at = (w16(ds, TEAM_WORD) * TEAM_ROW + table2[0] - ROW_BACK) & 0xFFFF'),
    ('            cells = ((second * BAR_LENGTH) & 0xFFFF) // total', '            cells = ((first * BAR_LENGTH) & 0xFFFF) // total'),
    ('            cells = ((second * BAR_LENGTH) & 0xFFFF) // total', '            cells = (second * BAR_LENGTH) // total'),
    ('        if total != 0:', '        if total != 0 and first != 0:'),
    ('        total = (first + second) & 0xFFFF', '        total = first + second'),
    ("            calls.append(('034B', (BAR_LENGTH - cells) & 0xFFFF, ds[BAR[1]]", "            calls.append(('034B', cells, ds[BAR[1]]"),
    ('            row = args[0]\n', '            row = args[1]\n'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
