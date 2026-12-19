"""T326 (F321): three match routines that draw from the random stream (`0AB9:19CA`, `A34D`, `86E9`): the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t326_check", ROOT / "runs/T326/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_14.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_14.asm']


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
    ("word = self.bank[0] + (self.bank[1] * 0x3A & 0xFFFF)", "word = self.bank[0] + (self.bank[1] * 0x39 & 0xFFFF)"),
    ("word = self.bank[0] + (self.bank[1] * 0x3A & 0xFFFF)", "word = self.bank[1] + (self.bank[0] * 0x3A & 0xFFFF)"),
    ("word = self.bank[0] + (self.bank[1] * 0x3A & 0xFFFF)", "word = self.bank[0] + self.bank[1] * 0x3A"),
    ("self.store[0], self.store[1] = word & 0xFF, word >> 8 & 0xFF", "self.store[0], self.store[1] = word >> 8 & 0xFF, word & 0xFF"),
    ("        for i in range(1, 0x100):", "        for i in range(1, 0xFF):"),
    ("        for i in range(1, 0x100):", "        for i in range(0, 0x100):"),
    ("self.setb(0xCF71 + i, self.stub('076D', 0x10) - 1)", "self.setb(0xCF71 + i, self.stub('076D', 0x10))"),
    ("self.setb(0xCF71 + i, self.stub('076D', 0x10) - 1)", "self.setb(0xCF71 + i, self.stub('076D', 0xF) - 1)"),
    ("self.setb(0xCF71 + i, self.stub('076D', 0x10) - 1)", "self.setb(0xCF70 + i, self.stub('076D', 0x10) - 1)"),
    ("        self.setw(0xD072, self.w(0xD6E6))", "        self.setw(0xD072, self.w(0xD6E4))"),
    ("        if 1 <= n <= 8:", "        if 1 <= n <= 7:"),
    ("        if 1 <= n <= 8:", "        if 0 <= n <= 8:"),
    ("self.clubs[at] = self.clubs[at] & ~(1 << n - 1) & 0xFF if op else self.clubs[at] | 1 << n - 1", "self.clubs[at] = self.clubs[at] & ~(1 << n) & 0xFF if op else self.clubs[at] | 1 << n"),
    ("        side = s8(args[1])", "        side = s8(args[2])"),
    ("        club = self.w(CLUBS + 2 * side)\n        at", "        club = self.w(CLUBS + side)\n        at"),
    ("        at = (62 * club - 62 & 0xFFFF) + 0x39", "        at = (62 * club - 62 & 0xFFFF) + 0x38"),
    ("        at = (62 * club - 62 & 0xFFFF) + 0x39", "        at = (62 * club & 0xFFFF) + 0x39"),
    ("        self.stub('A23C', args[1])", "        self.stub('A23C', args[0])"),
    ("        for _ in range(3):\n            self.bit(", "        for _ in range(4):\n            self.bit("),
    ("self.bit(at, self.stub('076D', 6), args[0] & 0xFF == 0)", "self.bit(at, self.stub('076D', 5), args[0] & 0xFF == 0)"),
    ("self.bit(at, self.stub('076D', 6), args[0] & 0xFF == 0)", "self.bit(at, self.stub('076D', 6), args[0] & 0xFF != 0)"),
    ("self.bit(at, self.stub('076D', 6), args[0] & 0xFF == 0)", "self.bit(at, self.stub('076D', 6), args[0] == 0)"),
    ("        self.stub('0C23', club, self.clubs[at])", "        self.stub('0C23', club, self.clubs[at] & 0x7F)"),
    ("        self.setw(0xD0C0, self.w(0xDCC0) + 0x17)", "        self.setw(0xD0C0, self.w(0xDCC0) + 0x18)"),
    ("        self.setw(0xD0C2, self.w(0xDCC2))", "        self.setw(0xD0C2, self.w(0xDCC0))"),
    ("(0xA530, 0x27D8, 0xFF)", "(0xA531, 0x27D8, 0xFF)"),
    ("(0xA530, 0x27D8, 0xFF)", "(0xA530, 0x27D8, 0)"),
    ("(0xD0D2, 0x14, 0)", "(0xD0D2, 0x15, 0)"),
    ("(0xD0E6, 0x42, 0)", "(0xD0E6, 0x41, 0)"),
    ("(0xD1C0, 4, 0)", "(0xD1C0, 3, 0)"),
    ("(0xD1C4, 4, 0)", "(0xD1C4, 5, 0)"),
    ("        self.setb(0xD0AD, self.stub('0D3F'))", "        self.setb(0xD0AD, self.stub('0D3F') & 1)"),
    ("        for a in (0xD0A0, 0xD0A1, 0xD1C8, 0xD1CA):", "        for a in (0xD0A0, 0xD0A1, 0xD1C8):"),
    ("        self.stub('09E9', DS, 0xCF46)", "        self.stub('09E9', DS, 0xCF47)"),
    ("        self.stub('0987', DS, 0xCF3C)\n        self.stub('0987', DS, 0xCF56)", "        self.stub('0987', DS, 0xCF56)\n        self.stub('0987', DS, 0xCF3C)"),
    ("        for i in range(1, 0x17):", "        for i in range(1, 0x16):"),
    ("self.stub('8663', i, DS, RECORDS + 0x19 * i)", "self.stub('8663', i, DS, RECORDS + 0x18 * i)"),
    ("        self.setb(0x0D18, 0)", "        self.setb(0x0D18, 1)"),
    ("        self.setb(0xD0BA, 1)", "        self.setb(0xD0BA, 0)"),
    ("        self.setw(0xD0AE, 0x5B)", "        self.setw(0xD0AE, 0x5A)"),
    ("        self.setb(0xD0AC, 0x2D)", "        self.setb(0xD0AC, 0x2C)"),
    ("            self.setb(0xD128 + k, 0)", "            self.setb(0xD128, 0)"),
    ("            self.stub('0987', DS, 0xCF2E + 7 * k)", "            self.stub('0987', DS, 0xCF2E + 8 * k)"),
    ("self.setb(0xD6E0 + k, self.b(0x0D58 + s8(self.b(0xD6DD))))", "self.setb(0xD6E0 + k, self.b(0x0D58 + self.b(0xD6DD)))"),
    ("self.setb(0xD6E0 + k, self.b(0x0D58 + s8(self.b(0xD6DD))))", "self.setb(0xD6E0 + k, self.b(0x0D59 + s8(self.b(0xD6DD))))"),
    ("            self.setb(0xD6DE + k, 0)", "            self.setb(0xD6DF + k, 0)"),
    ("self.clubs[62 * own - 7] != 0:", "self.clubs[62 * own - 6] != 0:"),
    ("self.clubs[62 * own - 7] != 0:", "self.clubs[62 * own + 7] != 0:"),
    ("            elif self.stub('0E7A', own) & 0xFF != 0:\n                value = 0", "            elif self.stub('0E7A', own) & 0xFF == 0:\n                value = 0"),
    ("value = 0 if self.stub('0E7A', self.w(CLUBS + 2 * (1 if k == 0 else 0))) & 0xFF != 0 else 1", "value = 1 if self.stub('0E7A', self.w(CLUBS + 2 * (1 if k == 0 else 0))) & 0xFF != 0 else 0"),
    ("value = 0 if self.stub('0E7A', self.w(CLUBS + 2 * (1 if k == 0 else 0))) & 0xFF != 0 else 1", "value = 0 if self.stub('0E7A', self.w(CLUBS + 2 * k)) & 0xFF != 0 else 1"),
    ("            self.setb(0xD1CE + k, value)", "            self.setb(0xD1CF + k, value)"),
    ("        self.setb(0xD6E2, 0)", "        self.setb(0xD6E3, 0)"),
    ("        for a in (0xD0B0, 0xD0B2, 0xD0B4):", "        for a in (0xD0B0, 0xD0B2):"),
    ("        for a in (0xD0B8, 0xD0B7, 0xD0BB, 0xD0BC):", "        for a in (0xD0B8, 0xD0B7, 0xD0BB):"),
    ("        self.setw(0xD0BE, 0x64)", "        self.setw(0xD0BE, 0x65)"),
    ("self.setb(0xD1CB, 1 if self.stub('0E7A', self.w(0xD6E6)) & 0xFF != 0 or self.stub('0E7A', self.w(0xD6E4)) & 0xFF != 0 else 0)", "self.setb(0xD1CB, 1 if self.stub('0E7A', self.w(0xD6E6)) & 0xFF != 0 and self.stub('0E7A', self.w(0xD6E4)) & 0xFF != 0 else 0)"),
    ("self.setb(0xD1CB, 1 if self.stub('0E7A', self.w(0xD6E6)) & 0xFF != 0 or self.stub('0E7A', self.w(0xD6E4)) & 0xFF != 0 else 0)", "self.setb(0xD1CB, 1 if self.stub('0E7A', self.w(0xD6E4)) & 0xFF != 0 or self.stub('0E7A', self.w(0xD6E6)) & 0xFF != 0 else 0)"),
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
