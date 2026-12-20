"""T346 (F341): the screen-header routine `0AB9:BBE2`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t346_check", ROOT / "runs/T346/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(100)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


SMALL = small_cases()
_machine = check.machine
_cache = {}


def cached_machine(*case):
    """The machine code's answer, kept (it does not depend on the model): each mutant is compared with the same runs."""
    key = repr(case)
    if key not in _cache:
        _cache[key] = _machine(*case)
    return _cache[key]


check.machine = cached_machine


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_17.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_17.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('if kind == 5:', 'if kind == 4:'),
    ("self.stub('052F', DS, 0x14A0, DS, SCREEN)", "self.stub('052F', DS, 0x14A1, DS, SCREEN)"),
    ("self.stub('052F', DS, 0x145E, DS, SCREEN)", "self.stub('052F', DS, 0x145F, DS, SCREEN)"),
    ("self.stub('052F', DS, 0x1600, DS, SCREEN)", "self.stub('052F', DS, 0x1601, DS, SCREEN)"),
    ('who = self.fw(0xA)', 'who = self.fw(0x8)'),
    ('row = self.rows8[(who << 3) + 7]', 'row = self.rows8[(who << 3) + 6]'),
    ("self.stub('0C6F', self.tab[who])", "self.stub('0C6F', self.tab[who + 1])"),
    ('self.b(0x8708 + row), SS, LOCAL, 4, 0x3B', 'self.b(0x8707 + row), SS, LOCAL, 4, 0x3B'),
    ('SS, LOCAL, 4, 0x3B, DS, SCREEN)', 'SS, LOCAL, 5, 0x3B, DS, SCREEN)'),
    ("self.stub('44DC', who)", "self.stub('44DC', who + 1)"),
    ("self.stub('039D', SS, LOCAL, 4, 0x3D, DS, SCREEN)", "self.stub('039D', SS, LOCAL, 4, 0x3C, DS, SCREEN)"),
    ("self.stub('BB79', fp)", "self.stub('BB79', fp + 1)"),
    ("self.stub('BBA8', fp)", "self.stub('BBA8', fp + 2)"),
    ("self.stub('483C', self.f(-0xF))", "self.stub('483C', self.f(-0xE))"),
    ("self.stub('07C9', self.take('483C.dx'), low)", "self.stub('07C9', low, self.take('483C.dx'))"),
    ('self.b(0xCB2 + (kind == 2))', 'self.b(0xCB2 + (kind == 3))'),
    ('self.b(0xCB2 + (kind == 4))', 'self.b(0xCB2 + (kind == 5))'),
    ("self.stub('07C9', self.fw(-6), self.fw(-8))", "self.stub('07C9', self.fw(-8), self.fw(-6))"),
    ('SS, LOCAL, 0xA, 0x3B, DS, SCREEN)', 'SS, LOCAL, 0xB, 0x3B, DS, SCREEN)'),
    ('SS, LOCAL, 0x10, 0x3B, DS, SCREEN)', 'SS, LOCAL, 0x11, 0x3B, DS, SCREEN)'),
    ('shade = self.b(0xCB5 + kind)', 'shade = self.b(0xCB4 + kind)'),
    ('self.w(SCREEN) + shade * 0xA0 - 0x2E', 'self.w(SCREEN) + shade * 0xA0 - 0x2D'),
    ('self.w(SCREEN) + shade * 0xA0 - 0x2E', 'self.w(SCREEN) + shade * 0x9F - 0x2E'),
    ("self.stub('034B', self.w(SCREEN + 2)", "self.stub('034B', self.w(SCREEN)"),
    ('0xE, 0x16)', '0xE, 0x17)'),
    ("self.stub('041B', 0xE, CS, 0xBBE0, shade, 0x38, DS, SCREEN)", "self.stub('041B', 0xE, CS, 0xBBE0, shade, 0x39, DS, SCREEN)"),
    ('0xE, CS, 0xBBE0, shade', '0xE, CS, 0xBBDF, shade'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['calls'].append([0])
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
