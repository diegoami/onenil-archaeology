"""T278 (F273): seven routines of the match engine's action loop and its set-up (`0AB9:47F1`, `4DFF`, `54E2`, `55EF`, `5FAB`, `79ED`, `7CD4`): the listing, the rule against the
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
spec = importlib.util.spec_from_file_location("t278_check", ROOT / "runs/T278/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_08.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_08.asm']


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
    ("        if self.b(0xD0B8) == 0 and self.b(0xD0B7) == 0:\n            return\n        if self.stub('1E4E'", "        if self.b(0xD0B8) == 0 or self.b(0xD0B7) == 0:\n            return\n        if self.stub('1E4E'"),
    ("            if self.b(FREE) == 0:\n                self.stub('6F6E', *PTR)", "            if self.b(FREE) != 0:\n                self.stub('6F6E', *PTR)"),
    ("self.stub('1DB7', 0x1C)", "self.stub('1DB7', 0x1D)"),
    ("        if self.b(0xCF53) == 0:\n            if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:", "        if self.b(0xCF53) != 0:\n            if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:"),
    ("            if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:\n                code = 0xB", "            if self.stub('20F5', self.rw(0), *PTR) & 0xFF != 0:\n                code = 0xB"),
    ("                code = 0x41 if self.b(KIND) != 0 else 0xD", "                code = 0x41 if self.b(KIND) == 0 else 0xD"),
    ("                code = 0x41 if self.b(KIND) != 0 else 0xD", "                code = 0x40 if self.b(KIND) != 0 else 0xD"),
    ("self.stub('1E28', code, *PTR)", "self.stub('1E28', code + 1, *PTR)"),
    ("first = self.stub('076D', self.stub('1AE2', 0xA, DS, self.actor_record()))", "first = self.stub('076D', self.stub('1AE2', 0xB, DS, self.actor_record()))"),
    ("second = self.stub('076D', self.stub('1AE2', 3, *PTR) * 2)", "second = self.stub('076D', self.stub('1AE2', 3, *PTR))"),
    ("second = self.stub('076D', self.stub('1AE2', 3, *PTR) * 2)", "second = self.stub('076D', self.stub('1AE2', 4, *PTR) * 2)"),
    ("first = self.stub('076D', self.stub('1AE2', 0xE, DS, self.actor_record()))", "first = self.stub('076D', self.stub('1AE2', 0xF, DS, self.actor_record()))"),
    ("second = self.stub('076D', self.stub('1AE2', 2, *PTR) + (0 if code == 0xB else 1))", "second = self.stub('076D', self.stub('1AE2', 2, *PTR) + (1 if code == 0xB else 0))"),
    ("second = self.stub('076D', self.stub('1AE2', 2, *PTR) + (0 if code == 0xB else 1))", "second = self.stub('076D', self.stub('1AE2', 2, *PTR))"),
    ("                if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:\n                    self.stub('4794')\n                    return\n            else:", "                if (second & 0xFFFF) ^ 0x8000 >= (first & 0xFFFF) ^ 0x8000:\n                    self.stub('4794')\n                    return\n            else:"),
    ("                if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:\n                    self.stub('4794')\n                    return\n            if self.stub('3B5A'", "                if (second & 0xFFFF) > (first & 0xFFFF):\n                    self.stub('4794')\n                    return\n            if self.stub('3B5A'"),
    ("            if self.stub('3B5A', *PTR) & 0xFF != 0:\n                if self.stub('0D3F') & 0xFF != 0:\n                    self.stub('6CCE', self.rec[7])", "            if self.stub('3B5A', *PTR) & 0xFF != 0:\n                if self.stub('0D3F') & 0xFF == 0:\n                    self.stub('6CCE', self.rec[7])"),
    ("                if self.b(KIND) == 0:\n                    self.stub('1DB7', 0xC)", "                if self.b(KIND) != 0:\n                    self.stub('1DB7', 0xC)"),
    ("                    self.stub('1DB7', 0xC)\n                self.stub('3B21', *PTR)", "                    self.stub('1DB7', 0xD)\n                self.stub('3B21', *PTR)"),
    ("            reach = 5\n", "            reach = 6\n"),
    ("reach = self.b(0xA9A + (1 if 5 <= self.b(0xD0BB) <= 7 else 0))", "reach = self.b(0xA9A + (1 if 5 <= self.b(0xD0BB) <= 6 else 0))"),
    ("reach = self.b(0xA9A + (1 if 5 <= self.b(0xD0BB) <= 7 else 0))", "reach = self.b(0xA9A + (1 if 4 <= self.b(0xD0BB) <= 7 else 0))"),
    ("        elif self.b(0xD0BB) == 4:\n            base = self.stub('1AE2', 0x16", "        elif self.b(0xD0BB) == 5:\n            base = self.stub('1AE2', 0x16"),
    ("base = self.stub('1AE2', 0x16, DS, self.actor_record()) >> 1", "base = self.stub('1AE2', 0x16, DS, self.actor_record()) >> 2"),
    ("base = self.stub('1AE2', 0x15, DS, self.actor_record()) >> 1", "base = self.stub('1AE2', 0x15, DS, self.actor_record())"),
    ("            if self.stub('0D1C', 3) & 0xFF == 0:\n                return\n            base", "            if self.stub('0D1C', 3) & 0xFF != 0:\n                return\n            base"),
    ("        if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:\n            return\n        if self.w(0xCF51) != 0:", "        if self.stub('20F5', self.rw(0), *PTR) & 0xFF != 0:\n            return\n        if self.w(0xCF51) != 0:"),
    ("        if self.w(0xCF51) != 0:\n            noise", "        if self.b(0xCF51) != 0:\n            noise"),
    ("noise = self.stub('076D', self.stub('0B3F', DS, POINTERS) << 2)", "noise = self.stub('076D', self.stub('0B3F', DS, POINTERS) << 1)"),
    ("noise = noise if noise < 0x8000 else noise | 0xFFFF0000", "noise = noise"),
    ("roll = roll if roll < 0x8000 else roll | 0xFFFF0000", "roll = roll"),
    ("roll = self.stub('076D', self.stub('1AE2', reach, *PTR))", "roll = self.stub('076D', self.stub('1AE2', reach + 1, *PTR))"),
    ("if (roll & 0xFFFFFFFF) ^ 0x80000000 <= (bound & 0xFFFFFFFF) ^ 0x80000000:", "if (roll & 0xFFFFFFFF) ^ 0x80000000 < (bound & 0xFFFFFFFF) ^ 0x80000000:"),
    ("if (roll & 0xFFFFFFFF) ^ 0x80000000 <= (bound & 0xFFFFFFFF) ^ 0x80000000:", "if roll & 0xFFFFFFFF <= bound & 0xFFFFFFFF:"),
    ("if self.b(FREE) == 0 and 1 <= self.b(0xD0BB) <= 4:", "if self.b(FREE) == 0 and 2 <= self.b(0xD0BB) <= 4:"),
    ("if self.b(FREE) == 0 and 1 <= self.b(0xD0BB) <= 4:", "if self.b(FREE) == 0 and 1 <= self.b(0xD0BB) <= 5:"),
    ("            self.stub('2CB4', self.stub('1CD6'))", "            self.stub('2CB4', self.stub('1CD6') + 1)"),
    ("        if draw == 1:\n            self.leave_flip()\n            self.stub('474B', 0x1E)", "        if draw == 1:\n            self.leave_flip()\n            self.stub('474B', 0x1F)"),
    ("        elif draw == 2:", "        elif draw == 3:"),
    ("            self.setw(0xCF4D, s8(TABLE[s8(self.stub('0D3F'))]))", "            self.setw(0xCF4D, TABLE[s8(self.stub('0D3F'))])"),
    ("            self.stub('474B', 0x1F)", "            self.stub('474B', 0x1E)"),
    ("        self.setw(0xCF4F, -self.w(0xCF4F))", "        self.setw(0xCF4F, self.w(0xCF4F))"),
    ("        self.setw(0xCF4D, -self.w(0xCF4D))", "        self.setw(0xCF4D, self.w(0xCF4D))"),
    ("self.setw(0xCF4D, -self.w(0xCF4D))\n        self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))", "self.setw(0xCF4D, -self.w(0xCF4D))\n        self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 1))"),
    ("self.setw(0xCF4D, s8(TABLE[s8(self.stub('0D3F'))]))\n            self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))", "self.setw(0xCF4D, s8(TABLE[s8(self.stub('0D3F'))]))\n            self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 1))"),
    ("        if self.b(0xD074) == 0 and self.rec[0x13] != 0xD and", "        if self.b(0xD074) == 0 and self.rec[0x13] == 0xD and"),
    ("        if self.b(0xD074) == 0 and self.rec[0x13] != 0xD and", "        if self.b(0xD074) != 0 and self.rec[0x13] != 0xD and"),
    ("            if self.stub('0000', self.rec[7]) & 0xFF != 0:\n                self.r47F1()", "            if self.stub('0000', self.rec[7]) & 0xFF == 0:\n                self.r47F1()"),
    ("            elif self.b(FREE) == 0 and self.b(TARGET) == 0 and self.b(ACTOR) != self.rec[7]:", "            elif self.b(FREE) == 0 and self.b(TARGET) == 0 and self.b(ACTOR) == self.rec[7]:"),
    ("            elif self.b(FREE) == 0 and self.b(TARGET) == 0 and self.b(ACTOR) != self.rec[7]:", "            elif self.b(FREE) == 0 and self.b(TARGET) != 0 and self.b(ACTOR) != self.rec[7]:"),
    ("        if self.b(0xD0BB) > 4:\n            go = True", "        if self.b(0xD0BB) > 3:\n            go = True"),
    ("go = self.b(SIDE_BYTES + s8(self.stub('1CD6'))) == 0xF and self.b(FREE) == 0\n        if not go", "go = self.b(SIDE_BYTES + s8(self.stub('1CD6'))) == 0xF or self.b(FREE) == 0\n        if not go"),
    ("        if not go and self.stub('0273', self.w(0xD6E6), self.bank[0]) & 0xFF != 0:", "        if not go and self.stub('0273', self.w(0xD6E4), self.bank[0]) & 0xFF != 0:"),
    ("            club = self.w(CLUBS + 2 * s8(self.stub('1CD6')))", "            club = self.w(CLUBS + s8(self.stub('1CD6')))"),
    ("            moved = self.stub('022B', self.bank[0])", "            moved = self.stub('022B', self.bank[1])"),
    ("            first = self.stub('17F9', club, moved, self.bank[0]) & 0xFF", "            first = self.stub('17F9', club, moved, self.bank[0])"),
    ("go = self.b(SIDE_BYTES + s8(self.stub('1CD6'))) + first == 0xF and self.b(FREE) == 0", "go = self.b(SIDE_BYTES + s8(self.stub('1CD6'))) + first == 0x10 and self.b(FREE) == 0"),
    ("        elif self.b(0xD1CA) != 0 or self.b(0xD1C9) != 0:", "        elif self.b(0xD1CA) != 0 and self.b(0xD1C9) != 0:"),
    ("        elif self.b(0xD1CA) != 0 or self.b(0xD1C9) != 0:", "        elif self.b(0xD1CA) != 0:"),
    ("        elif self.b(0xD0BB) >= 3:", "        elif self.b(0xD0BB) >= 4:"),
    ("            first = self.stub('076D', 0x20)", "            first = self.stub('076D', 0x21)"),
    ("self.stub('1AE2', self.b(0xAA4 + self.b(0xD0BB)), DS, self.actor_record())", "self.stub('1AE2', self.b(0xAA3 + self.b(0xD0BB)), DS, self.actor_record())"),
    ("            self.stub('537C' if (second & 0xFFFF) ^ 0x8000 <= (first & 0xFFFF) ^ 0x8000 else '53D7')", "            self.stub('537C' if (second & 0xFFFF) ^ 0x8000 < (first & 0xFFFF) ^ 0x8000 else '53D7')"),
    ("        self.setb(0xD0B7, 0)\n        self.setb(0xD1C9, 0)", "        self.setb(0xD1C9, 0)"),
    ("        self.setb(0xD0B7, 0)\n        self.setb(0xD1C9, 0)", "        self.setb(0xD0B7, 0)"),
    ("        if self.stub('0000', self.b(ACTOR)) & 0xFF != 0 or self.stub('0D1C', 3) & 0xFF == 0:\n            self.stub('5A06')", "        if self.stub('0000', self.b(ACTOR)) & 0xFF != 0 and self.stub('0D1C', 3) & 0xFF == 0:\n            self.stub('5A06')"),
    ("        if self.stub('0000', self.b(ACTOR)) & 0xFF != 0 or self.stub('0D1C', 3) & 0xFF == 0:\n            self.stub('5A06')", "        if self.stub('0000', self.b(ACTOR)) & 0xFF != 0 or self.stub('0D1C', 3) & 0xFF != 0:\n            self.stub('5A06')"),
    ("            self.setb(0xD0BB, 0)\n            self.setb(0xD1CA, 1)", "            self.setb(0xD0BB, 1)\n            self.setb(0xD1CA, 1)"),
    ("            self.setb(0xD1CA, 1)\n            self.r54E2()", "            self.r54E2()"),
    ("        if self.stub('1F99', *PTR) & 0xFF == 0:\n            return\n        if self.b(0xD0B6) == 0:", "        if self.stub('1F99', *PTR) & 0xFF != 0:\n            return\n        if self.b(0xD0B6) == 0:"),
    ("        if self.b(0xD0B6) == 0:\n            if self.rec[0x11] > 0:", "        if self.b(0xD0B6) != 0:\n            if self.rec[0x11] > 0:"),
    ("            if self.rec[0x11] > 0:\n                self.rec[0x11] -= 1\n            else:\n                self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x30)", "            if self.rec[0x11] > 1:\n                self.rec[0x11] -= 1\n            else:\n                self.setb(0xCF53, 0)\n                self.stub('1DB7', 0x30)"),
    ("self.stub('1DB7', 0x30)\n                self.setb(0xD0B6, 1)", "self.stub('1DB7', 0x30)\n                self.setb(0xD0B6, 0)"),
    ("self.stub('1DB7', 0x30)", "self.stub('1DB7', 0x31)"),
    ("other = self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1)) + 1", "other = self.b(SLOTS + (1 if self.stub('1CD6') & 0xFF != 0 else 0)) + 1"),
    ("other = self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1)) + 1", "other = self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1))"),
    ("if abs(s8(self.b(RECORDS + 1 + RECORD_SIZE * other))) != 0x25:", "if abs(s8(self.b(RECORDS + 1 + RECORD_SIZE * other))) != 0x24:"),
    ("if abs(s8(self.b(RECORDS + 1 + RECORD_SIZE * other))) != 0x25:", "if abs(self.b(RECORDS + 1 + RECORD_SIZE * other)) != 0x25:"),
    ("if abs(s8(self.b(RECORDS + 1 + RECORD_SIZE * other))) != 0x25:", "if abs(s8(self.b(RECORDS + RECORD_SIZE * other))) != 0x25:"),
    ("        if self.stub('0D3F') & 0xFF != 0 and self.stub('215D', *PTR) & 0xFF != 0:\n            self.stub('2CCD', 0x11, 4, *PTR)", "        if self.stub('0D3F') & 0xFF != 0 or self.stub('215D', *PTR) & 0xFF != 0:\n            self.stub('2CCD', 0x11, 4, *PTR)"),
    ("self.stub('2CCD', 0x11, 4, *PTR)", "self.stub('2CCD', 0x11, 3, *PTR)"),
    ("            self.stub('24EB', *PTR)\n        self.stub('1C7E', 5)", "            self.stub('24EB', *PTR)\n        self.stub('1C7E', 4)"),
    ("self.stub('00D6', self.bank[2])", "self.stub('00D6', self.bank[3])"),
    ("chance = self.stub('076D', 10) + 1", "chance = self.stub('076D', 10)"),
    ("chance = self.stub('076D', 10) + 1", "chance = self.stub('076D', 11) + 1"),
    ("self.stub('57E3', self.b(SLOTS + (1 if self.b(0xD0C5) > self.b(0xD0C4) else 0)) + chance, 3)", "self.stub('57E3', self.b(SLOTS + (1 if self.b(0xD0C5) >= self.b(0xD0C4) else 0)) + chance, 3)"),
    ("self.stub('57E3', self.b(SLOTS + (1 if self.b(0xD0C5) > self.b(0xD0C4) else 0)) + chance, 3)", "self.stub('57E3', self.b(SLOTS + (0 if self.b(0xD0C5) > self.b(0xD0C4) else 1)) + chance, 3)"),
    ("self.stub('57E3', self.b(SLOTS + (1 if self.b(0xD0C5) > self.b(0xD0C4) else 0)) + chance, 3)", "self.stub('57E3', self.b(SLOTS + (1 if self.b(0xD0C5) > self.b(0xD0C4) else 0)) + chance, 2)"),
    ("        self.setb(0xD0B8, 1)\n        for i in range(1, 0x17):", "        self.setb(0xD0B8, 0)\n        for i in range(1, 0x17):"),
    ("for i in range(1, 0x17):", "for i in range(1, 0x16):"),
    ("for i in range(1, 0x17):", "for i in range(0, 0x17):"),
    ("if self.stub('1E4E', DS, RECORDS + RECORD_SIZE * i) & 0xFF != 0:\n                self.setb(RECORDS + RECORD_SIZE * i + 0x13, 6)", "if self.stub('1E4E', DS, RECORDS + RECORD_SIZE * i) & 0xFF != 0:\n                self.setb(RECORDS + RECORD_SIZE * i + 0x13, 5)"),
    ("if self.stub('1E4E', DS, RECORDS + RECORD_SIZE * i) & 0xFF != 0:", "if self.stub('1E4E', DS, RECORDS + RECORD_SIZE * i) != 0:"),
    ("        if self.b(0xD074) == 0:\n            while True:", "        if self.b(0xD074) != 0:\n            while True:"),
    ("                if self.stub('1C1E', 1) & 0xFF != 0:\n                    break", "                if self.stub('1C1E', 1) != 0:\n                    break"),
    ("                if self.stub('1C1E', 1) & 0xFF != 0:\n                    break", "                if self.stub('1C1E', 0) & 0xFF != 0:\n                    break"),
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
