"""T275 (F270): ten routines of the match engine's action loop (`0AB9:4180`, `4218`, `4416`, `4613`, `4665`, `46D4`, `4794`, `4B6B`, `4E5C`, `537C`): the listing, the rule against the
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
spec = importlib.util.spec_from_file_location("t275_check", ROOT / "runs/T275/check.py")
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


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0 and self.w(0xCF51) == 0:", "if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0:"),
    ("if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0 and self.w(0xCF51) == 0:", "if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) == 0 and self.w(0xCF51) == 0:"),
    ("if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0 and self.w(0xCF51) == 0:", "if self.stub('0000', self.rec[7]) != 0 and self.b(0xCF53) != 0 and self.w(0xCF51) == 0:"),
    ("if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0 and self.w(0xCF51) == 0:", "if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.b(0xCF53) != 0 and self.b(0xCF51) == 0:"),
    ("            self.rec[0x13] = 5\n        elif self.rec[0x11] > 0:", "            self.rec[0x13] = 4\n        elif self.rec[0x11] > 0:"),
    ("        elif self.rec[0x11] > 0:\n            self.rec[0x11] -= 1", "        elif self.rec[0x11] > 1:\n            self.rec[0x11] -= 1"),
    ("        else:\n            self.rec[0x13] = 5\n        self.rec[8:10]", "        else:\n            self.rec[0x13] = 6\n        self.rec[8:10]"),
    ("self.rec[8:10] = self.rec[0:2]", "self.rec[8:10] = self.rec[2:4]"),
    ("if self.stub('0D1C', self.b(0xA98 + s8(self.b(0xD0B7)))) & 0xFF != 0:", "if self.stub('0D1C', self.b(0xA98 + s8(self.b(0xD0B7)))) & 0xFF == 0:"),
    ("if self.stub('0D1C', self.b(0xA98 + s8(self.b(0xD0B7)))) & 0xFF != 0:", "if self.stub('0D1C', self.b(0xA98 + self.b(0xD0B7))) & 0xFF != 0:"),
    ("            if self.b(0xD0BB) == 5:\n                return", "            if self.b(0xD0BB) == 4:\n                return"),
    ("if args[0] & 0xFF == 0x1B and self.stub('0D3F') & 0xFF != 0:", "if args[0] & 0xFF == 0x1A and self.stub('0D3F') & 0xFF != 0:"),
    ("if args[0] & 0xFF == 0x1B and self.stub('0D3F') & 0xFF != 0:", "if args[0] == 0x1B and self.stub('0D3F') & 0xFF != 0:"),
    ("if args[0] & 0xFF == 0x1B and self.stub('0D3F') & 0xFF != 0:", "if args[0] & 0xFF == 0x1B and self.stub('0D3F') & 0xFF == 0:"),
    ("self.setw(0xCF4F, -self.w(0xCF4F))", "self.setw(0xCF4F, self.w(0xCF4F))"),
    ("self.setw(0xCF4D, -self.w(0xCF4D))", "self.setw(0xCF4D, self.w(0xCF4D) + 1)"),
    ("self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))", "self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 1))"),
    ("self.setw(0xCF51, self.stub('04C0', 0, 1, 0, self.w(0xCF51) >> 2))", "self.setw(0xCF51, self.stub('04C0', 1, 0, 0, self.w(0xCF51) >> 2))"),
    ("            self.stub('1DB7', args[0])\n            self.flag = 1", "            self.stub('1DB7', args[0] + 1)\n            self.flag = 1"),
    ("            self.flag = 1\n            self.setb(0xD0B7, 0)", "            self.flag = 0\n            self.setb(0xD0B7, 0)"),
    ("            self.flag = 1\n            self.setb(0xD0B7, 0)", "            self.flag = 1\n            self.setb(0xD0B7, 1)"),
    ("if self.b(0xD0B8) != 0 or self.b(0xD0B7) != 0:", "if self.b(0xD0B8) != 0 and self.b(0xD0B7) != 0:"),
    ("if self.stub('0000', self.b(ACTOR)) & 0xFF == 0 and self.w(0xCF51) != 0:", "if self.stub('0000', self.b(ACTOR)) & 0xFF == 0 or self.w(0xCF51) != 0:"),
    ("if self.stub('0000', self.b(ACTOR)) & 0xFF == 0 and self.w(0xCF51) != 0:", "if self.stub('0000', self.b(ACTOR)) & 0xFF != 0 and self.w(0xCF51) != 0:"),
    ("if abs(s8(self.b(0xCF47))) == 0x25 and abs(s8(self.b(0xCF46))) <= 1:", "if abs(self.b(0xCF47)) == 0x25 and abs(s8(self.b(0xCF46))) <= 1:"),
    ("if abs(s8(self.b(0xCF47))) == 0x25 and abs(s8(self.b(0xCF46))) <= 1:", "if abs(s8(self.b(0xCF47))) == 0x25 and abs(s8(self.b(0xCF46))) <= 2:"),
    ("if abs(s8(self.b(0xCF47))) == 0x25 and abs(s8(self.b(0xCF46))) <= 1:", "if abs(s8(self.b(0xCF47))) >= 0x25 and abs(s8(self.b(0xCF46))) <= 1:"),
    ("if abs(s8(self.b(0xCF46))) == 0 or self.stub('0D1C', 4) & 0xFF != 0:", "if abs(s8(self.b(0xCF46))) == 1 or self.stub('0D1C', 4) & 0xFF != 0:"),
    ("if abs(s8(self.b(0xCF46))) == 0 or self.stub('0D1C', 4) & 0xFF != 0:", "if abs(s8(self.b(0xCF46))) == 0 or self.stub('0D1C', 4) & 0xFF == 0:"),
    ("if abs(s8(self.b(0xCF46))) == 0 or self.stub('0D1C', 4) & 0xFF != 0:", "if abs(s8(self.b(0xCF46))) == 0 or self.stub('0D1C', 3) & 0xFF != 0:"),
    ("self.r4665([self.b(0xA96 + kind)])", "self.r4665([self.b(0xA95 + kind)])"),
    ("first = self.stub('076D', self.stub('1AE2', self.b(0xA92 + s8(self.b(POINT_KIND))), DS, self.actor_record()))", "first = self.stub('076D', self.stub('1AE2', self.b(0xA92 + s8(self.b(POINT_KIND))), DS, self.actor_record() + 1))"),
    ("self.b(0xA92 + s8(self.b(POINT_KIND)))", "self.b(0xA92 + self.b(POINT_KIND))"),
    ("if self.b(POINT_KIND) == 0 and self.stub('1F33', *PTR) & 0xFF != 0:", "if self.b(POINT_KIND) == 0 or self.stub('1F33', *PTR) & 0xFF != 0:"),
    ("if self.b(POINT_KIND) == 0 and self.stub('1F33', *PTR) & 0xFF != 0:", "if self.b(POINT_KIND) == 0 and self.stub('1F33', *PTR) & 0xFF == 0:"),
    ("second = self.stub('076D', self.stub('1AE2', self.b(0xA90 + s8(self.b(POINT_KIND))), *PTR) * self.b(0xA94 + kind))", "second = self.stub('076D', self.stub('1AE2', self.b(0xA90 + s8(self.b(POINT_KIND))), *PTR) + self.b(0xA94 + kind))"),
    ("second = self.stub('076D', self.stub('1AE2', self.b(0xA90 + s8(self.b(POINT_KIND))), *PTR) * self.b(0xA94 + kind))", "second = self.stub('076D', self.stub('1AE2', self.b(0xA90 + s8(self.b(POINT_KIND))), *PTR) * self.b(0xA94 + 1 - kind))"),
    ("if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:", "if second & 0xFFFF > first & 0xFFFF:"),
    ("if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:", "if (second & 0xFFFF) ^ 0x8000 >= (first & 0xFFFF) ^ 0x8000:"),
    ("if (second & 0xFFFF) ^ 0x8000 > (first & 0xFFFF) ^ 0x8000:", "if (second & 0xFF) ^ 0x80 > (first & 0xFF) ^ 0x80:"),
    ("        if self.stub('3B5A', *PTR) & 0xFF != 0:\n            if self.stub('0D3F') & 0xFF != 0:", "        if self.stub('3B5A', *PTR) != 0:\n            if self.stub('0D3F') & 0xFF != 0:"),
    ("            if self.stub('0D3F') & 0xFF != 0:\n                self.stub('6CCE', self.rec[7])", "            if self.stub('0D3F') & 0xFF == 0:\n                self.stub('6CCE', self.rec[7])"),
    ("self.stub('6CCE', self.rec[7])", "self.stub('6CCE', self.rec[8])"),
    ("if self.stub('0000', self.rec[7]) & 0xFF != 0 or self.stub('1E4E', *PTR) & 0xFF != 0:\n            return 0", "if self.stub('0000', self.rec[7]) & 0xFF != 0 and self.stub('1E4E', *PTR) & 0xFF != 0:\n            return 0"),
    ("if self.stub('20F5', self.w(POINTERS), *PTR) & 0xFF == 0:", "if self.stub('20F5', self.w(POINTERS), *PTR) & 0xFF != 0:"),
    ("if self.stub('20F5', self.w(POINTERS), *PTR) & 0xFF == 0:", "if self.stub('20F5', self.w(0xCF47), *PTR) & 0xFF == 0:"),
    ("return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 or self.stub('1A4C', 6, *PTR) & 0xFF == 0 else 0", "return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 and self.stub('1A4C', 6, *PTR) & 0xFF == 0 else 0"),
    ("return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 or self.stub('1A4C', 6, *PTR) & 0xFF == 0 else 0", "return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 or self.stub('1A4C', 6, *PTR) & 0xFF != 0 else 0"),
    ("return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 or self.stub('1A4C', 6, *PTR) & 0xFF == 0 else 0", "return 1 if self.stub('2129', self.rw(0), *PTR) & 0xFF != 0 or self.stub('1A4C', 5, *PTR) & 0xFF == 0 else 0"),
    ("        if self.b(FREE) != 0:\n            self.setw(0xCF51, 0)", "        if self.b(FREE) == 0:\n            self.setw(0xCF51, 0)"),
    ("self.stub('474B', 0x1D)", "self.stub('474B', 0x1C)"),
    ("if self.stub('20F5', self.rw(0), *PTR) & 0xFF != 0:\n            self.stub('3B21', *PTR)", "if self.stub('20F5', self.rw(0), *PTR) & 0xFF == 0:\n            self.stub('3B21', *PTR)"),
    ("self.stub('2FAA', 9, *PTR)", "self.stub('2FAA', 8, *PTR)"),
    ("if kind != 0 and self.stub('4B4C') & 0xFF == 0:", "if kind != 0 and self.stub('4B4C') & 0xFF != 0:"),
    ("if kind != 0 and self.stub('4B4C') & 0xFF == 0:", "if kind == 0 and self.stub('4B4C') & 0xFF == 0:"),
    ("if kind != 0 and self.stub('4B4C') & 0xFF == 0:", "if kind != 0 and self.stub('4B4C') == 0:"),
    ("            self.stub('1DB7', 0x20)", "            self.stub('1DB7', 0x21)"),
    ("self.stub('1DB7', self.b(0xAA2 + s8(near)))", "self.stub('1DB7', self.b(0xAA2 + near))"),
    ("self.setb(POINT_KIND, self.stub('0D3F'))", "self.setb(POINT_KIND, self.stub('0D3F') & 1)"),
    ("self.setb(ACTOR, self.b(SLOTS + s8(self.stub('1CD6'))) + 10)", "self.setb(ACTOR, self.b(SLOTS + s8(self.stub('1CD6'))) + 9)"),
    ("self.setb(ACTOR, self.b(SLOTS + s8(self.stub('1CD6'))) + 10)", "self.setb(ACTOR, self.b(SLOTS + (self.stub('1CD6') & 0xFF)) + 10)"),
    ("self.setb(ACTOR, self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1)) + 10)", "self.setb(ACTOR, self.b(SLOTS + (1 if self.stub('1CD6') & 0xFF != 0 else 0)) + 10)"),
    ("self.setb(ACTOR, self.b(SLOTS + (0 if self.stub('1CD6') & 0xFF != 0 else 1)) + 10)", "self.setb(ACTOR, self.b(SLOTS + (0 if self.stub('1CD6') != 0 else 1)) + 10)"),
    ("        self.setb(0xD0B8, 0)\n        self.stub('6B2F')", "        self.setb(0xD0B8, 1)\n        self.stub('6B2F')"),
    ("        self.setb(0xD1CA, 0)\n        self.stub('1D3A')", "        self.setb(0xD1CA, 1)\n        self.stub('1D3A')"),
    ("self.stub('1C7E', 1)", "self.stub('1C7E', 2)"),
    ("self.setb(0xCF47, TABLE[1 if s8(self.b(0xCF47)) > 0 else 0] * 0x27)", "self.setb(0xCF47, TABLE[1 if self.b(0xCF47) > 0 else 0] * 0x27)"),
    ("self.setb(0xCF47, TABLE[1 if s8(self.b(0xCF47)) > 0 else 0] * 0x27)", "self.setb(0xCF47, TABLE[1 if s8(self.b(0xCF47)) >= 0 else 0] * 0x27)"),
    ("self.setb(0xCF47, TABLE[1 if s8(self.b(0xCF47)) > 0 else 0] * 0x27)", "self.setb(0xCF47, TABLE[1 if s8(self.b(0xCF47)) > 0 else 0] * 0x26)"),
    ("self.stub('1DB7', 0x28 if self.b(POINTERS) == 0 else 0x29)", "self.stub('1DB7', 0x28 if self.b(POINTERS) != 0 else 0x29)"),
    ("self.stub('1DB7', 0x28 if self.b(POINTERS) == 0 else 0x29)", "self.stub('1DB7', 0x28 if self.w(POINTERS) == 0 else 0x29)"),
    ("self.setw(0xD0BE, 0x14)", "self.setw(0xD0BE, 0x15)"),
    ("if self.b(0xD0A1) == 0 or self.stub('6D83') & 0xFF != 0:", "if self.b(0xD0A1) == 0 and self.stub('6D83') & 0xFF != 0:"),
    ("if self.b(0xD0A1) == 0 or self.stub('6D83') & 0xFF != 0:", "if self.b(0xD0A1) != 0 or self.stub('6D83') & 0xFF != 0:"),
    ("if self.b(0xD0A1) == 0 or self.stub('6D83') & 0xFF != 0:", "if self.b(0xD0A1) == 0 or self.stub('6D83') & 0xFF == 0:"),
    ("self.stub('5A81', 0 if self.stub('1CD6') & 0xFF != 0 else 1, 0)", "self.stub('5A81', 1 if self.stub('1CD6') & 0xFF != 0 else 0, 0)"),
    ("self.stub('5A81', 0 if self.stub('1CD6') & 0xFF != 0 else 1, 0)", "self.stub('5A81', 0 if self.stub('1CD6') & 0xFF != 0 else 1, 1)"),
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
