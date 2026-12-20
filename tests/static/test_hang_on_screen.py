"""T354 (F349): the "HANG ON" screen `0AB9:DA41`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t354_check", ROOT / "runs/T354/check.py")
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
    ('for text in (0x63E2, 0x66B4, 0x19DE):', 'for text in (0x63E2, 0x19DE, 0x66B4):'),
    ('for text in (0x63E2, 0x66B4, 0x19DE):', 'for text in (0x63E2, 0x66B4, 0x19DF):'),
    ('for side in range(2):', 'for side in range(1):'),
    ('self.push(self.b(0xD0C8 + side), SS, NAME,', 'self.push(self.b(0xD0C9 + side), SS, NAME,'),
    ('self.w(0xD7B2 + 2), self.w(0xD7B2) + (self.w(0xD6E4 + 2 * side) << 4) - 0x10)', 'self.w(0xD7B2 + 2), self.w(0xD7B2) + (self.w(0xD6E4 + 2 * side) << 3) - 0x10)'),
    ('self.w(0xD7B2) + (self.w(0xD6E4 + 2 * side) << 4) - 0x10)', 'self.w(0xD7B2) + (self.w(0xD6E4 + 2 * side) << 4) - 0x0F)'),
    ('self.w(0xD7B2) + (self.w(0xD6E4 + 2 * side) << 4)', 'self.w(0xD7B2) + (self.w(0xD6E4) << 4)'),
    ("self.screen('041B', self.b(0xCDE + side), 2)", "self.screen('041B', self.b(0xCDE + side), 3)"),
    ("self.screen('041B', self.b(0xCDE + side), 2)", "self.screen('041B', self.b(0xCDF + side), 2)"),
    ('product = self.w(0xD6E6) * 0xAE', 'product = self.w(0xD6E6) * 0xAF'),
    ('star = product >> 8 << 8', 'star = 0'),
    ('self.push(5, SS, TEXT, SS, NAME)', 'self.push(4, SS, TEXT, SS, NAME)'),
    ('3 * self.first[0] - 0xB1', '2 * self.first[0] - 0xB1'),
    ('3 * self.first[0] - 0xB1', '3 * self.first[0] - 0xB0'),
    ('star | self.first[0])', 'star | self.first[1])'),
    ("self.screen('041B', 1, 0x2A)", "self.screen('041B', 1, 0x2B)"),
    ('self.push(6, SS, NAME, self.w(0xD6EA), self.w(0xD6E8))', 'self.push(6, SS, NAME, self.w(0xD6E8), self.w(0xD6EA))'),
    ("self.screen('030C', 3, 0x1B)", "self.screen('030C', 3, 0x1C)"),
    ('self.push(self.w(SCREEN + 2), self.w(SCREEN), self.w(0xD092 + 2), self.w(0xD092), 0xFA0)', 'self.push(self.w(SCREEN), self.w(SCREEN + 2), self.w(0xD092 + 2), self.w(0xD092), 0xFA0)'),
    ('self.w(0xD092), 0xFA0)', 'self.w(0xD092), 0xFA1)'),
    ('TEXT = 0xFDEA', 'TEXT = 0xFDEB'),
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
