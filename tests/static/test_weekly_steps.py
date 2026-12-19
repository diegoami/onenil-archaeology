"""T313 (F308): the match engine's weekly player steps `1998:11EC`, `13F9`, `14A5`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t313_check", ROOT / "runs/T313/check.py")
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


def test_the_caps_hold():
    assert check.table_problems() == []


def test_a_changed_cap_is_found():
    assert len(check.table_problems(raw=bytes([32, 26]))) == 2
    assert check.table_problems(model=mutated_model("CAPS = 0xD72", "CAPS = 0xD73")) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('CAPS = 0xD72', 'CAPS = 0xD73'),
    ('YOUNG_MARGIN = 3', 'YOUNG_MARGIN = 2'),
    ('YOUNG_MARGIN = 3', 'YOUNG_MARGIN = 4'),
    ('OLD_AGE = 0x13', 'OLD_AGE = 0x14'),
    ('OLD_AGE = 0x13', 'OLD_AGE = 0x12'),
    ('TEAM_SIZE = 0x3E', 'TEAM_SIZE = 0x3D'),
    ('TEAM_WORD_BACK = 0x12', 'TEAM_WORD_BACK = 0x14'),
    ('TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 4, 2, 5', 'TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 4, 1, 5'),
    ('TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 4, 2, 5', 'TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 4, 2, 4'),
    ('TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 4, 2, 5', 'TABLE_ENTRY, TABLE_BYTE, TABLE_SHIFT = 2, 2, 5'),
    ('CLASS_BASE = 0x1B', 'CLASS_BASE = 0x1C'),
    ('RATING, STATE, DAYS = 7, 8, 0xE', 'RATING, STATE, DAYS = 6, 8, 0xE'),
    ('RATING, STATE, DAYS = 7, 8, 0xE', 'RATING, STATE, DAYS = 7, 9, 0xE'),
    ('RATING, STATE, DAYS = 7, 8, 0xE', 'RATING, STATE, DAYS = 7, 8, 0xD'),
    ('ROW, ROW15 = 8, 15', 'ROW, ROW15 = 8, 16'),
    ('INJURY_DRAWS = (2, 8)', 'INJURY_DRAWS = (3, 8)'),
    ('INJURY_DRAWS = (2, 8)', 'INJURY_DRAWS = (2, 9)'),
    ('STEP_DRAWS = ((2, 8), (3, 2))', 'STEP_DRAWS = ((2, 9), (3, 2))'),
    ('STEP_DRAWS = ((2, 8), (3, 2))', 'STEP_DRAWS = ((2, 8), (3, 3))'),
    ('STEP_DRAWS = ((2, 8), (3, 2))', 'STEP_DRAWS = ((2, 8), (4, 2))'),
    ('TOP = 0x19', 'TOP = 0x1A'),
    ('TOP = 0x19', 'TOP = 0x18'),
    ('        v = max(s8(value), 1)', '        v = max(s8(value), 0)'),
    ('        kind = 1 if rows[row + 1] > rows[row + 2] + YOUNG_MARGIN else 0', '        kind = 1 if rows[row + 1] >= rows[row + 2] + YOUNG_MARGIN else 0'),
    ('        v = max(s8(value), 1)', '        v = max(value & 0xFF, 1)'),
    ('        if rows[row + 1] > OLD_AGE:', '        if rows[row + 1] >= OLD_AGE:'),
    ('            team_class = w16(teams, rows[row] * TEAM_SIZE - TEAM_WORD_BACK)\n            cap', '            team_class = w16(teams, rows[row + 1] * TEAM_SIZE - TEAM_WORD_BACK)\n            cap'),
    ('        rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + first - second)', '        rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + second - first)'),
    ('        spread = (table[(team_class * TABLE_ENTRY + TABLE_BYTE) & 0xFFFF] >> TABLE_SHIFT) + 1', '        spread = (table[(team_class * TABLE_ENTRY + TABLE_BYTE) & 0xFFFF] >> TABLE_SHIFT)'),
    ("(rows15[base + DAYS] - ask('0D01', spread)) & 0xFF", "(rows15[base + DAYS] + ask('0D01', spread)) & 0xFF"),
    ('        rows15[base + DAYS] = max(s8((rows15[base + DAYS] - ask(\'0D01\', spread)) & 0xFF), 0)', '        rows15[base + DAYS] = max(s8((rows15[base + DAYS] - ask(\'0D01\', spread)) & 0xFF), 1)'),
    ('        return 1 if rows15[base + DAYS] == 0 else 0', '        return 1 if rows15[base + DAYS] != 0 else 0'),
    ('        if s8(rows15[base + STATE]) > 0:\n            if flag & 0xFF:', '        if s8(rows15[base + STATE]) >= 0:\n            if flag & 0xFF:'),
    ('            if flag & 0xFF:', '            if flag:'),
    ('                rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + second - first)\n            else:', '                rows15[base + RATING] = clamp(who, s8(rows15[base + RATING]) + first - second)\n            else:'),
    ('                if s8(rows15[base + RATING]) < TOP:', '                if s8(rows15[base + RATING]) <= TOP:'),
    ('            rows15[base + STATE] = rows15[base + RATING]\n        elif injury(who):', '            rows15[base + STATE] = rows15[base + RATING] + 1\n        elif injury(who):'),
    ('        elif injury(who):\n            rows15[base + STATE] = rows15[base + RATING]', '        elif not injury(who):\n            rows15[base + STATE] = rows15[base + RATING]'),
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
