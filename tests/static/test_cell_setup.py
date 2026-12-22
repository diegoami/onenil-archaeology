"""T378 (F373): the routine `0AB9:AEB8`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t378_check", ROOT / "runs/T378/check.py")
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
    ("        self.stub('00D5', 3, ROWS15_SEG, 15 * who + 0xB)", "        self.stub('00D5', 3, ROWS15_SEG, 15 * who + 0xA)"),
    ("        self.stub('00D5', 3, ROWS15_SEG, 15 * who + 0xB)", "        self.stub('00D5', 4, ROWS15_SEG, 15 * who + 0xB)"),
    ('        who = self.w(where + 0xE)', '        who = self.w(where + 0xC)'),
    ('        where = 0xCCEF + 0x19 * self.cell', '        where = 0xCCEF + 0x18 * self.cell'),
    ('        mine = self.w(0xD6E4 + 2 * self.side)', '        mine = self.w(0xD6E4 + self.side)'),
    ('        index = self.cell - self.b(0xD56 + self.side)', '        index = self.cell - self.b(0xD56)'),
    ("        flag = self.stub('0E7A', mine) & 0xFF\n", "        flag = self.stub('0E7A', mine)\n"),
    ("        if flag == 0:\n            self.stub('022E')", "        if flag != 0:\n            self.stub('022E')"),
    ('self.w(0xD6E4 + 2 * (self.side == 0))) & 0xFF != 0 and self.b(0xD074) == 0:', 'self.w(0xD6E4 + 2 * self.side)) & 0xFF != 0 and self.b(0xD074) == 0:'),
    ('self.w(0xD6E4 + 2 * (self.side == 0))) & 0xFF != 0 and self.b(0xD074) == 0:', 'self.w(0xD6E4 + 2 * (self.side == 0))) & 0xFF != 0 and self.b(0xD074) != 0:'),
    ("self.stub('ADD0', self.club_word(mine, 2 * index - 0x40), self.w(where + 0xE))", "self.stub('ADD0', self.club_word(mine, 2 * index - 0x3E), self.w(where + 0xE))"),
    ("self.stub('ADD0', self.club_word(mine, 2 * index - 0x40), self.w(where + 0xE))", "self.stub('ADD0', self.w(where + 0xE), self.club_word(mine, 2 * index - 0x40))"),
    ("self.stub('0F94', self.side, index, self.x, 0)", "self.stub('0F94', self.side, index, self.x, 1)"),
    ("self.stub('0F94', self.side, index, self.x, 0)", "self.stub('0F94', self.side, self.x, index, 0)"),
    ('        if self.w(where + 2) == self.w(0xD2E):', '        if self.w(where + 2) != self.w(0xD2E):'),
    ('            kept = self.w(0xD32)', '            kept = self.w(0xD30)'),
    ("        self.stub('8663', self.cell, DS, where)", "        self.stub('8663', DS, self.cell, where)"),
    ("        self.stub('67D0', 1, 1, DS, where)", "        self.stub('67D0', 1, 0, DS, where)"),
    ('            self.rows15[15 * self.w(where + 0xE) + 0xA] = 0', '            self.rows15[15 * self.w(where + 0xE) + 0xB] = 0'),
    ("            self.stub('53FB', self.w(where + 0xE))", "            self.stub('53FB', self.cell)"),
    ('            self.setw(0xD146 + 0x28 * self.side + 2 * index, 0x2747)', '            self.setw(0xD146 + 0x28 * self.side + 2 * index, 0x2746)'),
    ('            self.setw(0xD146 + 0x28 * self.side + 2 * index, 0x2747)', '            self.setw(0xD146 + 0x27 * self.side + 2 * index, 0x2747)'),
    ("        self.stub('186C', self.w(where + 0xE))", "        self.stub('186C', self.w(where + 2))"),
    ('        if self.rows8[8 * self.w(where + 0xE) + 7] == 0 and self.b(0xD6DD) != 0 and self.b(0xD6DE + self.side) == 0:', '        if self.rows8[8 * self.w(where + 0xE) + 6] == 0 and self.b(0xD6DD) != 0 and self.b(0xD6DE + self.side) == 0:'),
    ('self.b(0xD6DD) != 0 and self.b(0xD6DE + self.side) == 0:', 'self.b(0xD6DD) == 0 and self.b(0xD6DE + self.side) == 0:'),
    ('self.b(0xD6DD) != 0 and self.b(0xD6DE + self.side) == 0:', 'self.b(0xD6DD) != 0 and self.b(0xD6DE + self.side) != 0:'),
    ('            self.setb(0xD6DE + self.side, 1)', '            self.setb(0xD6DF + self.side, 1)'),
    ('            self.setb(0xD6E0 + self.side, self.b(0xD6E0 + self.side) - 1)', '            self.setb(0xD6E0 + self.side, self.b(0xD6E0 + self.side) + 1)'),
    ('        self.setw(where + 2, kept)', '        self.setw(where + 4, kept)'),
    ("        for club in range(2):\n            if self.stub('0E7A', self.w(0xD6E4 + 2 * club)) & 0xFF != 0 and", "        for club in range(1):\n            if self.stub('0E7A', self.w(0xD6E4 + 2 * club)) & 0xFF != 0 and"),
    ("self.stub('4F89', self.w(0xCF5E + 10 * club)) & 0xFF != 0:", "self.stub('4F89', self.w(0xCF5E + 10 * club)) & 0xFF == 0:"),
    ("self.stub('4F89', self.w(0xCF5E + 10 * club)) & 0xFF != 0:", "self.stub('4F89', self.w(0xCF5E + 9 * club)) & 0xFF != 0:"),
    ('self.setw(0xCF5E + 10 * club, self.club_word(self.w(0xD6E4 + 2 * club), -0x3E))', 'self.setw(0xCF5E + 10 * club, self.club_word(self.w(0xD6E4 + 2 * club), -0x40))'),
    ("        self.stub('164F')", "        self.stub('4F89', 0)"),
    ('            if marks[club]:\n                self.setw(0xCF5E + 10 * club, 0)', '            if not marks[club]:\n                self.setw(0xCF5E + 10 * club, 0)'),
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
