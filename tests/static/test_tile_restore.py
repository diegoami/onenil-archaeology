"""T310 (F305): the match engine's tile restore and placement `1998:0A16`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t310_check", ROOT / "runs/T310/check.py")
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
    ('NONE_POSITION = 0xD2E', 'NONE_POSITION = 0xD30'),
    ('KINDS = 0xD70', 'KINDS = 0xD71'),
    ('GIVE_BACK = (7, 9)', 'GIVE_BACK = (7, 8)'),
    ('GIVE_BACK = (7, 9)', 'GIVE_BACK = (6, 9)'),
    ('NEAR = 2', 'NEAR = 3'),
    ('NEAR = 2', 'NEAR = 1'),
    ('CELLS = 0x90E', 'CELLS = 0x90F'),
    ('ROW_BYTES, CELL_BYTES = 0xA0, 2', 'ROW_BYTES, CELL_BYTES = 0xA2, 2'),
    ('ROW_BYTES, CELL_BYTES = 0xA0, 2', 'ROW_BYTES, CELL_BYTES = 0xA0, 1'),
    ('DISTANCE_BYTE = 0xE', 'DISTANCE_BYTE = 0xD'),
    ('    if old != w16(ds, NONE_POSITION) and old != new:', '    if old == w16(ds, NONE_POSITION) and old != new:'),
    ('    if old != w16(ds, NONE_POSITION) and old != new:', '    if old != new:'),
    ('    if old != w16(ds, NONE_POSITION) and old != new:', '    if old != w16(ds, NONE_POSITION):'),
    ('        spot = cell(rec[2], rec[3])\n        if map_a[spot] in GIVE_BACK:', '        spot = cell(rec[3], rec[2])\n        if map_a[spot] in GIVE_BACK:'),
    ('        if map_a[spot] in GIVE_BACK:\n            put16(map_a, spot, w16(map_b, spot))', '        if map_a[spot] not in GIVE_BACK:\n            put16(map_a, spot, w16(map_b, spot))'),
    ('            put16(map_a, spot, w16(map_b, spot))\n    put16(rec, 2, new)', '            put16(map_b, spot, w16(map_a, spot))\n    put16(rec, 2, new)'),
    ('    put16(rec, 2, new)', '    put16(rec, 2, old)'),
    ('    if rec[DISTANCE_BYTE] != 0:', '    if rec[DISTANCE_BYTE] == 0:'),
    ("['value'] > NEAR else 0", "['value'] >= NEAR else 0"),
    ('    rec[4] = ds[KINDS + far]', '    rec[4] = ds[KINDS + 1 - far]'),
    ('    if new != w16(ds, NONE_POSITION):', '    if old != w16(ds, NONE_POSITION):'),
    ('    if new != w16(ds, NONE_POSITION):', '    if new == w16(ds, NONE_POSITION):'),
    ('        spot = cell(rec[0], rec[1])\n        if w16(map_a, spot) == w16(map_b, spot):', '        spot = cell(rec[1], rec[0])\n        if w16(map_a, spot) == w16(map_b, spot):'),
    ('        if w16(map_a, spot) == w16(map_b, spot):', '        if w16(map_a, spot) != w16(map_b, spot):'),
    ('            put16(map_a, spot, w16(rec, 4))', '            put16(map_a, spot, w16(rec, 2))'),
    ('            put16(map_a, spot, w16(rec, 4))', '            put16(map_b, spot, w16(rec, 4))'),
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
