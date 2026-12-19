"""T287 (F282): the match clock chain `0AB9:7A02`, `72BB`, `60CA`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t287_check", ROOT / "runs/T287/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(120)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_12.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_12.asm']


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
    ("        if self.b(p + 7) == self.b(ACTOR):\n            self.stub('5FAB', bp)", "        if self.b(p + 7) != self.b(ACTOR):\n            self.stub('5FAB', bp)"),
    ("self.stub('5FAB', bp)", "self.stub('5FAB', bp + 2)"),
    ("if self.stub('1E4E', DS, p) & 0xFF == 0:\n            speed", "if self.stub('1E4E', DS, p) & 0xFF != 0:\n            speed"),
    ("if product == abs(product) != 0 and abs(a9) - abs(a8) > 10:", "if product == abs(product) and abs(a9) - abs(a8) > 10:"),
    ("if product == abs(product) != 0 and abs(a9) - abs(a8) > 10:", "if product == abs(product) != 0 and abs(a9) - abs(a8) >= 10:"),
    ("if product == abs(product) != 0 and abs(a9) - abs(a8) > 10:", "if product == abs(product) != 0 and a9 - a8 > 10:"),
    ("if product == abs(product) != 0 and abs(a9) - abs(a8) > 10:", "if speed > 0 and abs(a9) - abs(a8) > 10:"),
    ("                if 7 <= reach <= 0xB:", "                if 6 <= reach <= 0xB:"),
    ("                if 7 <= reach <= 0xB:", "                if 7 <= reach <= 0xC:"),
    ("            if abs(a9) < 0x1A:\n                b4", "            if abs(a9) <= 0x1A:\n                b4"),
    ("                b4 = 1 if a8 > 0 else -1", "                b4 = 1 if a8 >= 0 else -1"),
    ("if abs(a8) > 4 else 0", "if abs(a8) >= 4 else 0"),
    ("                b2 = int(a8 / 2) - 2 * b4", "                b2 = a8 // 2 - 2 * b4"),
    ("                b2 = int(a8 / 2) - 2 * b4", "                b2 = int(a8 / 2) + 2 * b4"),
    ("b1 = a9 + 5 * s8(self.stub('1ECC', DS, actor) & 0xFF) - 2 * b3", "b1 = a9 + 4 * s8(self.stub('1ECC', DS, actor) & 0xFF) - 2 * b3"),
    ("b1 = a9 + 5 * s8(self.stub('1ECC', DS, actor) & 0xFF) - 2 * b3", "b1 = a9 + 5 * s8(self.stub('1ECC', DS, actor) & 0xFF) - b3"),
    ("                b4, b3 = 0, 1", "                b4, b3 = 1, 0"),
    ("                b2 = a8 + 3 * s8(STEP[1 if a8 < 0 else 0])", "                b2 = a8 + 3 * s8(STEP[1 if a8 <= 0 else 0])"),
    ("                b2 = a8 + 3 * s8(STEP[1 if a8 < 0 else 0])", "                b2 = a8 + 2 * s8(STEP[1 if a8 < 0 else 0])"),
    ("                t = -(a9 // abs(a9))", "                t = a9 // abs(a9)"),
    ("                b1 = (int((abs(a9) - 26) / 2) + 0x1C) * t", "                b1 = (int((abs(a9) - 26) / 2) + 0x1B) * t"),
    ("                b1 = (int((abs(a9) - 26) / 2) + 0x1C) * t", "                b1 = (int((abs(a9) - 25) / 2) + 0x1C) * t"),
    ("self.setb(p + 9, s8(b1) + b3 * ((self.stub('1E9F', DS, p) & 0xFF) - 7))", "self.setb(p + 9, s8(b1) + b3 * ((self.stub('1E9F', DS, p) & 0xFF) - 6))"),
    ("self.setb(p + 8, s8(b2) + b4 * ((self.stub('1E9F', DS, p) & 0xFF) - 7))", "self.setb(p + 8, s8(b2) + b4 * ((self.stub('1E9F', DS, p) & 0xFF) - 8))"),
    ("            if self.stub('1F99', DS, p) & 0xFF != 0:\n                self.setb(p + 0x13, 0)", "            if self.stub('1F99', DS, p) & 0xFF != 0:\n                self.setb(p + 0x13, 0xC)"),
    ("        self.stub('3977', DS, p)\n        if self.stub('1E4E', DS, p) & 0xFF != 0:\n            return", "        self.stub('3977', DS, p)\n        if self.stub('1E4E', DS, p) & 0xFF == 0:\n            return"),
    ("        while abs(s8(self.b(p + 9))) - abs(a9) < 4:", "        while abs(s8(self.b(p + 9))) - abs(a9) <= 4:"),
    ("        while abs(s8(self.b(p + 9))) - abs(a9) < 4:", "        while abs(self.b(p + 9)) - abs(a9) < 4:"),
    ("        if self.b(p + 8) == self.b(0xD0A8):", "        if self.b(p + 8) != self.b(0xD0A8):"),
    ("self.setb(p + 8, self.b(p + 8) + STEP[s8(self.stub('0D3F') & 0xFF)])", "self.setb(p + 8, self.b(p + 8) - STEP[s8(self.stub('0D3F') & 0xFF)])"),
    ("KINDS = {5: '448C'", "KINDS = {4: '448C'"),
    ("0xD: '4613'", "0xC: '4613'"),
    ("1: '561E', 2: '56EE'", "1: '56EE', 2: '561E'"),
    ("6: '4EAA', 7: '5BC2', 8: '5DA3', 9: '5CA1', 0xA: '5EB3'", "6: '4EAA', 7: '5BC2', 8: '5CA1', 9: '5DA3', 0xA: '5EB3'"),
    ("        elif kind == 0xB:\n            self.r60CA(p, bp - FRAME_72BB)", "        elif kind == 0xC:\n            self.r60CA(p, bp - FRAME_72BB)"),
    ("FRAME_72BB = 6 + 10", "FRAME_72BB = 6 + 8"),
    ("        self.stub('70D5', bp)", "        self.stub('70D5', bp - 2)"),
    ("(1 if self.b(p + 0x10) < 5 else 0)", "(1 if self.b(p + 0x10) <= 5 else 0)"),
    ("self.b(0xCF53) != 0 and self.b(p + 7) == self.b(0xD0A0) and", "self.b(0xCF53) != 0 and self.b(p + 7) == self.b(ACTOR) and"),
    ("and self.b(p + 0x13) != 0xC:", "and self.b(p + 0x13) != 0xB:"),
    ("            if self.b(ACTOR) != self.b(0xD0A0) and self.b(0xCF54) == 0:\n                self.stub('1DE2', 0x19)", "            if self.b(ACTOR) != self.b(0xD0A0) and self.b(0xCF54) != 0:\n                self.stub('1DE2', 0x19)"),
    ("self.stub('1DE2', 0x19)", "self.stub('1DE2', 0x18)"),
    ("            self.setb(0xCF54, saved)", "            pass"),
    ("        self.stub('6E28', DS, p)\n        if self.b(0xD0B8) != 0 and 5 * self.b(0x0D28) < self.w(p + 0x17):", "        self.stub('6E28', DS, p)\n        if self.b(0xD0B8) != 0 and 4 * self.b(0x0D28) < self.w(p + 0x17):"),
    ("5 * self.b(0x0D28) < self.w(p + 0x17)", "5 * self.b(0x0D28) <= self.w(p + 0x17)"),
    ("            if s8(self.rows15[row + 8]) > 1:", "            if s8(self.rows15[row + 8]) >= 1:"),
    ("            if s8(self.rows15[row + 8]) > 1:", "            if self.rows15[row + 8] > 1:"),
    ("row = 15 * self.w(p + 0xE) & 0xFFFF", "row = 14 * self.w(p + 0xE) & 0xFFFF"),
    ("            self.setw(p + 0x17, 0)", "            pass"),
    ("            if self.b(0xCF53) != 0:\n                self.chosen(i, bp)", "            if self.b(0xCF53) == 0:\n                self.chosen(i, bp)"),
    ("            if self.b(0xD074) != 0:\n                return\n            if i == 0x16:", "            if self.b(0xD074) == 0:\n                return\n            if i == 0x16:"),
    ("            if i == 0x16:\n                if self.w(0xD0BE) > 0:", "            if i == 0x15:\n                if self.w(0xD0BE) > 0:"),
    ("                    self.setw(0xD0BE, self.w(0xD0BE) - 2)", "                    self.setw(0xD0BE, self.w(0xD0BE) - 1)"),
    ("                if self.w(0xD0BE) > 0:", "                if self.w(0xD0BE) > 2:"),
    ("        if self.b(0xCF54) != 0 and not 1 <= self.b(0xD0BB) <= 4:\n            sel = 1", "        if self.b(0xCF54) != 0 and 1 <= self.b(0xD0BB) <= 4:\n            sel = 1"),
    ("        if self.b(0xCF54) != 0 and not 1 <= self.b(0xD0BB) <= 4:", "        if self.b(0xCF54) != 0 and not 1 <= self.b(0xD0BB) <= 3:"),
    ("self.b(0x0B2D + sel * 0x16 + i) > self.w(0xCF51)", "self.b(0x0B2D + sel * 0x16 + i) >= self.w(0xCF51)"),
    ("self.b(0x0B2D + sel * 0x16 + i) > self.w(0xCF51)", "self.b(0x0B2D + sel * 0x16 + i) > self.b(0xCF51)"),
    ("        if self.b(0xCF47) != 0:\n            first", "        if self.b(0xCF47) == 0:\n            first"),
    ("first = self.stub('1ECC', DS, 0xCD08) & 0xFF", "first = self.stub('1ECC', DS, 0xCD08)"),
    ("STEP[1 if self.b(0xCF47) < 0x80 else 0] == first", "STEP[1 if self.b(0xCF47) > 0 else 0] == first"),
    ("self.setw(0xD1C4 + 2 * same, self.w(0xD1C4 + 2 * same) + 1)", "self.setw(0xD1C4 + 2 * (1 - same), self.w(0xD1C4 + 2 * (1 - same)) + 1)"),
    ("        self.stub('7423', DS, 0xCF46)\n        self.stub('21D7')", "        self.stub('21D7')\n        self.stub('7423', DS, 0xCF46)"),
    ("slot = 1 if self.stub('1CD6') & 0xFF == 0 else 0", "slot = 1 if self.stub('1CD6') == 0 else 0"),
    ("slot = 1 if self.stub('1CD6') & 0xFF == 0 else 0", "slot = 0 if self.stub('1CD6') & 0xFF == 0 else 1"),
    ("(RECORDS + 0x19 * (self.b(0x0D56 + slot) + 1))", "(RECORDS + 0x19 * (self.b(0x0D56 + slot)))"),
    ("        if 1 <= self.b(0xD0BB) <= 4 and self.stub('1FB6', DS, rec) & 0xFF == 0:", "        if 1 <= self.b(0xD0BB) <= 4 and self.stub('1FB6', DS, rec) & 0xFF != 0:"),
    ("        if 1 <= self.b(0xD0BB) <= 4 and self.stub('1FB6', DS, rec) & 0xFF == 0:", "        if 0 <= self.b(0xD0BB) <= 4 and self.stub('1FB6', DS, rec) & 0xFF == 0:"),
    ("            if self.b(rec) != self.b(0xCF46) or self.stub('207F', self.w(0xCF46), DS, rec) & 0xFF != 0:", "            if self.b(rec) != self.b(0xCF46) and self.stub('207F', self.w(0xCF46), DS, rec) & 0xFF != 0:"),
    ("self.stub('207F', self.w(0xCF46), DS, rec) & 0xFF != 0:", "self.stub('207F', self.w(0xCF46), DS, rec) & 0xFF == 0:"),
    ("        if self.stub('46D4') & 0xFF != 0:\n            return", "        if self.stub('46D4') & 0xFF == 0:\n            return"),
    ("        for j in range(1, 0x17):", "        for j in range(1, 0x16):"),
    ("            if self.b(0xCF53) != 0:\n                self.stub('4DFF'", "            if True:\n                self.stub('4DFF'"),
    ("        if self.stub('1CA1', DS, rec) & 0xFF == 0:\n            self.r72BB", "        if self.stub('1CA1', DS, rec) & 0xFF != 0:\n            self.r72BB"),
    ("        player = self.b(0x0B17 + i)", "        player = self.b(0x0B18 + i)"),
    ("        if self.b(0x0B17 + i) == self.b(ACTOR):\n            self.stub('21D7')", "        if self.b(0x0B17 + i) != self.b(ACTOR):\n            self.stub('21D7')"),
    ("        self.stub('79ED')\n        self.stub('0A16', DS, 0xCF46)\n        self.stub('78B7')", "        self.stub('0A16', DS, 0xCF46)\n        self.stub('79ED')\n        self.stub('78B7')"),
    ("FRAME_7A02 = 8 + 10", "FRAME_7A02 = 8 + 8"),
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
