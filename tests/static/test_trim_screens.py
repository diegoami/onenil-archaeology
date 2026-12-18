"""T285 (F280): the routines `1B55:6835`, `67E6`, `01EF:291E` and `28E1`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t285_check", ROOT / "runs/T285/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_1B55_10.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_1B55_10.asm']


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
    assert check.build_state(check.call('28E1', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, TABLE, PLAYERS, P8, COLS = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA, 0xDCC8', 'TEAMS, TABLE, PLAYERS, P8, COLS = 0xD7D2, 0xD7C2, 0xD7BE, 0xD7BA, 0xDCC8'),
    ('TEAMS, TABLE, PLAYERS, P8, COLS = 0xD7C2, 0xD7D2, 0xD7BE, 0xD7BA, 0xDCC8', 'TEAMS, TABLE, PLAYERS, P8, COLS = 0xD7C2, 0xD7D2, 0xD7BA, 0xD7BE, 0xDCC8'),
    ('NAMES = 0xDCCC', 'NAMES = 0xDCC8'),
    ('MANAGER_CLUB = 0xDCB9', 'MANAGER_CLUB = 0xDCBA'),
    ('SIZES = 0xA262', 'SIZES = 0xA263'),
    ('SCREEN = 0xFA0', 'SCREEN = 0xFA1'),
    ('(w << 2 & 0xFFFF)', '(w << 3 & 0xFFFF)'),
    ('        if b == 0:\n            return 7', '        if b == 1:\n            return 7'),
    ('            return 7\n', '            return 6\n'),
    ("calls.append(('0EA2', b))", "calls.append(('0EA2', b + 1))"),
    ("calls.append(('67BD', seg, off, i))", "calls.append(('67BD', seg, off, i + 1))"),
    ("calls.append(('67BD', seg, off, i))", "calls.append(('67BD', off, seg, i))"),
    ("(fw(-2) * 0x3E & 0xFFFF) - 0xC) & 0xFFFF\n        reg['teams'][at] = (reg['teams'][at] - 1) & 0xFF", "(fw(-2) * 0x3E & 0xFFFF) - 0xB) & 0xFFFF\n        reg['teams'][at] = (reg['teams'][at] - 1) & 0xFF"),
    ("reg['teams'][at] = (reg['teams'][at] - 1) & 0xFF", "reg['teams'][at] = (reg['teams'][at] - 1) & 0x1FF"),
    ("reg['teams'][at] = (reg['teams'][at] - 1) & 0xFF", "reg['teams'][at] = (reg['teams'][at] + 1) & 0xFF"),
    ('(fw(-2) * 0x3E & 0xFFFF) + 0xFFC2) & 0xFFFF', '(fw(-2) * 0x3E & 0xFFFF) + 0xFFC3) & 0xFFFF'),
    ('for i in range(1, 21):', 'for i in range(1, 20):'),
    ('for i in range(1, 21):', 'for i in range(1, 22):'),
    ("level = reg['teams'][(rec + 0x37) & 0xFFFF]", "level = reg['teams'][(rec + 0x36) & 0xFFFF]"),
    ("ds[(SIZES + level - (256 if level >= 128 else 0)) & 0xFFFF] > reg['teams'][(rec + 0x32) & 0xFFFF]:", "ds[(SIZES + level) & 0xFFFF] > reg['teams'][(rec + 0x32) & 0xFFFF]:"),
    ("ds[(SIZES + level - (256 if level >= 128 else 0)) & 0xFFFF] > reg['teams'][(rec + 0x32) & 0xFFFF]:", "ds[(SIZES + level - (256 if level >= 128 else 0)) & 0xFFFF] >= reg['teams'][(rec + 0x32) & 0xFFFF]:"),
    ("ds[(SIZES + level - (256 if level >= 128 else 0)) & 0xFFFF] > reg['teams'][(rec + 0x32) & 0xFFFF]:", "ds[(SIZES + level - (256 if level >= 128 else 0)) & 0xFFFF] > reg['teams'][(rec + 0x33) & 0xFFFF]:"),
    ('            if w == 0:\n                continue\n', '            if w == 0:\n                break\n'),
    ('            if w == 0:\n                continue\n', ''),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] < 0x13', '(w << 3 & 0xFFFF) + 1) & 0xFFFF] < 0x12'),
    ('(w << 3 & 0xFFFF) + 1) & 0xFFFF] < 0x13', '(w << 3 & 0xFFFF) + 1) & 0xFFFF] <= 0x13'),
    ('(w * 15 & 0xFFFF) + 0xC) & 0xFFFF] == 0:', '(w * 15 & 0xFFFF) + 0xD) & 0xFFFF] == 0:'),
    ('(w * 15 & 0xFFFF) + 0xC) & 0xFFFF] == 0:', '(w * 15 & 0xFFFF) + 0xC) & 0xFFFF] == 1:'),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x5212)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x5213)))"),
    ("calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDA)))", "calls.append(('052F', ('ds', BUFFER), ('ds', 0x4EDB)))"),
    ("        calls.append(('099B',))\n", ''),
    ("w = u16(reg['table'], u16(ds, TABLE) + 2 * m + 3)", "w = u16(reg['table'], u16(ds, TABLE) + 2 * m + 2)"),
    ("w = u16(reg['table'], u16(ds, TABLE) + 2 * m + 3)", "w = u16(reg['table'], u16(ds, TABLE) + m + 3)"),
    ('(u16(ds, NAMES) + (w * 0xB & 0xFFFF)) & 0xFFFF), 1, 1,', '(u16(ds, NAMES) + (w * 0xA & 0xFFFF)) & 0xFFFF), 1, 1,'),
    ('(w * 0xB & 0xFFFF)) & 0xFFFF), 1, 1,', '(w * 0xB & 0xFFFF)) & 0xFFFF), 1, 2,'),
    ('(w * 0xB & 0xFFFF)) & 0xFFFF), 1, 1,', '(w * 0xB & 0xFFFF)) & 0xFFFF), 2, 1,'),
    ('(club * 0x3E & 0xFFFF) - 4) & 0xFFFF] = 0', '(club * 0x3E & 0xFFFF) - 3) & 0xFFFF] = 0'),
    ('(club * 0x3E & 0xFFFF) - 4) & 0xFFFF] = 0', '(club * 0x3E & 0xFFFF) - 4) & 0xFFFF] = 1'),
    ("calls.append(('368A', m))\n        ds[(MANAGER_CLUB + m) & 0xFFFF] = 0", "calls.append(('368A', m))\n        ds[(MANAGER_CLUB + m) & 0xFFFF] = 1"),
    ("calls.append(('368A', m))\n        ds[(MANAGER_CLUB + m) & 0xFFFF] = 0", "calls.append(('368A', club))\n        ds[(MANAGER_CLUB + m) & 0xFFFF] = 0"),
    ("calls.append(('23B9', club))", "calls.append(('23B9', m))"),
    ('        club = ds[(MANAGER_CLUB + m) & 0xFFFF]\n', '        club = ds[(MANAGER_CLUB + m) & 0xFFFF]\n        ds[(MANAGER_CLUB + m) & 0xFFFF] = 0\n'),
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
