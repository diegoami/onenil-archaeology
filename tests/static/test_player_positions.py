"""T374 (F369): the routine `0AB9:B570`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t374_check", ROOT / "runs/T374/check.py")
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
    ('        for side in range(2):\n            for slot in range(1, 0x15):\n                if self.player', '        for side in range(1):\n            for slot in range(1, 0x15):\n                if self.player'),
    ('        for side in range(2):\n            for slot in range(1, 0x15):\n                if self.player', '        for side in range(2):\n            for slot in range(1, 0x14):\n                if self.player'),
    ('        for side in range(2):\n            for slot in range(1, 0x15):\n                if self.player', '        for side in range(2):\n            for slot in range(0, 0x15):\n                if self.player'),
    ('                if self.player(side, slot) != 0:\n                    self.rows15', '                if self.player(side, slot) == 0:\n                    self.rows15'),
    ('self.rows15[15 * self.player(side, slot) + 6] = self.b(0xD197 + 0x14 * side + slot)', 'self.rows15[15 * self.player(side, slot) + 5] = self.b(0xD197 + 0x14 * side + slot)'),
    ('self.rows15[15 * self.player(side, slot) + 6] = self.b(0xD197 + 0x14 * side + slot)', 'self.rows15[14 * self.player(side, slot) + 6] = self.b(0xD197 + 0x14 * side + slot)'),
    ('= self.b(0xD197 + 0x14 * side + slot)', '= self.b(0xD197 + 0x13 * side + slot)'),
    ('= self.b(0xD197 + 0x14 * side + slot)', '= self.b(0xD198 + 0x14 * side + slot)'),
    ('        for side in range(2):\n            for slot in range(1, 0xC):', '        for side in range(2):\n            for slot in range(1, 0xB):'),
    ('        for side in range(2):\n            for slot in range(1, 0xC):', '        for side in range(2):\n            for slot in range(1, 0xD):'),
    ('if who != 0 and self.rows8[8 * who + 6] == 0xD and', 'if who != 0 and self.rows8[8 * who + 6] == 0xC and'),
    ('if who != 0 and self.rows8[8 * who + 6] == 0xD and', 'if who != 0 and self.rows8[8 * who + 5] == 0xD and'),
    ('if who != 0 and self.rows8', 'if who == 0 and self.rows8'),
    ('(self.w(0xD146 + 0x28 * side + 2 * slot) & 0x8000 or self.w(0xD146 + 0x28 * side + 2 * slot) < 0x1388)', '(self.w(0xD146 + 0x28 * side + 2 * slot) < 0x1388)'),
    ('self.w(0xD146 + 0x28 * side + 2 * slot) < 0x1388)', 'self.w(0xD146 + 0x28 * side + 2 * slot) <= 0x1388)'),
    ('(self.w(0xD146 + 0x28 * side + 2 * slot) & 0x8000 or', '(self.w(0xD146 + 0x28 * side + 2 * slot) & 0x4000 or'),
    ("self.stub('B52C', who, BP) & 0xFF != 0:", "self.stub('B52C', who, BP) != 0:"),
    ("self.stub('B52C', who, BP) & 0xFF != 0:", "self.stub('B52C', BP, who) & 0xFF != 0:"),
    ('                        byte = self.rows15[15 * who + 6]', '                        byte = self.rows15[15 * who + 5]'),
    ("self.stub('0DAE', byte - (byte >> 7) * 0x100 - 3) & 0xFF", "self.stub('0DAE', byte - 3) & 0xFF"),
    ("self.stub('0DAE', byte - (byte >> 7) * 0x100 - 3) & 0xFF", "self.stub('0DAE', byte - (byte >> 7) * 0x100 + 3) & 0xFF"),
    ("self.stub('0DAE', byte - (byte >> 7) * 0x100 - 3) & 0xFF", "self.stub('0DAE', byte - (byte >> 7) * 0x100 - 3)"),
    ('        at = 62 * self.w(0xD6E4 + 2 * side) + 2 * slot - 0x40 & 0xFFFF', '        at = 62 * self.w(0xD6E4 + 2 * side) + 2 * slot - 0x3E & 0xFFFF'),
    ('        at = 62 * self.w(0xD6E4 + 2 * side) + 2 * slot - 0x40 & 0xFFFF', '        at = 62 * self.w(0xD6E4 + side) + 2 * slot - 0x40 & 0xFFFF'),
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
