"""T370 (F365): the routines `0AB9:8663`, `9FD0` and `A8A0`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t370_check", ROOT / "runs/T370/check.py")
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
    ("        self.stub('8599', who, segment, at)", "        self.stub('8599', segment, who, at)"),
    ('        rec[at], rec[at + 1] = self.b(0xD32), self.b(0xD33)', '        rec[at], rec[at + 1] = self.b(0xD2C), self.b(0xD2D)'),
    ('        rec[at + 2], rec[at + 3] = rec[at], rec[at + 1]', '        rec[at + 2], rec[at + 3] = rec[at + 1], rec[at]'),
    ("        pick = self.stub('0000', rec[at + 7]) & 0xFF != 0", "        pick = self.stub('0000', rec[at + 6]) & 0xFF != 0"),
    ("        pick = self.stub('0000', rec[at + 7]) & 0xFF != 0", "        pick = self.stub('0000', rec[at + 7]) != 0"),
    ("        pick = self.stub('0000', rec[at + 7]) & 0xFF != 0", "        pick = self.stub('0000', rec[at + 7]) & 0xFF == 0"),
    ("        line = self.stub('1CBB', segment, at) & 0xFF", "        line = self.stub('1CBB', at, segment) & 0xFF"),
    ('        line -= line >> 7 << 8', '        line -= 0'),
    ('        rec[at + 5] = self.b(0xD0C8 + 2 * pick + line)', '        rec[at + 5] = self.b(0xD0C8 + 3 * pick + line)'),
    ('        rec[at + 5] = self.b(0xD0C8 + 2 * pick + line)', '        rec[at + 5] = self.b(0xD0C8 + line)'),
    ('        rec[at + 0xC], rec[at + 0xD] = self.b(0xD2C), self.b(0xD2D)', '        rec[at + 0xC], rec[at + 0xD] = self.b(0xD32), self.b(0xD33)'),
    ('        rec[at + 0x14] = rec[at + 0x15] = 0', '        rec[at + 0x14] = 0'),
    ('        rec[at + 0x11] = 0\n', '        rec[at + 0x12] = 0\n'),
    ('        rec[at + 0x17] = rec[at + 0x18] = 0', '        rec[at + 0x17] = 0'),
    ('        rec[at + 6] = 0\n', '        rec[at + 6] = 1\n'),
    ('        rec[at + 0x10] = 5', '        rec[at + 0x10] = 6'),
    ("        self.stub('052F', DS, 0x3D72, DS, 0xDD5C)", "        self.stub('052F', DS, 0x3D73, DS, 0xDD5C)"),
    ('        for i in range(1, 0x15):\n            shift', '        for i in range(1, 0x14):\n            shift'),
    ('shift = 1 if i <= 0xB else 2 if i <= 0xE else 3', 'shift = 1 if i <= 0xC else 2 if i <= 0xE else 3'),
    ('shift = 1 if i <= 0xB else 2 if i <= 0xE else 3', 'shift = 1 if i <= 0xB else 2 if i <= 0xF else 3'),
    ('shift = 1 if i <= 0xB else 2 if i <= 0xE else 3', 'shift = 1 if i <= 0xB else 3 if i <= 0xE else 3'),
    ("self.stub('1FF1', self.table_word(at + 2 * i - 2), i + shift, 0x3C)", "self.stub('1FF1', self.table_word(at + 2 * i), i + shift, 0x3C)"),
    ('        if 0xC > count:', '        if 0xC >= count:'),
    ('        i = 0xC\n', '        i = 0xB\n'),
    ('            cell = self.w(0xCCFD + 0x19 * (self.frame[8] | self.frame[9] << 8) - 0x19 * self.b(0xD56 + side))', '            cell = self.w(0xCCFD + 0x19 * (self.frame[8] | self.frame[9] << 8) - 0x19 * self.b(0xD57))'),
    ('            cell = self.w(0xCCFD + 0x19 * (self.frame[8] | self.frame[9] << 8) - 0x19 * self.b(0xD56 + side))', '            cell = self.w(0xCCFD + 0x19 * (self.frame[8] | self.frame[9] << 8) + 0x19 * self.b(0xD56 + side))'),
    ('            entry = self.table_word(pointer + 2 * i - 2)', '            entry = self.table_word(pointer + 2 * i)'),
    ("            if entry != cell and self.stub('4F89', entry) & 0xFF == 0:", "            if entry == cell and self.stub('4F89', entry) & 0xFF == 0:"),
    ("            if entry != cell and self.stub('4F89', entry) & 0xFF == 0:", "            if entry != cell and self.stub('4F89', entry) & 0xFF != 0:"),
    ("            if entry != cell and self.stub('4F89', entry) & 0xFF == 0:", "            if entry != cell and self.stub('4F89', entry) == 0:"),
    ('                self.setb(0xD076 + self.rows8[(entry << 3) + 7], i)', '                self.setb(0xD076 + self.rows8[(entry << 3) + 6], i)'),
    ('                self.setb(0xD076 + self.rows8[(entry << 3) + 7], i)', '                self.setb(0xD077 + self.rows8[(entry << 3) + 7], i)'),
    ('            if i == count:', '            if i == count + 1:'),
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
