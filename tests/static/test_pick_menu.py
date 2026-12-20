"""T362 (F357): the menu `0AB9:B6BD`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t362_check", ROOT / "runs/T362/check.py")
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
    ('        if self.record[0xF6] != 0:', '        if self.record[0xF5] != 0:'),
    ('        if self.record[0xF6] != 0:', '        if self.record[0xF6] == 0:'),
    ("            self.setw(0xCF5E + 10 * self.club, self.stub('13B8', self.club))\n        else:", "            self.setw(0xCF5C + 10 * self.club, self.stub('13B8', self.club))\n        else:"),
    ("            self.stub('1455', self.club, self.b(0x9F6 + self.mode), self.mode)\n\n    def screen", "            self.stub('1455', self.club, self.b(0x9F7 + self.mode), self.mode)\n\n    def screen"),
    ("self.stub('0A12', self.w(first + 2), self.w(first), self.w(second + 2), self.w(second), 0xFA0)", "self.stub('0A12', self.w(first), self.w(first + 2), self.w(second + 2), self.w(second), 0xFA0)"),
    ("self.stub('0A12', self.w(first + 2), self.w(first), self.w(second + 2), self.w(second), 0xFA0)", "self.stub('0A12', self.w(first + 2), self.w(first), self.w(second + 2), self.w(second), 0xFA1)"),
    ('        self.screen_pointers(0xDD58, 0xDD60)\n        saved', '        self.screen_pointers(0xDD60, 0xDD58)\n        saved'),
    ('        self.setb(0x9A2A, self.mode != 1)', '        self.setb(0x9A2A, self.mode == 1)'),
    ("        if self.mode == 1 and (self.stub('4F89', self.cell()) & 0xFF != 0 or self.stub('577F', self.club, 1) > 0xB):", "        if self.mode == 1 and (self.stub('4F89', self.cell()) & 0xFF == 0 or self.stub('577F', self.club, 1) > 0xB):"),
    ("self.stub('577F', self.club, 1) > 0xB):", "self.stub('577F', self.club, 1) >= 0xB):"),
    ("self.stub('577F', self.club, 1) > 0xB):", "self.stub('577F', self.club, 2) > 0xB):"),
    ("        if self.stub('4F89', self.cell()) & 0xFF != 0 or self.stub('577F', self.club, self.mode) > 0xB:", "        if self.stub('4F89', self.cell()) & 0xFF != 0 and self.stub('577F', self.club, self.mode) > 0xB:"),
    ("self.stub('577F', self.club, self.mode) > 0xB:", "self.stub('577F', self.club, self.mode) > 0xC:"),
    ("self.stub('577F', self.club, self.mode) > 0xB:", "self.stub('577F', self.mode, self.club) > 0xB:"),
    ('        for i in range(1, 0xC):\n            if self.cell() == self.team_word(i)', '        for i in range(1, 0xB):\n            if self.cell() == self.team_word(i)'),
    ('        for i in range(1, 0xC):\n            if self.cell() == self.team_word(i)', '        for i in range(0, 0xC):\n            if self.cell() == self.team_word(i)'),
    ("            if self.cell() == self.team_word(i) and self.stub('4F89', self.team_word(i)) & 0xFF == 0:", "            if self.cell() == self.team_word(i) and self.stub('4F89', self.team_word(i)) & 0xFF != 0:"),
    ('                self.selection = i\n', '                self.selection = i + 1\n'),
    ('        if self.selection != 0:\n            target = self.team_word(self.selection)', '        if self.selection != 1:\n            target = self.team_word(self.selection)'),
    ('            target = 0\n            self.selection = 1', '            target = 0\n            self.selection = 2'),
    ('            self.setb(0xDE88, 0)\n            for text in', '            self.setb(0xDE88, 1)\n            for text in'),
    ('for text in (0x22BE, 0x6370, 0x25B2) + (0x23A4,) * (self.mode != 1):', 'for text in (0x6370, 0x22BE, 0x25B2) + (0x23A4,) * (self.mode != 1):'),
    ('for text in (0x22BE, 0x6370, 0x25B2) + (0x23A4,) * (self.mode != 1):', 'for text in (0x22BE, 0x6370, 0x25B2) + (0x23A4,) * (self.mode == 1):'),
    ("self.stub('0EE3', self.w(0xD6E4 + 2 * self.club), 0x17, 0x3C)", "self.stub('0EE3', self.w(0xD6E4 + 2 * self.club), 0x18, 0x3C)"),
    ("            for i in range(1, 0xC):\n                self.stub('1FF1', self.team_word(i), i + 1, 0x3C)", "            for i in range(1, 0xC):\n                self.stub('1FF1', self.team_word(i), i, 0x3C)"),
    ("            for i in range(1, 0xC):\n                self.stub('1FF1'", "            for i in range(1, 0xB):\n                self.stub('1FF1'"),
    ("self.stub('95B3', self.team_word(self.selection))", "self.stub('95B3', self.team_word(self.selection + 1))"),
    ("self.stub('0203', self.selection + 1, 0x3B, 0xE)", "self.stub('0203', self.selection, 0x3B, 0xE)"),
    ("self.stub('041B', 3, DS, self.mode * 0xB + 0xC6B, 0x19, 0xB, DS, SCREEN)", "self.stub('041B', 3, DS, self.mode * 0xA + 0xC6B, 0x19, 0xB, DS, SCREEN)"),
    ("            if self.mode == 1:\n                self.stub('039D', CS, 0xB6B5, 0x19, 0x13, DS, SCREEN)", "            if self.mode != 1:\n                self.stub('039D', CS, 0xB6B5, 0x19, 0x13, DS, SCREEN)"),
    ("self.stub('039D', CS, 0xB6B5, 0x19, 0x13, DS, SCREEN)", "self.stub('039D', CS, 0xB6B5, 0x19, 0x14, DS, SCREEN)"),
    ("self.stub('039D', DS, self.mode * 0xB + 0xC6B, 0x14, 0x3E, DS, SCREEN)", "self.stub('039D', DS, self.mode * 0xB + 0xC6B, 0x14, 0x3D, DS, SCREEN)"),
    ("            self.screen_pointers(SCREEN, 0xDD58)\n            self.stub('19A6', 0xA)", "            self.screen_pointers(0xDD58, SCREEN)\n            self.stub('19A6', 0xA)"),
    ("self.stub('19A6', 0xA)", "self.stub('19A6', 0xB)"),
    ("            if self.stub('0C58') & 0xFF == 0:\n                done = True", "            if self.stub('0C58') & 0xFF != 0:\n                done = True"),
    ("            if self.stub('0C58') & 0xFF == 0:", "            if self.stub('0C58') == 0:"),
    ('                done = self.b(0xDE88) in (1, 2)', '                done = self.b(0xDE88) in (1, 3)'),
    ('                done = self.b(0xDE88) in (1, 2)', '                done = self.b(0xDE88) in (2,)'),
    ('            if self.b(0xDE88) == 0xD:\n                self.setb(0x9A2A, self.b(0x9A2A) == 0)', '            if self.b(0xDE88) == 0xD:\n                self.setb(0x9A2A, self.b(0x9A2A) != 0)'),
    ('            elif self.b(0xDE88) == 0x20 and self.mode != 1:', '            elif self.b(0xDE88) == 0x20 and self.mode == 1:'),
    ('            elif self.b(0xDE88) == 0x20 and self.mode != 1:', '            elif self.b(0xDE88) == 0x21 and self.mode != 1:'),
    ("                self.screen_pointers(0xDD60, 0xDD58)\n                self.stub('052F', DS, 0x4EDA, DS, 0xDD58)", "                self.screen_pointers(0xDD58, 0xDD60)\n                self.stub('052F', DS, 0x4EDA, DS, 0xDD58)"),
    ("self.stub('052F', DS, 0x4EDA, DS, 0xDD58)", "self.stub('052F', DS, 0x4EDA, DS, 0xDD5C)"),
    ("            elif self.stub('1986', self.b(0xDE88)) & 0xFF == 0x43:", "            elif self.stub('1986', self.b(0xDE88)) & 0xFF == 0x44:"),
    ("            elif self.stub('1986', self.b(0xDE88)) & 0xFF == 0x43:\n                self.refresh()\n                target = self.cell()", "            elif self.stub('1986', self.b(0xDE88)) & 0xFF == 0x43:\n                self.refresh()\n                target = self.team_word(self.selection)"),
    ("            elif self.b(0xDE88) == 2 and self.stub('4F89', self.team_word(self.selection)) & 0xFF == 0:", "            elif self.b(0xDE88) == 1 and self.stub('4F89', self.team_word(self.selection)) & 0xFF == 0:"),
    ("            elif self.b(0xDE88) == 2 and self.stub('4F89', self.team_word(self.selection)) & 0xFF == 0:", "            elif self.b(0xDE88) == 2 and self.stub('4F89', self.team_word(self.selection)) & 0xFF != 0:"),
    ('                target = self.team_word(self.selection)\n                done = True', '                target = self.team_word(self.selection + 1)\n                done = True'),
    ("            self.stub('0EC4', SS, SELECTION, 0xB)", "            self.stub('0EC4', SS, SELECTION, 0xC)"),
    ('        self.screen_pointers(0xDD60, 0xDD58)\n        self.setb(0x9A2A, saved)', '        self.screen_pointers(0xDD60, 0xDD58)\n        self.setb(0x9A2A, 0)'),
    ('        at = 62 * self.w(0xD6E4 + 2 * self.club) + 2 * i - 0x40 & 0xFFFF', '        at = 62 * self.w(0xD6E4 + 2 * self.club) + 2 * i - 0x3E & 0xFFFF'),
    ('        at = 62 * self.w(0xD6E4 + 2 * self.club) + 2 * i - 0x40 & 0xFFFF', '        at = 62 * self.w(0xD6E4 + self.club) + 2 * i - 0x40 & 0xFFFF'),
    ('        return self.w(0xCF5C + 10 * self.club + 2 * self.mode)', '        return self.w(0xCF5C + 10 * self.club + self.mode)'),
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
