"""T268 (F263): fourteen routines of the match engine's scene actions (`0AB9:43D2`, `406A`, `474B`, `4B4C`, `57E3`, `5902`, `5996`, `59B7`, `5A06`, `5A56`, `5A81`, `5AB6`, `5B21`, `5CC4`): the listing,
the table, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t268_check", ROOT / "runs/T268/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_07.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_07.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_table_holds():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert len(check.table_problems(raw=bytes([255, 2]))) == 2
    assert check.table_problems(model=mutated_model("TABLE = (255, 1)", "TABLE = (1, 255)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("TABLE = (255, 1)", "TABLE = (255, 255)"),
    ("RECORD_SIZE = 25", "RECORD_SIZE = 24"),
    ("SLOT_WORDS = 0xCF5C", "SLOT_WORDS = 0xCF5A"),
    ("COUNTERS = 0xD0D2", "COUNTERS = 0xD0D3"),
    ("LOCAL_COUNTERS = 0xD0D7", "LOCAL_COUNTERS = 0xD0D2"),
    ("return 1 if 1 <= self.b(0xD0BB) <= 4 else 0", "return 1 if 1 <= self.b(0xD0BB) <= 5 else 0"),
    ("return 1 if 1 <= self.b(0xD0BB) <= 4 else 0", "return 1 if 0 <= self.b(0xD0BB) <= 4 else 0"),
    ("self.stub('1A18', 1 if s8(r) < 0 else 0)\n            if self.b(0xD0BD) == 0:", "self.stub('1A18', 1 if s8(r) > 0 else 0)\n            if self.b(0xD0BD) == 0:"),
    ("self.stub('1A18', 1 if s8(r) < 0 else 0)", "self.stub('1A18', 1 if r & 0xFF >= 0x80 or r == 0 else 0)"),
    ("self.stub('1E14', 0x43)\n            self.setb(0xD0BD, 1)", "self.stub('1E14', 0x43)\n            self.setb(0xD0BD, 0)"),
    ("            if self.b(0xD0BD) == 0:\n                self.stub('1E14', 0x43)", "            if self.b(0xD0BD) != 0:\n                self.stub('1E14', 0x43)"),
    ("if self.b(TAKEN) != 0:\n            r = self.stub('1ECC', DS, self.rec(self.b(TAKEN)))", "if self.b(TAKEN) != 0:\n            r = self.stub('1ECC', DS, self.rec(self.b(ACTOR)))"),
    ("if self.b(off + 7) == self.b(TARGET):", "if self.b(off + 7) != self.b(TARGET):"),
    ("if r & 0xFF != 0 or self.w(0xCF51) < 10 else", "if r & 0xFF != 0 and self.w(0xCF51) < 10 else"),
    ("if r & 0xFF != 0 or self.w(0xCF51) < 10 else", "if r != 0 or self.w(0xCF51) < 10 else"),
    ("self.w(0xCF51) < 10 else self.w(0xD0A6)", "self.w(0xCF51) <= 10 else self.w(0xD0A6)"),
    ("self.w(0xCF51) < 10 else self.w(0xD0A6)", "self.b(0xCF51) < 10 else self.w(0xD0A6)"),
    ("self.setw(off + 8, self.w(POINTERS) if", "self.setw(off + 6, self.w(POINTERS) if"),
    ("self.setb(ACTOR, self.b(off + 7))\n        self.stub('1DB7', args[0])", "self.setb(ACTOR, self.b(off + 8))\n        self.stub('1DB7', args[0])"),
    ("            self.setb(ACTOR, byte)\n        self.setb(0xD0B7, 0)", "            self.setb(ACTOR, byte)\n        self.setb(0xD0B7, 1)"),
    ("            self.setb(ACTOR, byte)", "            self.setb(ACTOR, self.b(off + 7))"),
    ("side = s8(self.stub('1CBB', seg, off))", "side = self.stub('1CBB', seg, off) & 0xFF"),
    ("if self.b(FREE) == 0:\n            side = s8(", "if self.b(FREE) != 0:\n            side = s8("),
    ("for i in range(1, 0x17):", "for i in range(1, 0x16):"),
    ("for i in range(1, 0x17):", "for i in range(0, 0x16):"),
    ("self.stub('0000', i) & 0xFF == 0 and self.b(ACTOR) != i", "self.stub('0000', i) & 0xFF == 0 and self.b(ACTOR) == i"),
    ("self.stub('0000', i) & 0xFF == 0 and", "self.stub('0000', i) & 0xFF != 0 and"),
    ("self.stub('20F5', self.w(self.rec(i)), DS, self.rec(self.b(ACTOR))) & 0xFF != 0", "self.stub('20F5', self.w(self.rec(i)), DS, self.rec(self.b(ACTOR))) & 0xFF == 0"),
    ("self.stub('20F5', self.w(self.rec(i)), DS, self.rec(self.b(ACTOR)))", "self.stub('20F5', self.w(self.rec(i) + 2), DS, self.rec(self.b(ACTOR)))"),
    ("self.setb(TARGET, 0)\n        self.setb(0xCF53, 1)", "self.setb(TARGET, 1)\n        self.setb(0xCF53, 1)"),
    ("self.setb(0xCF53, 1)", "self.setb(0xCF53, 0)"),
    ("self.setw(0xCF51, 0)", "self.setw(0xCF50, 0)"),
    ("self.stub('1ECC', DS, rec) * 0x1C)", "self.stub('1ECC', DS, rec) * 0x1D)"),
    ("self.setb(POINT, self.step(self.b(POINTERS)) << 3)\n            self.setb(POINT + 1, self.step(self.b(POINTERS + 1)) * 0x24)", "self.setb(POINT, self.step(self.b(POINTERS)) << 2)\n            self.setb(POINT + 1, self.step(self.b(POINTERS + 1)) * 0x24)"),
    ("self.step(self.b(POINTERS + 1)) * 0x24", "self.step(self.b(POINTERS + 1)) * 0x23"),
    ("self.step(self.b(POINTERS + 1)) * 0x24", "self.step(self.b(POINTERS)) * 0x24"),
    ("return TABLE[1 if s8(a) > 0 else 0]", "return TABLE[1 if a > 0 else 0]"),
    ("return TABLE[1 if s8(a) > 0 else 0]", "return TABLE[1 if s8(a) >= 0 else 0]"),
    ("self.setw(POINT, self.w(POINTERS))", "self.setw(POINT, self.b(POINTERS))"),
    ("self.setb(POINT, self.step(self.b(POINTERS)) << 1)", "self.setb(POINT, self.step(self.b(POINTERS)) << 3)"),
    ("self.stub('1ECC', DS, rec) * -0x21", "self.stub('1ECC', DS, rec) * 0x21"),
    ("self.setb(POINT + 1, self.b(POINTERS + 1))", "self.setb(POINT + 1, self.b(POINTERS))"),
    ("            self.setw(POINT, self.w(rec))", "            self.setw(POINT, self.w(rec + 2))"),
    ("self.setw(rec + 8, point)\n        self.setw(POINTERS, point)", "self.setw(rec + 8, point)"),
    ("self.setw(rec + 8, point)", "self.setw(rec + 6, point)"),
    ("self.setb(rec + 0x11, self.stub('19A0') + 10 + near * 10)", "self.setb(rec + 0x11, self.stub('19A0') + 10 + near)"),
    ("self.setb(rec + 0x11, self.stub('19A0') + 10 + near * 10)", "self.setb(rec + 0x11, self.stub('19A0') + near * 10)"),
    ("self.setw(SLOT_WORDS + 10 * s8(side) + 2 * k, self.stub('B6BD', side, k))", "self.setw(SLOT_WORDS + 10 * s8(side) + k, self.stub('B6BD', side, k))"),
    ("self.setw(SLOT_WORDS + 10 * s8(side) + 2 * k, self.stub('B6BD', side, k))", "self.setw(SLOT_WORDS + 10 * side + 2 * k, self.stub('B6BD', side, k))"),
    ("self.stub('0E7A', self.w(FIRST + 2 * s8(side))) & 0xFF != 0", "self.stub('0E7A', self.w(FIRST + 2 * s8(side))) & 0xFF == 0"),
    ("self.stub('0E7A', self.w(FIRST + 2 * s8(side)))", "self.stub('0E7A', self.w(FIRST + 2 * k))"),
    ("self.stub('1455', side, self.b(KINDS + k), k)", "self.stub('1455', side, self.b(KINDS + side), k)"),
    ("slot = self.b(SLOTS + s8(side)) + slot if slot < 12 else self.b(SIDES + s8(side))", "slot = self.b(SLOTS + s8(side)) + slot if slot <= 12 else self.b(SIDES + s8(side))"),
    ("slot = self.b(SLOTS + s8(side)) + slot if slot < 12 else self.b(SIDES + s8(side))", "slot = slot if slot < 12 else self.b(SIDES + s8(side))"),
    ("slot = self.stub('577F', side, k) & 0xFFFF", "slot = self.stub('577F', side, k) & 0xFF"),
    ("slot = self.stub('577F', side, k) & 0xFFFF", "slot = self.stub('577F', k, side) & 0xFFFF"),
    ("where = COUNTERS + 10 * s8(self.stub('1CD6')) + s8(b)", "where = COUNTERS + 10 * s8(self.stub('1CD6')) + b"),
    ("where = COUNTERS + 10 * s8(self.stub('1CD6')) + s8(b)", "where = COUNTERS + 10 * (self.stub('1CD6') & 0xFF) + s8(b)"),
    ("self.stub('1DB7', a)\n        where", "self.stub('1DB7', b)\n        where"),
    ("self.setb(where, self.b(where) + 1)", "self.setb(where, self.b(where) + 2)"),
    ("        if self.b(FREE) == 0:\n            self.setb(TAKEN, 0)\n            self.stub('6B2F')\n            self.r57E3(", "        if self.b(FREE) != 0:\n            self.setb(TAKEN, 0)\n            self.stub('6B2F')\n            self.r57E3("),
    ("self.b(SIDES + (0 if self.stub('1CD6') & 0xFF != 0 else 1)), 7]", "self.b(SIDES + (1 if self.stub('1CD6') & 0xFF != 0 else 0)), 7]"),
    ("self.b(SIDES + (0 if self.stub('1CD6') & 0xFF != 0 else 1)), 7]", "self.b(SIDES + (0 if self.stub('1CD6') != 0 else 1)), 7]"),
    ("self.stub('1DB7', 0x2B)", "self.stub('1DB7', 0x2A)"),
    ("self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.rec(self.b(ACTOR)))) > 0 else 0)\n\n    def r5A06", "self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.rec(self.b(ACTOR)))) < 0 else 0)\n\n    def r5A06"),
    ("self.stub('1A18', 1 if s8(self.stub('1ECC', DS, self.rec(self.b(ACTOR)))) > 0 else 0)\n\n    def r5A06", "self.stub('1A18', 1 if self.stub('1ECC', DS, self.rec(self.b(ACTOR))) & 0xFF > 0 else 0)\n\n    def r5A06"),
    ("self.r5902([0 if self.stub('1CD6') & 0xFF != 0 else 1, 2, 9])", "self.r5902([1 if self.stub('1CD6') & 0xFF != 0 else 0, 2, 9])"),
    ("self.r5902([0 if self.stub('1CD6') & 0xFF != 0 else 1, 2, 9])", "self.r5902([0 if self.stub('1CD6') & 0xFF != 0 else 1, 2, 8])"),
    ("self.setb(STAGE, self.b(ACTOR))", "self.setb(STAGE, self.b(TAKEN))"),
    ("self.r5996([0, 0x2D])", "self.r5996([1, 0x2D])"),
    ("self.stub('01E0', 2)", "self.stub('01E0', 3)"),
    ("self.r5902([self.stub('1CD6'), 3, 10])", "self.r5902([self.stub('1CD6'), 3, 9])"),
    ("self.r5996([2, 0x39])\n        self.setb(0xD0B7, 1)", "self.r5996([2, 0x39])\n        self.setb(0xD0B7, 0)"),
    ("self.r5996([2, 0x39])", "self.r5996([1, 0x39])"),
    ("self.r5902([side, 5, 8])", "self.r5902([side, 4, 8])"),
    ("self.r5996([1, 0x3A])\n            else:\n                self.stub('1DB7', 0x38)", "self.stub('1DB7', 0x3A)\n            else:\n                self.r5996([1, 0x38])"),
    ("if flag & 0xFF:", "if flag & 0xFFFF:"),
    ("if flag & 0xFF:", "if flag & 0x7F:"),
    ("reach = s8(self.stub('1ECC', DS, self.rec(self.b(SLOTS + s8(side)) + 1))) * s8(self.b(POINTERS + 1))", "reach = s8(self.stub('1ECC', DS, self.rec(self.b(SLOTS + s8(side)) + 1))) * self.b(POINTERS + 1)"),
    ("reach = s8(self.stub('1ECC', DS, self.rec(self.b(SLOTS + s8(side)) + 1)))", "reach = (self.stub('1ECC', DS, self.rec(self.b(SLOTS + s8(side)) + 1)) & 0xFF)"),
    ("self.rec(self.b(SLOTS + s8(side)) + 1)", "self.rec(self.b(SLOTS + s8(side)))"),
    ("if reach >= 0x12 and abs(s8(self.b(POINTERS))) <= 4:", "if reach >= 0x12 and abs(self.b(POINTERS)) <= 4:"),
    ("if reach >= 0x12 and abs(s8(self.b(POINTERS))) <= 4:", "if reach >= 0x12 and abs(s8(self.b(POINTERS + 1))) <= 4:"),
    ("if reach >= 0x12 and abs(s8(self.b(POINTERS))) <= 4:", "if reach > 0x12 and abs(s8(self.b(POINTERS))) <= 4:"),
    ("self.r5902([side, 4, 0xB])", "self.r5902([side, 3, 0xB])"),
    ("self.r57E3([self.b(SIDES + s8(side)), 0xB])\n        self.r5996([1, 0x3A])", "self.r57E3([self.b(SIDES + s8(side)), 0xB])"),
    ("if self.stub('207F', self.w(POINTERS), DS, self.rec(self.b(ACTOR))) & 0xFF != 0:", "if self.stub('207F', self.w(POINTERS), DS, self.rec(self.b(ACTOR))) & 0xFF == 0:"),
    ("if self.stub('207F', self.w(POINTERS), DS, self.rec(self.b(ACTOR))) & 0xFF != 0:", "if self.stub('207F', self.b(POINTERS), DS, self.rec(self.b(ACTOR))) & 0xFF != 0:"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['value'] ^= 1
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
