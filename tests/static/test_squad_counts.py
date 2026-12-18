"""T279 (F274): the squad routines `0AB9:BB79`, `BBA8`, `C056` and `1B55:5975`, `59C1`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t279_check", ROOT / "runs/T279/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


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
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_16.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_16.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('BB79', (), ds={0xDE88: 9})[2])['ds'][0xDE88] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("DS_SEG = 0x2864", "DS_SEG = 0x2865"),
    ("SCREEN, ROWS15, TABLE, TEAMS = 0xDD5C, 0xD7BE, 0xD7D2, 0xD7C2", "SCREEN, ROWS15, TABLE, TEAMS = 0xDD5C, 0xD7BE, 0xD7C2, 0xD7D2"),
    ("LISTS = 20", "LISTS = 19"),
    ("LISTS = 20", "LISTS = 21"),
    ("reg['screen'][(at + 1 + 2 * i) & 0xFFFF] = value", "reg['screen'][(at + 1 + i) & 0xFFFF] = value"),
    ("reg['screen'][(at + 1 + 2 * i) & 0xFFFF] = value", "reg['screen'][(at + 2 * i) & 0xFFFF] = value"),
    ("t = ds[(0xCAD + frame[FL - 0xE]) & 0xFFFF]", "t = ds[(0xCAE + frame[FL - 0xE]) & 0xFFFF]"),
    ("fill(u16(ds, SCREEN) + 2 * t + 0x3BE, 0x70, 1)", "fill(u16(ds, SCREEN) + 2 * t + 0x3BF, 0x70, 1)"),
    ("fill(u16(ds, SCREEN) + 2 * t + 0x3BE, 0x70, 1)", "fill(u16(ds, SCREEN) + 2 * t + 0x3BE, 0x71, 1)"),
    ("t = ds[(0xCB4 + s8(frame[FL - 2])) & 0xFFFF]", "t = ds[(0xCB4 + frame[FL - 2]) & 0xFFFF]"),
    ("fill(u16(ds, SCREEN) + 2 * t + 0x77E, 0x70, frame[FL - 2] + 2)", "fill(u16(ds, SCREEN) + 2 * t + 0x77E, 0x70, frame[FL - 2] + 1)"),
    ("fill(u16(ds, SCREEN) + 2 * t + 0x77E, 0x70, frame[FL - 2] + 2)", "fill(u16(ds, SCREEN) + 2 * t + 0x77E, 0x70, s8(frame[FL - 2]) + 2)"),
    ("fill(u16(ds, SCREEN) + 2 * t + 0x77E, 0x70, frame[FL - 2] + 2)", "fill(u16(ds, SCREEN) + 2 * t + 0x77F, 0x70, frame[FL - 2] + 2)"),
    ("calls.append(('052F', ('ds', SCREEN), ('ds', 0x4EDA)))", "calls.append(('052F', ('ds', SCREEN), ('ds', 0x4EDB)))"),
    ("(u16(ds, 0xDD5A), u16(ds, 0xDD58)), 0xFA0))", "(u16(ds, 0xDD5A), u16(ds, 0xDD58)), 0xFA1))"),
    ("calls.append(('099B',))", "calls.append(('099C',))"),
    ("if pid and reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xD) & 0xFFFF] == 3:", "if reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xD) & 0xFFFF] == 3:"),
    ("if pid and reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xD) & 0xFFFF] == 3:", "if pid and reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xC) & 0xFFFF] == 3:"),
    ("if pid and reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xD) & 0xFFFF] == 3:", "if pid and reg['rows15'][(u16(ds, ROWS15) + 15 * pid + 0xD) & 0xFFFF] >= 3:"),
    ("club = reg['table'][(tb + 4) & 0xFFFF]", "club = reg['table'][(tb + 5) & 0xFFFF]"),
    ("ds[(0xDCB9 + club) & 0xFFFF] - 0x3E", "ds[(0xDCB9 + club) & 0xFFFF] - 0x3D"),
    ("count(lambda i: u16(reg['table'], tb + 0x28 * club + 0x30 + 2 * i))", "count(lambda i: u16(reg['table'], tb + 0x28 * club + 0x2E + 2 * i))"),
    ("return int(fw(-6) >= 0xB)", "return int(fw(-6) > 0xB)"),
    ("return int(fw(-6) >= 0xB)", "return int(fw(-6) >= 0xA)"),
    ("        frame[FL - 6] = frame[FL - 5] = 0\n", "        pass\n"),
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
