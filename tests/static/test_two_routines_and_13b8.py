"""T402 (F397): `0AB9:3155` and `21D7` and the signedness of `13B8`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t402_check", ROOT / "runs/T402/check.py")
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
    ('            for i in range(low + 1, low + 0xC):', '            for i in range(low + 1, low + 0xB):'),
    ('            for i in range(low + 1, low + 0xC):', '            for i in range(low, low + 0xC):'),
    ('                self.setw(at + 0xA, self.w(0xA3A + 2 * self.rows8[8 * self.w(at + 0xE) + 6]))', '                self.setw(at + 0xA, self.w(0xA3A + 2 * self.rows8[8 * self.w(at + 0xE) + 5]))'),
    ('                self.setw(at + 0xA, self.w(0xA3A + 2 * self.rows8[8 * self.w(at + 0xE) + 6]))', '                self.setw(at + 0xA, self.w(0xA3A + self.rows8[8 * self.w(at + 0xE) + 6]))'),
    ('                if i > low + 1 and self.w(at + 0xA) == self.w(self.cell(previous) + 0xA):', '                if i > low and self.w(at + 0xA) == self.w(self.cell(previous) + 0xA):'),
    ('                if i > low + 1 and self.w(at + 0xA) == self.w(self.cell(previous) + 0xA):', '                if i > low + 1 and self.w(at + 0xA) != self.w(self.cell(previous) + 0xA):'),
    ('                    if abs(byte - (byte >> 7) * 0x100) > 4:', '                    if abs(byte - (byte >> 7) * 0x100) >= 4:'),
    ('                    if abs(byte - (byte >> 7) * 0x100) > 4:', '                    if byte > 4:'),
    ('self.setb(at + 0xA, self.b(at + 0xA) - 3 * self.signed(', 'self.setb(at + 0xA, self.b(at + 0xA) - 2 * self.signed('),
    ('self.signed(self.b(0xA338 + (byte < 0x80)))', 'self.signed(self.b(0xA339 - (byte < 0x80)))'),
    ('                        self.setb(self.cell(previous) + 0xB, self.b(self.cell(previous) + 0xB) - 3)', '                        self.setb(self.cell(previous) + 0xA, self.b(self.cell(previous) + 0xA) - 3)'),
    ('                        self.setb(at + 0xA, self.b(at + 0xA) + 3)', '                        self.setb(at + 0xA, self.b(at + 0xA) - 3)'),
    ('                        self.setb(self.cell(previous) + 0xA, self.b(self.cell(previous) + 0xA) - 3)\n                previous = i', '                        self.setb(self.cell(previous) + 0xB, self.b(self.cell(previous) + 0xB) - 3)\n                previous = i'),
    ('            self.setb(0xD0A4 + side, low + 1)', '            self.setb(0xD0A4 + side, low + 2)'),
    ('            self.setb(0xD0A2 + side, 0)\n            best', '            self.setb(0xD0A2 + side, 1)\n            best'),
    ('            best, second = 0x64, 0x64', '            best, second = 0x63, 0x64'),
    ('            best, second = 0x64, 0x64', '            best, second = 0x64, 0x65'),
    ('            for i in range(2, 0xC):', '            for i in range(1, 0xC):'),
    ('            for i in range(2, 0xC):', '            for i in range(2, 0xB):'),
    ('or self.b(0xD09F) == self.b(at + 7) or self.b(at + 0x13) == 0xD:', 'or self.b(0xD09F) != self.b(at + 7) or self.b(at + 0x13) == 0xD:'),
    ('or self.b(0xD09F) == self.b(at + 7) or self.b(at + 0x13) == 0xD:', 'or self.b(0xD09F) == self.b(at + 7) or self.b(at + 0x13) == 0xC:'),
    ("self.stub('1CA1', DS, at) & 0xFF != 0 or", "self.stub('1CA1', DS, at) != 0 or"),
    ('                score = abs(self.signed(self.b(at)) - self.signed(self.b(0xCF46)))', '                score = abs(self.b(at) - self.signed(self.b(0xCF46)))'),
    ('+ abs(self.signed(self.b(at + 1)) - self.signed(self.b(0xCF47)))', '+ abs(self.signed(self.b(at + 1)) - self.signed(self.b(0xCF46)))'),
    ('                if score < best:', '                if score <= best:'),
    ('                    self.setb(0xD0A4 + side, self.b(at + 7))', '                    self.setb(0xD0A2 + side, self.b(at + 7))'),
    ("                first = self.signed(self.stub('1ECC', DS, at) & 0xFF) * self.signed(self.b(0xCF47)) & 0xFFFF", "                first = self.signed(self.stub('1ECC', DS, at) & 0xFF) * self.signed(self.b(0xCF46)) & 0xFFFF"),
    ("                other = self.signed(self.stub('1ECC', DS, at) & 0xFF) * self.signed(self.b(at + 1)) & 0xFFFF", "                other = self.signed(self.stub('1ECC', DS, at) & 0xFF) * self.signed(self.b(at)) & 0xFFFF"),
    ('                if other ^ 0x8000 < first ^ 0x8000 and score < second:', '                if other ^ 0x8000 > first ^ 0x8000 and score < second:'),
    ('                if other ^ 0x8000 < first ^ 0x8000 and score < second:', '                if other < first and score < second:'),
    ('                if other ^ 0x8000 < first ^ 0x8000 and score < second:', '                if other ^ 0x8000 < first ^ 0x8000 and score <= second:'),
    ('                    self.setb(0xD0A2 + side, self.b(at + 7))\n                    second', '                    self.setb(0xD0A4 + side, self.b(at + 7))\n                    second'),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


def test_t371_model_of_13b8_holds_on_the_answers_of_0x8000_and_above():
    assert check.t371_problems() == []


def test_a_13b8_rule_with_the_new_value_signed_is_found():
    src = (check.ROOT / 'runs/T371/model.py').read_text()
    old = "        v = values['value'].pop(0) & 0xFFFF\n"
    assert src.count(old) == 1
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, "        v = (values['value'].pop(0) & 0xFFFF ^ 0x8000) - 0x8000\n"), 'mutant', 'exec'), mod.__dict__)
    assert check.t371_problems(model=mod) != []


def test_a_13b8_rule_with_the_kept_value_unsigned_is_found():
    src = (check.ROOT / 'runs/T371/model.py').read_text()
    old = "        if (current ^ 0x8000) - 0x8000 < v:\n"
    assert src.count(old) == 1
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, "        if current < v:\n"), 'mutant', 'exec'), mod.__dict__)
    assert check.t371_problems(model=mod) != []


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
