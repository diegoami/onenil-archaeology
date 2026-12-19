"""T325 (F320): the board's verdict and counter `01EF:29CE` and the expectation `1B55:26BD`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t325_check", ROOT / "runs/T325/check.py")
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


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_table_holds():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert check.table_problems(raw=bytes(256)) != []
    assert check.table_problems(model=mutated_model("EXPECT = 0x101C", "EXPECT = 0x101D")) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('HELD = 0xDCB9', 'HELD = 0xDCBA'),
    ('EXPECT = 0x101C', 'EXPECT = 0x101D'),
    ('TEAM = 0x3E', 'TEAM = 0x3D'),
    ('SWITCH = 0xF3', 'SWITCH = 0xF2'),
    ('ENTRY, ENTRY_AT = 3, 0x18', 'ENTRY, ENTRY_AT = 2, 0x18'),
    ('ENTRY, ENTRY_AT = 3, 0x18', 'ENTRY, ENTRY_AT = 3, 0x17'),
    ('COUNTER_CAP = 0x14', 'COUNTER_CAP = 0x13'),
    ('COUNTER_CAP = 0x14', 'COUNTER_CAP = 0x15'),
    ('FINAL_WEEK = 0x3A', 'FINAL_WEEK = 0x3B'),
    ('TEAM_LIMIT, TEAM_MIN = 8, 3', 'TEAM_LIMIT, TEAM_MIN = 7, 3'),
    ('TEAM_LIMIT, TEAM_MIN = 8, 3', 'TEAM_LIMIT, TEAM_MIN = 8, 4'),
    ('BONUS = 5', 'BONUS = 4'),
    ('BONUS = 5', 'BONUS = 6'),
    ('SKILL_AT, SPREAD_AT, FULL = 0x36, 0x37, 0x11', 'SKILL_AT, SPREAD_AT, FULL = 0x35, 0x37, 0x11'),
    ('SKILL_AT, SPREAD_AT, FULL = 0x36, 0x37, 0x11', 'SKILL_AT, SPREAD_AT, FULL = 0x36, 0x36, 0x11'),
    ('SKILL_AT, SPREAD_AT, FULL = 0x36, 0x37, 0x11', 'SKILL_AT, SPREAD_AT, FULL = 0x36, 0x37, 0x12'),
    ('    index = s8(reg[\'teams\'][(team + SPREAD_AT) & 0xFFFF])', '    index = reg[\'teams\'][(team + SPREAD_AT) & 0xFFFF]'),
    ('FULL - reg[\'teams\'][(team + SKILL_AT) & 0xFFFF] + ds', 'FULL + reg[\'teams\'][(team + SKILL_AT) & 0xFFFF] + ds'),
    ('    if tb[table + SWITCH] == 0 or club == 0:', '    if tb[table + SWITCH] == 0:'),
    ('    if tb[table + SWITCH] == 0 or club == 0:', '    if club == 0:'),
    ('    if tb[at + 1] < COUNTER_CAP:', '    if tb[at + 1] <= COUNTER_CAP:'),
    ('        tb[at + 1] += 1', '        tb[at + 1] += 2'),
    ('    if tb[table] == tb[at + 2]:', '    if tb[table] != tb[at + 2]:'),
    ('        tb[at] = expectation(ds, reg, club) & 0xFF', '        tb[at] = expectation(ds, reg, club + 1) & 0xFF'),
    ('    if tb[table] != FINAL_WEEK:', '    if tb[table] == FINAL_WEEK:'),
    ('    if tb[at] <= expectation(ds, reg, club) + BONUS:', '    if tb[at] < expectation(ds, reg, club) + BONUS:'),
    ("    if reg['teams'][(u16(ds, TEAMS) + club * TEAM - TEAM_LIMIT) & 0xFFFF] <= TEAM_MIN:", "    if reg['teams'][(u16(ds, TEAMS) + club * TEAM - TEAM_LIMIT) & 0xFFFF] < TEAM_MIN:"),
    ("    calls.append(('291E', i))", "    calls.append(('291E', club))"),
    ('    who = u16(tb, table + 2 * i + 3)', '    who = u16(tb, table + 2 * i + 4)'),
    ("((reg['cls'][cell & 0xFFFF] >> 1) + 1) & 0xFF", "((reg['cls'][cell & 0xFFFF] >> 1)) & 0xFF"),
    ("((reg['cls'][cell & 0xFFFF] >> 1) + 1) & 0xFF", "((reg['cls'][cell & 0xFFFF] >> 2) + 1) & 0xFF"),
    ("((ds[(HELD + who) & 0xFFFF] << 2) & 0xFFFF) + 2", "((ds[(HELD + who) & 0xFFFF] << 2) & 0xFFFF) + 1"),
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
