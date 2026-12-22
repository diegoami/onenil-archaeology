"""T382 (F377): the release pay-off `0AB9:A0A4`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t382_check", ROOT / "runs/T382/check.py")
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
    ('        who = self.word(LIST_SEG, offset + 2 * index - 2)', '        who = self.word(LIST_SEG, offset + 2 * index)'),
    ('        row, rows15 = 15 * who, self.tables[ROWS15_SEG]', '        row, rows15 = 14 * who, self.tables[ROWS15_SEG]'),
    ('        word = row & 0xFF00 | (rows15[row + 0xD] == 3)', '        word = row & 0xFF00 | (rows15[row + 0xD] != 3)'),
    ('        word = row & 0xFF00 | (rows15[row + 0xD] == 3)', '        word = row & 0xFF00 | (rows15[row + 0xC] == 3)'),
    ('        word = row & 0xFF00 | (rows15[row + 0xD] == 3)', '        word = (rows15[row + 0xD] == 3)'),
    ("        if self.stub('0098', word, CS, 0xA068) & 0xFF != 0:", "        if self.stub('0098', word, CS, 0xA068) & 0xFF == 0:"),
    ("        if self.stub('0098', word, CS, 0xA068) & 0xFF != 0:", "        if self.stub('0098', word, CS, 0xA068) != 0:"),
    ("        self.stub('0B53', CS, 0xA081)", "        self.stub('0B53', CS, 0xA082)"),
    ("        self.stub('44DC', who)", "        self.stub('44DC', index)"),
    ("        if self.stub('06E5', SS, TEXT) & 0xFF == 0:\n            return\n        kind", "        if self.stub('06E5', SS, TEXT) & 0xFF != 0:\n            return\n        kind"),
    ('        if rows15[row + 0xC] > 0:', '        if rows15[row + 0xC] > 1:'),
    ('        if rows15[row + 0xC] > 0:', '        if rows15[row + 0xB] > 0:'),
    ("            low = self.stub('483C', rows15[row + 9])", "            low = self.stub('483C', rows15[row + 8])"),
    ("            self.calls.append(('0A2A', rows15[row + 0xC], high, low, 0))", "            self.calls.append(('0A2A', rows15[row + 0xC], low, high, 0))"),
    ("            self.calls.append(('0A2A', rows15[row + 0xC], high, low, 0))", "            self.calls.append(('0A2A', rows15[row + 0xC], high, low, 1))"),
    ('            kind = 1 + (self.tables[ROWS8_SEG][8 * who] != self.b(0xDCBA))', '            kind = 1 + (self.tables[ROWS8_SEG][8 * who] == self.b(0xDCBA))'),
    ('            kind = 1 + (self.tables[ROWS8_SEG][8 * who] != self.b(0xDCBA))', '            kind = 2 + (self.tables[ROWS8_SEG][8 * who] != self.b(0xDCBA))'),
    ("            self.stub('0B53', CS, 0xA08D)", "            self.stub('0B53', CS, 0xA08C)"),
    ("            self.stub('07C9', high, low)", "            self.stub('07C9', low, high)"),
    ("            self.stub('0BD2', CS, 0xA09F)", "            self.stub('0BD2', CS, 0xA09E)"),
    ("            if self.stub('06E5', SS, TEXT) & 0xFF == 0 or self.stub('3875', kind, high, low) & 0xFF != 0:", "            if self.stub('06E5', SS, TEXT) & 0xFF == 0 or self.stub('3875', kind, high, low) & 0xFF == 0:"),
    ("self.stub('3875', kind, high, low) & 0xFF != 0:", "self.stub('3875', kind, low, high) & 0xFF != 0:"),
    ('            at = 0x5E * kind - 0x24', '            at = 0x5E * kind - 0x22'),
    ('            at = 0x5E * kind - 0x24', '            at = 0x5D * kind - 0x24'),
    ('            total = self.word(PENDING_SEG, at + 2) + high + (total >> 16)', '            total = self.word(PENDING_SEG, at + 2) + high'),
    ('            total = self.word(PENDING_SEG, at) + low', '            total = self.word(PENDING_SEG, at) + high'),
    ('        club = self.b(0xDCB9 + self.tables[REC_SEG][4])', '        club = self.b(0xDCB9 + self.tables[REC_SEG][5])'),
    ("        self.stub('6447', who, club, 0, kind, 0)", "        self.stub('6447', who, club, 0, 0, kind)"),
    ("        self.stub('67BD', segment, offset, index)", "        self.stub('67BD', offset, segment, index)"),
    ('        clubs[0x3E * club - 0xC] = clubs[0x3E * club - 0xC] - 1 & 0xFF', '        clubs[0x3E * club - 0xB] = clubs[0x3E * club - 0xB] - 1 & 0xFF'),
    ('        clubs[0x3E * club - 0xC] = clubs[0x3E * club - 0xC] - 1 & 0xFF', '        clubs[0x3E * club - 0xC] = clubs[0x3E * club - 0xC] + 1 & 0xFF'),
    ('TEXT = 0xFDDC', 'TEXT = 0xFDDD'),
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
