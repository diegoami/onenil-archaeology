"""T334 (F329): the goal scheduler `0AB9:DD02`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t334_check", ROOT / "runs/T334/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_21.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_21.asm']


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
    ("        self.stub('0A12', *self.far(0xDD58), *self.far(0xDD60), 0xFA0)", "        self.stub('0A12', *self.far(0xDD60), *self.far(0xDD58), 0xFA0)"),
    ("        self.stub('0A12', *self.far(0xDD58), *self.far(0xDD60), 0xFA0)", "        self.stub('0A12', *self.far(0xDD58), *self.far(0xDD60), 0xFA1)"),
    ("        self.setb(0xD0B8, 1)", "        self.setb(0xD0B8, 0)"),
    ("        self.setw(0xD0B0, 0)", "        self.setw(0xD0B2, 0)"),
    ("        counters = swap(self.w(0xD0C4))", "        counters = self.w(0xD0C4)"),
    ("        self.stub('0222', SS, BP - 0x1A, 0x16, 0)", "        self.stub('0222', SS, BP - 0x1A, 0x15, 0)"),
    ("        self.stub('0222', SS, BP - 0x1A, 0x16, 0)", "        self.stub('0222', SS, BP - 0x19, 0x16, 0)"),
    ("        self.frame[-2], self.frame[-1] = counters & 0xFF, counters >> 8", "        self.frame[-2], self.frame[-1] = counters >> 8, counters & 0xFF"),
    ("        self.setw(0xD086, 0)\n        self.stub('50EB'", "        self.setw(0xD088, 0)\n        self.stub('50EB'"),
    ("        self.stub('50EB', self.w(0xD6E6), 0, self.b(0x0D29))", "        self.stub('50EB', self.w(0xD6E4), 0, self.b(0x0D29))"),
    ("        self.stub('50EB', self.w(0xD6E6), 0, self.b(0x0D29))", "        self.stub('50EB', self.w(0xD6E6), 0, self.b(0x0D28))"),
    ("        self.stub('50EB', self.w(0xD6E4), 1, 0)", "        self.stub('50EB', self.w(0xD6E4), 0, 0)"),
    ("        spread = 1 if self.b(0xD0AC) == 0xF else 0", "        spread = 1 if self.b(0xD0AC) == 0xE else 0"),
    ("        self.stub('D983', self.b(0x0CFE + spread))", "        self.stub('D983', self.b(0x0CFE + 1 - spread))"),
    ("            if self.b(0xD085 + side) > self.f(-3 + side):", "            if self.b(0xD085 + side) >= self.f(-3 + side):"),
    ("            if self.b(0xD085 + side) > self.f(-3 + side):", "            if self.b(0xD085 + side) > self.f(-2 + side):"),
    ("                self.setb(0xD085 + side, self.b(0xD085 + side) - self.f(-3 + side))", "                self.setb(0xD085 + side, self.b(0xD085 + side) - 1)"),
    ("self.frame[11 * k + j - 0x26] = self.stub('076D', self.b(0x0D00 + spread))", "self.frame[11 * k + j - 0x26] = self.stub('076D', self.b(0x0D00 + 1 - spread))"),
    ("self.frame[11 * k + j - 0x26] = self.stub('076D', self.b(0x0D00 + spread))", "self.frame[11 * k + j - 0x26] = self.stub('076D', self.b(0x0D00 + spread)) + 1"),
    ("                    other = 1 if k == 1 else 0", "                    other = 1 if k == 2 else 0"),
    ("                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) != self.w(0xD0B2) or self.f(-3 + k) >= 0xF:", "                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) != self.w(0xD0B2) or self.f(-3 + k) > 0xF:"),
    ("                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) != self.w(0xD0B2) or self.f(-3 + k) >= 0xF:", "                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) == self.w(0xD0B2) or self.f(-3 + k) >= 0xF:"),
    ("                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) != self.w(0xD0B2) or self.f(-3 + k) >= 0xF:", "                        if self.f(-0x26) != 0 or self.f(11 * k + j - 0x26) != self.b(0xD0B2) or self.f(-3 + k) >= 0xE:"),
    ("                            who = self.b(0x0CDF + self.stub('076D', 0x1E))", "                            who = self.b(0x0CDF + self.stub('076D', 0x1D))"),
    ("                            who = self.b(0x0CDF + self.stub('076D', 0x1E))", "                            who = self.b(0x0CE0 + self.stub('076D', 0x1E))"),
    ("                            at = 62 * club + 2 * who - 0x40 & 0xFFFF", "                            at = 62 * club + who - 0x40 & 0xFFFF"),
    ("                            at = 62 * club + 2 * who - 0x40 & 0xFFFF", "                            at = 62 * club + 2 * who - 0x3E & 0xFFFF"),
    ("                            if self.stub('4F89', player) & 0xFF == 0:\n                                break", "                            if self.stub('4F89', player) & 0xFF != 0:\n                                break"),
    ("                            if self.stub('4F89', player) & 0xFF == 0:\n                                break", "                            if self.stub('4F89', player) == 0:\n                                break"),
    ("                        self.frame[-3 + k] = self.f(-3 + k) + 1 & 0xFF", "                        self.frame[-3 + k] = self.f(-3 + k) + 2 & 0xFF"),
    ("                        sent = self.stub('5C6E', player, CLUBS_SEG, 62 * club - 62 & 0xFFFF)", "                        sent = self.stub('5C6E', player, CLUBS_SEG, 62 * club - 60 & 0xFFFF)"),
    ("                        sent = self.stub('5C6E', player, CLUBS_SEG, 62 * club - 62 & 0xFFFF)", "                        sent = self.stub('5C6E', who, CLUBS_SEG, 62 * club - 62 & 0xFFFF)"),
    ("                        total = self.b(0x0D56 + other) + sent", "                        total = self.b(0x0D56 + k) + sent"),
    ("                        self.setb(0xD09F, total)", "                        self.setb(0xD09E, total)"),
    ("                        self.stub('5083', (total & 0xFF00) | other, self.b(0xD09F), self.f(11 * k + j - 0x26))", "                        self.stub('5083', other, self.b(0xD09F), self.f(11 * k + j - 0x26))"),
    ("                        self.stub('5083', (total & 0xFF00) | other, self.b(0xD09F), self.f(11 * k + j - 0x26))", "                        self.stub('5083', (total & 0xFF00) | other, self.f(11 * k + j - 0x26), self.b(0xD09F))"),
    ("                        self.frame[-0x26] = True\n                        side = 2", "                        self.frame[-0x26] = True"),
    ("            if side == 2:\n                break", "            if side == 3:\n                break"),
    ("        self.setw(0xD086, self.f(-2) + 256 * self.f(-1))", "        self.setw(0xD086, self.f(-1) + 256 * self.f(-2))"),
    ("        self.setw(0xD0C4, swap(self.w(0xD086)))", "        self.setw(0xD0C4, self.w(0xD086))"),
    ("self.stub('01C5', self.w(0xD086), PASS_SEG, self.bank[0] + 0x3A * self.w(0xD6E6) - 0x3B & 0xFFFF)", "self.stub('01C5', self.w(0xD086), PASS_SEG, self.bank[0] + 0x3A * self.w(0xD6E6) - 0x3A & 0xFFFF)"),
    ("self.stub('01C5', self.w(0xD086), PASS_SEG, self.bank[0] + 0x3A * self.w(0xD6E6) - 0x3B & 0xFFFF)", "self.stub('01C5', self.w(0xD086), PASS_SEG, self.bank[0] + 0x3A * self.w(0xD6E4) - 0x3B & 0xFFFF)"),
    ("        self.stub('00D6', self.w(0xD0AE), 3)", "        self.stub('00D6', self.w(0xD0AE), 2)"),
    ("        self.stub('02DF', DS, 0xDD58)", "        self.stub('02DF', DS, 0xDD60)"),
    ("        for i in range(1, 0x17):", "        for i in range(1, 0x16):"),
    ("            if self.stub('1CA1', DS, rec) & 0xFF != 0:", "            if self.stub('1CA1', DS, rec) & 0xFF == 0:"),
    ("            elif self.w(0xD0AE) % 5 == 0:", "            elif self.w(0xD0AE) % 4 == 0:"),
    ("                row = 15 * self.w(rec + 0xE)", "                row = 14 * self.w(rec + 0xE)"),
    ("                if s8(self.rows15[row + 8]) > 1:", "                if s8(self.rows15[row + 8]) >= 1:"),
    ("                if s8(self.rows15[row + 8]) > 1:", "                if self.rows15[row + 8] > 1:"),
    ("        if self.b(0xD6DD) != 0 and self.f(-0x26) == 0:", "        if self.b(0xD6DD) != 0 and self.f(-0x26) != 0:"),
    ("            self.stub('DBC6', BP)", "            self.stub('DBC6', BP + 2)"),
    ("            self.stub('045C', 0, 1)", "            self.stub('045C', 1, 0)"),
    ("        if self.f(-0x26) == 0:\n            self.stub('6B2F')", "        if self.f(-0x26) != 0:\n            self.stub('6B2F')"),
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
