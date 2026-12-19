"""T284 (F279): eight match routines that findings mention without reading (`0AB9:69B8`, `6DC0`, `7B7B`, `7D53`, `7DD3`, `A3D6`, `A464`, `A837`): the listing, the rule against the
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
spec = importlib.util.spec_from_file_location("t284_check", ROOT / "runs/T284/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_11.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_11.asm']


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
    ("        self.setb(0xD0B8, 0)\n        if self.b(0xD074) == 0:\n            self.stub('1C7E', 3)", "        self.setb(0xD0B8, 1)\n        if self.b(0xD074) == 0:\n            self.stub('1C7E', 3)"),
    ("            self.stub('1C7E', 3)", "            self.stub('1C7E', 4)"),
    ("        self.setb(0xCF53, 0)\n        if self.b(0xD074) == 0:\n            while True:", "        self.setb(0xCF53, 1)\n        if self.b(0xD074) == 0:\n            while True:"),
    ("        self.setb(0xCF53, 0)\n        if self.b(0xD074) == 0:\n            while True:", "        self.setb(0xCF53, 0)\n        if self.b(0xD074) != 0:\n            while True:"),
    ("if self.stub('1C1E', 4) & 0xFF != 0:\n                    break", "if self.stub('1C1E', 3) & 0xFF != 0:\n                    break"),
    ("if self.stub('1C1E', 4) & 0xFF != 0:\n                    break", "if self.stub('1C1E', 4) != 0:\n                    break"),
    ("if 1 <= self.rows15[at] <= 0x1E:", "if 1 <= self.rows15[at] <= 0x1D:"),
    ("if 1 <= self.rows15[at] <= 0x1E:", "if 0 <= self.rows15[at] <= 0x1E:"),
    ("                self.rows15[at] += 2", "                self.rows15[at] += 1"),
    ("at = self.row15(i) + 8", "at = self.row15(i) + 7"),
    ("for i in range(1, 23):", "for i in range(1, 22):"),
    ("        self.setb(0xD0BA, 1)\n        first, second", "        self.setb(0xD0BA, 0)\n        first, second"),
    ("first, second = (self.w(0xDD5A), self.w(0xDD58)), (self.w(0xDD62), self.w(0xDD60))", "first, second = (self.w(0xDD58), self.w(0xDD5A)), (self.w(0xDD62), self.w(0xDD60))"),
    ("        self.stub('0A12', *first, *second, 0xFA0)\n        self.stub('045C', 1, 0)", "        self.stub('0A12', *second, *first, 0xFA0)\n        self.stub('045C', 1, 0)"),
    ("self.stub('045C', 1, 0)", "self.stub('045C', 0, 1)"),
    ("        self.stub('0A12', *second, *first, 0xFA0)\n        if self.b(0xD1CB) != 0:", "        self.stub('0A12', *first, *second, 0xFA0)\n        if self.b(0xD1CB) != 0:"),
    ("        if self.b(0xD1CB) != 0:\n            self.stub('D5D6', 0)", "        if self.b(0xD1CB) == 0:\n            self.stub('D5D6', 0)"),
    ("self.stub('D5D6', 0)", "self.stub('D5D6', 1)"),
    ("self.setb(ACTOR, self.b(0xD56 + (1 if self.b(0xD0AD) == 0 else 0)) + 0xA)", "self.setb(ACTOR, self.b(0xD56 + (0 if self.b(0xD0AD) == 0 else 1)) + 0xA)"),
    ("self.setb(ACTOR, self.b(0xD56 + (1 if self.b(0xD0AD) == 0 else 0)) + 0xA)", "self.setb(ACTOR, self.b(0xD56 + (1 if self.b(0xD0AD) == 0 else 0)) + 0x9)"),
    ("        self.setw(0xD0BE, 0x50)", "        self.setw(0xD0BE, 0x51)"),
    ("        if self.b(0xD0B8) == 0:\n            return 0\n        if self.w(0xD0B0) > 0:", "        if self.b(0xD0B8) != 0:\n            return 0\n        if self.w(0xD0B0) > 0:"),
    ("        if self.w(0xD0B0) > 0:\n            self.setw(0xD0B0, self.w(0xD0B0) - 1)", "        if self.w(0xD0B0) > 1:\n            self.setw(0xD0B0, self.w(0xD0B0) - 1)"),
    ("        if self.w(0xD0B0) > 0:\n            self.setw(0xD0B0, self.w(0xD0B0) - 1)", "        if self.b(0xD0B0) > 0:\n            self.setw(0xD0B0, self.w(0xD0B0) - 1)"),
    ("self.setb(0xD0B9, 1 if (self.w(0xD0AE) + self.w(0xD0B4)) & 0xFFFF == 0 else 0)", "self.setb(0xD0B9, 1 if (self.w(0xD0AE) + self.w(0xD0B4)) & 0xFF == 0 else 0)"),
    ("self.setb(0xD0B9, 1 if (self.w(0xD0AE) + self.w(0xD0B4)) & 0xFFFF == 0 else 0)", "self.setb(0xD0B9, 1 if self.w(0xD0AE) == 0 else 0)"),
    ("        if self.b(0xD0B9) == 0:\n            if self.w(0xD0AE) > 0:", "        if self.b(0xD0B9) != 0:\n            if self.w(0xD0AE) > 0:"),
    ("                self.setw(0xD0B4, self.w(0xD0B4) - 1)", "                self.setw(0xD0B4, self.w(0xD0B4) + 1)"),
    ("            if self.w(0xD0B2) < 0x80:", "            if self.w(0xD0B2) <= 0x80:"),
    ("                self.setw(0xD0B2, self.w(0xD0B2) + 1)", "                self.setw(0xD0B2, self.w(0xD0B2) + 2)"),
    ("self.stub('00D6', self.w(0xD0AE), 3)", "self.stub('00D6', self.w(0xD0B4), 3)"),
    ("        self.setw(0xD0B0, self.b(0xD28))", "        self.setw(0xD0B0, self.b(0xD29))"),
    ("if self.w(0xD0AE) != s8(self.b(0xD0AC)) & 0xFFFFFFFF and self.b(0xD0B9) == 0:", "if self.w(0xD0AE) != self.b(0xD0AC) and self.b(0xD0B9) == 0:"),
    ("if self.w(0xD0AE) != s8(self.b(0xD0AC)) & 0xFFFFFFFF and self.b(0xD0B9) == 0:", "if self.w(0xD0AE) != s8(self.b(0xD0AC)) & 0xFFFFFFFF or self.b(0xD0B9) == 0:"),
    ("self.stub('1E14', 0x3F if self.b(0xD0B9) != 0 else 0x40)", "self.stub('1E14', 0x40 if self.b(0xD0B9) != 0 else 0x3F)"),
    ("        self.setw(0xCF51, 0)\n        self.stub('01E0', 3)", "        self.setw(0xCF51, 1)\n        self.stub('01E0', 3)"),
    ("self.stub('F00D6', self.bank[2])", "self.stub('F00D6', self.bank[3])"),
    ("self.stub('01E0', 6)\n        return 1", "self.stub('01E0', 5)\n        return 1"),
    ("        self.stub('01E0', 6)\n        return 1", "        self.stub('01E0', 6)\n        return 0"),
    ("        if self.stub('6D83') & 0xFF != 0:\n            return\n        self.setb(TARGET", "        if self.stub('6D83') & 0xFF == 0:\n            return\n        self.setb(TARGET"),
    ("        self.setb(TARGET, self.b(MATE))", "        self.setb(TARGET, self.b(ACTOR))"),
    ("self.stub('1DE2', 0x36)", "self.stub('1DE2', 0x35)"),
    ("self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.record(self.b(TARGET)))) < 0 else 0)", "self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.record(self.b(TARGET)))) > 0 else 0)"),
    ("        self.stub('6935', 0)", "        self.stub('6935', 1)"),
    ("        self.setw(0xCF46, self.w(0xD0AA))", "        self.setw(0xCF46, self.w(0xD0AC))"),
    ("TABLE[1 if self.b(TARGET) < 0xC else 0] * 0xB + self.b(TARGET)", "TABLE[1 if self.b(TARGET) <= 0xC else 0] * 0xB + self.b(TARGET)"),
    ("TABLE[1 if self.b(TARGET) < 0xC else 0] * 0xB + self.b(TARGET)", "TABLE[1 if self.b(TARGET) < 0xC else 0] * 0xA + self.b(TARGET)"),
    ("        self.stub('21D7')\n        self.stub('5B21')", "        self.stub('5B21')\n        self.stub('21D7')"),
    ("        if count < 4 or count >= 0x8000:", "        if count < 4:"),
    ("        if count < 4 or count >= 0x8000:", "        if count <= 4 or count >= 0x8000:"),
    ("self.stub('0259', 5, self.rows15[self.row15(self.b(TARGET)) + 0xB]) & 0xFF != 0:", "self.stub('0259', 5, self.rows15[self.row15(self.b(TARGET)) + 0xA]) & 0xFF != 0:"),
    ("self.stub('0259', 5, self.rows15[self.row15(self.b(TARGET)) + 0xB]) & 0xFF != 0:", "self.stub('0259', 5, self.rows15[self.row15(self.b(TARGET)) + 0xB]) != 0:"),
    ("                self.stub('6589', DS, rec)\n            else:\n                self.stub('63E3', DS, rec)", "                self.stub('63E3', DS, rec)\n            else:\n                self.stub('6589', DS, rec)"),
    ("        elif self.stub('0D1C', 0x20) & 0xFF != 0:", "        elif self.stub('0D1C', 0x21) & 0xFF != 0:"),
    ("        if self.stub('19A0') == 1:", "        if self.stub('19A0') & 0xFF == 1:"),
    ("first = self.stub('4E0C', self.w(self.record(self.b(TARGET)) + 0xE))", "first = self.stub('4E0C', self.w(self.record(self.b(TARGET)) + 0xC))"),
    ("self.stub('6849', DS, self.record(self.b(TARGET) if second & 0xFF > first & 0xFF else self.b(ACTOR)))", "self.stub('6849', DS, self.record(self.b(TARGET) if second & 0xFF >= first & 0xFF else self.b(ACTOR)))"),
    ("self.stub('6849', DS, self.record(self.b(TARGET) if second & 0xFF > first & 0xFF else self.b(ACTOR)))", "self.stub('6849', DS, self.record(self.b(TARGET) if second > first else self.b(ACTOR)))"),
    ("at = (62 * club - 62 & 0xFFFF) + 0x39", "at = (62 * club - 62 & 0xFFFF) + 0x38"),
    ("at = (62 * club - 62 & 0xFFFF) + 0x39", "at = (61 * club - 61 & 0xFFFF) + 0x39"),
    ("        club = self.w(CLUBS + 2 * side)", "        club = self.w(CLUBS + side)"),
    ("        if self.b(flags + side) != 0:\n            return", "        if self.b(flags + side) == 0:\n            return"),
    ("for n in [self.stub('076D', 5) for _ in range(5)] + [6]:", "for n in [self.stub('076D', 5) for _ in range(4)] + [6]:"),
    ("for n in [self.stub('076D', 5) for _ in range(5)] + [6]:", "for n in [self.stub('076D', 5) for _ in range(5)] + [5]:"),
    ("        self.stub('0C23', club, self.clubs[at])", "        self.stub('0C23', club, self.clubs[at] & 0x7F)"),
    ("        self.setb(flags + side, 1)", "        self.setb(flags + side, 0)"),
    ("        if 1 <= n <= 8:", "        if 1 <= n <= 7:"),
    ("        if 1 <= n <= 8:", "        if 0 <= n <= 8:"),
    ("self.clubs[at] = self.clubs[at] & ~(1 << n - 1) & 0xFF if op else self.clubs[at] | 1 << n - 1", "self.clubs[at] = self.clubs[at] & ~(1 << n) & 0xFF if op else self.clubs[at] | 1 << n"),
    ("        self.bits(args, 0xD0CC, False)", "        self.bits(args, 0xD0CC, True)"),
    ("        self.bits(args, 0xD0CE, True)", "        self.bits(args, 0xD0CF, True)"),
    ("kind = self.rows8[(self.w(self.record(args[2]) + 0xE) << 3 & 0xFFFF) + 6]", "kind = self.rows8[(self.w(self.record(args[2]) + 0xE) << 3 & 0xFFFF) + 5]"),
    ("        if kind == 0:\n            self.stub('A5BE')", "        if kind == 1:\n            self.stub('A5BE')"),
    ("        elif kind in (1, 2):\n            self.stub('A613', kind)", "        elif kind in (1, 2, 3):\n            self.stub('A613', kind)"),
    ("            self.stub('A613', kind)", "            self.stub('A613', 1)"),
    ("        elif kind in (3, 4):", "        elif kind in (3, 4, 5):"),
    ("        elif kind in (0xD, 0xC):", "        elif kind in (0xD,):"),
    ("        self.stub('164F')\n\n\n", "        pass\n\n\n"),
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
