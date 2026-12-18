"""T281 (F276): six routines of the match engine's penalty shoot-out and its screens (`0AB9:7E73`, `7EBE`, `88DA`, `8256`, `8354`, `95D1`): the listing, the rule against the
routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t281_check", ROOT / "runs/T281/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(160)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_13.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_13.asm']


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
    ("        self.setb(0xD0AE, 0x1F)", "        self.setb(0xD0AE, 0x1E)"),
    ("        self.setb(0xD0B2, 0x59)", "        self.setb(0xD0B2, 0x5A)"),
    ("        self.setb(0xD0B9, 0)\n        self.setb(0xD0AC, 0xF)", "        self.setb(0xD0B9, 1)\n        self.setb(0xD0AC, 0xF)"),
    ("        self.setb(0xD0AC, 0xF)", "        self.setb(0xD0AC, 0xE)"),
    ("        self.stub('1E14', 0x3E)", "        self.stub('1E14', 0x3F)"),
    ("        self.setb(0xD0BA, 1)\n        if self.b(0xD1CB) != 0:", "        self.setb(0xD0BA, 0)\n        if self.b(0xD1CB) != 0:"),
    ("        if self.b(0xD1CB) != 0:\n            self.stub('D5D6', 1)", "        if self.b(0xD1CB) == 0:\n            self.stub('D5D6', 1)"),
    ("            self.stub('D5D6', 1)", "            self.stub('D5D6', 2)"),
    ("        self.setb(0xD09F, self.b(SLOTS + other) + 10)", "        self.setb(0xD09F, self.b(SLOTS + other) + 9)"),
    ("        self.start(s8(self.b(0xD0AD)))", "        self.start(self.b(0xD0AD))"),
    ("        self.start(1 if self.b(0xD0AD) == 0 else 0)", "        self.start(0 if self.b(0xD0AD) == 0 else 1)"),
    ("        self.setb(0xD0C9, self.b(0xDA93 + 3 * second))", "        self.setb(0xD0C9, self.b(0xDA93 + 3 * first))"),
    ("        self.setb(0xD0CB, self.b(0xDA95 + 3 * second))", "        self.setb(0xD0CB, self.b(0xDA94 + 3 * second))"),
    ("        self.setb(0xD0C8, self.b(0xDA93 + 3 * first))", "        self.setb(0xD0C8, self.b(0xDA93 + 3 * second))"),
    ("        self.setb(0xD0CA, self.b(0xDA95 + 3 * first))", "        self.setb(0xD0CA, self.b(0xDA94 + 3 * first))"),
    ("        if self.b(0xD0C9) == self.b(0xD0C8):", "        if self.b(0xD0C9) != self.b(0xD0C8):"),
    ("            self.setb(0xD0C8, self.b(0xDA94 + 3 * first))", "            self.setb(0xD0C8, self.b(0xDA94 + 3 * second))"),
    ("        elif self.b(0xD0C9) == self.b(0xD0CA):", "        elif self.b(0xD0C9) == self.b(0xD0CB):"),
    ("            self.setb(0xD0CA, self.b(0xDA94 + 3 * first))", "            self.setb(0xD0CA, self.b(0xDA95 + 3 * first))"),
    ("        if self.b(0xD0C8) == self.b(0xD0CB):", "        if self.b(0xD0C8) == self.b(0xD0CA):"),
    ("            self.setb(0xD0CB, self.b(0xDA94 + 3 * second))", "            self.setb(0xD0CB, self.b(0xDA94 + 3 * first))"),
    ("        for k in range(1, 12):", "        for k in range(1, 11):"),
    ("(self.b(SLOTS + self.side()) + k) & 0xFF", "(self.b(SLOTS + self.side()) - k) & 0xFF"),
    ("self.fr[FRAME_LOW + 12 * self.side() + k - 0x1A] =", "self.fr[FRAME_LOW + 11 * self.side() + k - 0x1A] ="),
    ("combinations(range(1, 12), 2)", "combinations(range(1, 11), 2)"),
    ("first = self.stub('1AE2', 0x15, DS, RECORDS + RECORD_SIZE * self.fb(12 * self.side() + i - 0x1A))", "first = self.stub('1AE2', 0x14, DS, RECORDS + RECORD_SIZE * self.fb(12 * self.side() + i - 0x1A))"),
    ("second = self.stub('1AE2', 0x15, DS, RECORDS + RECORD_SIZE * self.fb(12 * self.side() + j - 0x1A))", "second = self.stub('1AE2', 0x15, DS, RECORDS + RECORD_SIZE * self.fb(12 * self.side() + i - 0x1A))"),
    ("            if second & 0xFFFF > first & 0xFFFF:", "            if second & 0xFFFF >= first & 0xFFFF:"),
    ("            if second & 0xFFFF > first & 0xFFFF:", "            if second & 0xFF > first & 0xFF:"),
    ("            if second & 0xFFFF > first & 0xFFFF:", "            if first & 0xFFFF > second & 0xFFFF:"),
    ("self.fr[a], self.fr[b] = self.fr[b], self.fr[a]", "self.fr[a] = self.fr[b]"),
    ("self.stub('00D6', self.fr[FRAME_LOW - 2] + 256 * self.fr[FRAME_LOW - 1], self.b(0xD0C8 + side))", "self.stub('00D6', self.fr[FRAME_LOW - 2], self.b(0xD0C8 + side))"),
    ("self.stub('00D6', self.fr[FRAME_LOW - 2] + 256 * self.fr[FRAME_LOW - 1], self.b(0xD0C8 + side))", "self.stub('00D6', self.fr[FRAME_LOW - 2] + 256 * self.fr[FRAME_LOW - 1], self.b(0xD0C9 + side))"),
    ("        self.setb(0xD0AC, -self.fb(-0x1F))", "        self.setb(0xD0AC, self.fb(-0x1F))"),
    ("        pos = self.fb(side - 0x1E)\n        self.stub('57E3'", "        pos = self.fb(side - 0x1D)\n        self.stub('57E3'"),
    ("self.stub('57E3', self.fb(12 * side + pos - 0x1A), 0xA)", "self.stub('57E3', self.fb(12 * side + pos - 0x1A), 0xB)"),
    ("self.stub('048C', SS, FRAME + side - 0x1E, 1, 0xB, 1)", "self.stub('048C', SS, FRAME + side - 0x1E, 1, 0xA, 1)"),
    ("self.stub('048C', SS, FRAME + side - 0x1E, 1, 0xB, 1)", "self.stub('048C', SS, FRAME + side - 0x1F, 1, 0xB, 1)"),
    ("& 0xFF == 0:\n                break", "& 0xFF != 0:\n                break"),
    ("self.stub('1CA1', DS, RECORDS + RECORD_SIZE * self.fb(12 * side + pos - 0x1A))", "self.stub('1CA1', DS, RECORDS + RECORD_SIZE * self.fb(12 * side + pos - 0x19))"),
    ("        self.setb(0xD0B8, 0)\n        self.wait_until", "        self.setb(0xD0B8, 1)\n        self.wait_until"),
    ("        self.setb(0xD0B7, True)", "        self.setb(0xD0B8, True)"),
    ("lambda: self.b(0xD0B7) == 0", "lambda: self.b(0xD0B7) != 0"),
    ("        self.stub('1C7E', 0)", "        self.stub('1C7E', 1)"),
    ("lambda: self.w(0xCF51) == 0", "lambda: self.b(0xCF51) == 0"),
    ("self.stub('052F', DS, 0x145E, DS, 0xDD5C)", "self.stub('052F', DS, 0x145F, DS, 0xDD5C)"),
    ("self.stub('052F', DS, 0x2EF0, DS, 0xDD5C)", "self.stub('052F', DS, 0x2EF1, DS, 0xDD5C)"),
    ("slot = self.b(0xBE9 + self.b(0xBE8))", "slot = self.b(0xBE8 + self.b(0xBE8))"),
    ("self.w(0xDD5C) + 2 * slot + 0x27E", "self.w(0xDD5C) + slot + 0x27E"),
    ("self.w(0xDD5C) + 2 * slot + 0x27E", "self.w(0xDD5C) + 2 * slot + 0x27F"),
    ("self.stub('034B', self.w(0xDD5E)", "self.stub('034B', self.w(0xDD5C)"),
    ("0x70, 1)", "0x71, 1)"),
    ("self.stub('0F8B', DS, 0xBE8, 4)", "self.stub('0F8B', DS, 0xBE8, 5)"),
    ("            if self.b(0xDE88) == 0xD:", "            if self.b(0xDE88) == 0xC:"),
    ("self.setb(0x9A2A, 1 if self.b(0x9A2A) == 0 else 0)", "self.setb(0x9A2A, 0 if self.b(0x9A2A) == 0 else 1)"),
    ("            if self.b(0xDE88) == 2:\n                break", "            if self.b(0xDE88) == 3:\n                break"),
    ("self.rows15[(15 * club & 0xFFFF) + 0xC] = self.b(0xBE8)", "self.rows15[(15 * club & 0xFFFF) + 0xB] = self.b(0xBE8)"),
    ("self.rows15[(15 * club & 0xFFFF) + 0xC] = self.b(0xBE8)", "self.rows15[(16 * club & 0xFFFF) + 0xC] = self.b(0xBE8)"),
    ("        self.stub('95B3', club)", "        self.stub('95B3', club + 1)"),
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
