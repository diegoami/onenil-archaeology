"""T366 (F361): the routine `0AB9:DBC6`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t366_check", ROOT / "runs/T366/check.py")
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
    ("        draw = self.stub('076D', 10) + 1", "        draw = self.stub('076D', 10)"),
    ("        draw = self.stub('076D', 10) + 1", "        draw = self.stub('076D', 9) + 1"),
    ('pick = [self.b(0xD00 + draw) + self.b(0xD56), draw + self.b(0xD57)]', 'pick = [self.b(0xD00 + draw) + self.b(0xD57), draw + self.b(0xD56)]'),
    ('pick = [self.b(0xD00 + draw) + self.b(0xD56), draw + self.b(0xD57)]', 'pick = [self.b(0xD01 + draw) + self.b(0xD56), draw + self.b(0xD57)]'),
    ('pick = [self.b(0xD00 + draw) + self.b(0xD56), draw + self.b(0xD57)]', 'pick = [self.b(0xD00 + draw) + self.b(0xD56), self.b(0xD57)]'),
    ("        if self.stub('1CA1', DS, self.cell(pick[1])) & 0xFF != 0 or self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0:", "        if self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0 or self.stub('1CA1', DS, self.cell(pick[1])) & 0xFF != 0:"),
    ("        if self.stub('1CA1', DS, self.cell(pick[1])) & 0xFF != 0 or self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0:", "        if self.stub('1CA1', DS, self.cell(pick[1])) != 0 or self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0:"),
    ("        if self.stub('1CA1', DS, self.cell(pick[1])) & 0xFF != 0 or self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0:", "        if self.stub('1CA1', DS, self.cell(pick[1])) & 0xFF != 0 and self.stub('1CA1', DS, self.cell(pick[0])) & 0xFF != 0:"),
    ('        there, other = self.cell(pick[side]), self.cell(pick[side == 0])', '        there, other = self.cell(pick[side == 0]), self.cell(pick[side])'),
    ("        first = self.stub('1AE2', 0xE, DS, other)", "        first = self.stub('1AE2', 0xF, DS, other)"),
    ("        if self.stub('1AE2', 6, DS, there) >= first:", "        if self.stub('1AE2', 6, DS, there) > first:"),
    ("        if self.stub('1AE2', 6, DS, there) >= first:", "        if self.stub('1AE2', 7, DS, there) >= first:"),
    ("        if self.stub('1A4C', 4, DS, there) & 0xFF == 0 and self.stub('0D1C', 0x14) & 0xFF == 0:", "        if self.stub('1A4C', 4, DS, there) & 0xFF == 0 or self.stub('0D1C', 0x14) & 0xFF == 0:"),
    ("self.stub('0D1C', 0x14) & 0xFF == 0:", "self.stub('0D1C', 0x15) & 0xFF == 0:"),
    ("first = self.stub('076D', self.stub('4E0C', self.w(other + 0xE)) & 0xFF)", "first = self.stub('076D', self.stub('4E0C', self.w(other + 0xE)))"),
    ("first = self.stub('076D', self.stub('4E0C', self.w(other + 0xE)) & 0xFF)", "first = self.stub('076D', self.stub('4E0C', self.w(other + 0xC)) & 0xFF)"),
    ("self.stub('076D', self.stub('4E0C', self.w(there + 0xE)) & 0xFF) ^ 0x8000 <= first ^ 0x8000:", "self.stub('076D', self.stub('4E0C', self.w(there + 0xE)) & 0xFF) <= first:"),
    ("self.stub('076D', self.stub('4E0C', self.w(there + 0xE)) & 0xFF) ^ 0x8000 <= first ^ 0x8000:", "self.stub('076D', self.stub('4E0C', self.w(there + 0xE)) & 0xFF) ^ 0x8000 < first ^ 0x8000:"),
    ('        self.setb(0xD0A0, pick[side])', '        self.setb(0xD0A0, pick[side == 0])'),
    ('        self.setb(0xD09F, pick[side == 0])', '        self.setb(0xD09F, pick[side])'),
    ('        self.setb(0xD0A0, pick[side])', '        self.setb(0xD09F, pick[side])'),
    ('        return 0xCCEF + 0x19 * number', '        return 0xCCEF + 0x18 * number'),
    ('        return 0xCCEF + 0x19 * number', '        return 0xCCF0 + 0x19 * number'),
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
