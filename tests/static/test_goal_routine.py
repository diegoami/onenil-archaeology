"""T330 (F325): the goal routine `0AB9:5083`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t330_check", ROOT / "runs/T330/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_09.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_09.asm']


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
    ("        rec = (RECORDS + 0x19 * actor) & 0xFFFF", "        rec = (RECORDS + 0x18 * actor) & 0xFFFF"),
    ("        who = self.w(rec + 0xE)", "        who = self.w(rec + 0xC)"),
    ("        if self.b(0xD1CA) != 0:\n            self.stub('1DB7', 0x27)", "        if self.b(0xD1CA) == 0:\n            self.stub('1DB7', 0x27)"),
    ("            self.stub('1DB7', 0x27)", "            self.stub('1DB7', 0x26)"),
    ("            self.stub('1DB7', 0x26)\n", "            self.stub('1DB7', 0x25)\n"),
    ("            if self.b(0xD6DD) != 0 and self.rows8[(who << 3) + 7] != 0:", "            if self.b(0xD6DD) != 0 and self.rows8[(who << 3) + 7] == 0:"),
    ("            if self.b(0xD6DD) != 0 and self.rows8[(who << 3) + 7] != 0:", "            if self.b(0xD6DD) == 0 and self.rows8[(who << 3) + 7] != 0:"),
    ("            if self.b(0xD6DD) != 0 and self.rows8[(who << 3) + 7] != 0:", "            if self.b(0xD6DD) != 0 and self.rows8[(who << 3) + 6] != 0:"),
    ("        self.rows15[15 * who + 5] = (self.rows15[15 * who + 5] + 1) & 0xFF", "        self.rows15[15 * who + 5] = (self.rows15[15 * who + 5] + 2) & 0xFF"),
    ("        self.rows15[15 * who + 5] = (self.rows15[15 * who + 5] + 1) & 0xFF", "        self.rows15[15 * who + 4] = (self.rows15[15 * who + 4] + 1) & 0xFF"),
    ("self.rows15[15 * who + 2:15 * who + 4] = ((self.rows15[15 * who + 2] + 256 * self.rows15[15 * who + 3] + 1) & 0xFFFF).to_bytes(2, 'little')", "self.rows15[15 * who + 2:15 * who + 4] = ((self.rows15[15 * who + 2] + 256 * self.rows15[15 * who + 3] + 2) & 0xFFFF).to_bytes(2, 'little')"),
    ("self.rows15[15 * who + 2:15 * who + 4] = ((self.rows15[15 * who + 2] + 256 * self.rows15[15 * who + 3] + 1) & 0xFFFF).to_bytes(2, 'little')", "self.rows15[15 * who + 2:15 * who + 4] = ((self.rows15[15 * who + 2] + 1) & 0xFF).to_bytes(1, 'little') + self.rows15[15 * who + 3:15 * who + 4]"),
    ("            self.stub('67D0', -1, 1, DS, rec)", "            self.stub('67D0', -1, 0, DS, rec)"),
    ("            self.stub('67D0', -1, 1, DS, rec)", "            self.stub('67D0', 1, 1, DS, rec)"),
    ("self.stub('67D0', s8(self.b(0x0D1A + self.rows8[(who << 3) + 6])), 1, DS, rec)", "self.stub('67D0', self.b(0x0D1A + self.rows8[(who << 3) + 6]), 1, DS, rec)"),
    ("self.stub('67D0', s8(self.b(0x0D1A + self.rows8[(who << 3) + 6])), 1, DS, rec)", "self.stub('67D0', s8(self.b(0x0D1B + self.rows8[(who << 3) + 6])), 1, DS, rec)"),
    ("self.stub('67D0', s8(self.b(0x0D1A + self.rows8[(who << 3) + 6])), 1, DS, rec)", "self.stub('67D0', s8(self.b(0x0D1A + self.rows8[(who << 3) + 7])), 1, DS, rec)"),
    ("        other = 1 if side & 0xFF == 0 else 0", "        other = 1 if side == 0 else 0"),
    ("        other = 1 if side & 0xFF == 0 else 0", "        other = 0 if side & 0xFF == 0 else 1"),
    ("        at = 62 * self.w(CLUBS + 2 * other) - 62 & 0xFFFF\n        scorer", "        at = 62 * self.w(CLUBS + 2 * other) - 60 & 0xFFFF\n        scorer"),
    ("        at = 62 * self.w(CLUBS + 2 * other) - 62 & 0xFFFF\n        scorer", "        at = 62 * self.w(CLUBS + 2 * (1 - other)) - 62 & 0xFFFF\n        scorer"),
    ("        if self.b(0xD6DD) != 0 and self.rows8[(scorer << 3) + 7] == 0:", "        if self.b(0xD6DD) != 0 and self.rows8[(scorer << 3) + 7] != 0:"),
    ("        if self.b(0xD6DD) != 0 and self.rows8[(scorer << 3) + 7] == 0:", "        if self.b(0xD6DD) == 0 and self.rows8[(scorer << 3) + 7] == 0:"),
    ("        draw = self.stub('0D3F')\n", "        draw = self.stub('0D3F') & 0xFF\n"),
    ("self.stub('67D0', -1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + other) + 1)) & 0xFFFF)", "self.stub('67D0', -1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + other))) & 0xFFFF)"),
    ("self.stub('67D0', -1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + other) + 1)) & 0xFFFF)", "self.stub('67D0', -1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + side) + 1)) & 0xFFFF)"),
    ("self.stub('67D0', -1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + other) + 1)) & 0xFFFF)", "self.stub('67D0', 1, draw, DS, (RECORDS + 0x19 * (self.b(0x0D56 + other) + 1)) & 0xFFFF)"),
    ("            side = 1 if side & 0xFF == 0 else 0", "            side = side"),
    ("            side = 1 if side & 0xFF == 0 else 0", "            side = 0 if side & 0xFF == 0 else 1"),
    ("        place = s8(side)", "        place = side & 0xFF"),
    ("        if self.b(0xD128 + place) < 0xB:", "        if self.b(0xD128 + place) <= 0xB:"),
    ("        if self.b(0xD128 + place) < 0xB:", "        if self.b(0xD128 + place) < 0xA:"),
    ("            self.setb(0xD128 + place, self.b(0xD128 + place) + 1)", "            self.setb(0xD128 + place, self.b(0xD128 + place) + 2)"),
    ("        entry = (0xD0E3 + 0x21 * place + 3 * self.b(0xD128 + place)) & 0xFFFF", "        entry = (0xD0E3 + 0x20 * place + 3 * self.b(0xD128 + place)) & 0xFFFF"),
    ("        entry = (0xD0E3 + 0x21 * place + 3 * self.b(0xD128 + place)) & 0xFFFF", "        entry = (0xD0E3 + 0x21 * place + 2 * self.b(0xD128 + place)) & 0xFFFF"),
    ("        entry = (0xD0E3 + 0x21 * place + 3 * self.b(0xD128 + place)) & 0xFFFF", "        entry = (0xD0E2 + 0x21 * place + 3 * self.b(0xD128 + place)) & 0xFFFF"),
    ("        spot = self.stub('1E9F', DS, rec) & 0xFF", "        spot = self.stub('1E9F', DS, rec) & 0xF"),
    ("        spot = self.stub('1E9F', DS, rec) & 0xFF", "        spot = self.stub('1E9F', DS, rec)"),
    ("self.stub('1E9F', DS, rec)", "self.stub('1E9F', DS, rec + 1)"),
    ("at = 62 * self.w(CLUBS + 2 * s8(kept)) + 2 * spot - 0x40 & 0xFFFF", "at = 62 * self.w(CLUBS + 2 * s8(side)) + 2 * spot - 0x40 & 0xFFFF"),
    ("at = 62 * self.w(CLUBS + 2 * s8(kept)) + 2 * spot - 0x40 & 0xFFFF", "at = 62 * self.w(CLUBS + 2 * s8(kept)) + spot - 0x40 & 0xFFFF"),
    ("at = 62 * self.w(CLUBS + 2 * s8(kept)) + 2 * spot - 0x40 & 0xFFFF", "at = 62 * self.w(CLUBS + 2 * s8(kept)) + 2 * spot - 0x3E & 0xFFFF"),
    ("        self.setb(entry + 2, extra)", "        self.setb(entry + 2, extra + 1)"),
    ("        self.setb(entry + 2, extra)", "        self.setb(entry + 3, extra)"),
    ("        if self.b(0xD0B7) != 0 or self.b(0xD1CA) != 0:", "        if self.b(0xD0B7) != 0 and self.b(0xD1CA) != 0:"),
    ("        if self.b(0xD0B7) != 0 or self.b(0xD1CA) != 0:", "        if self.b(0xD0B7) != 0:"),
    ("            self.setb(entry + 2, self.b(entry + 2) + 0x80)", "            self.setb(entry + 2, self.b(entry + 2) + 0x40)"),
    ("        if self.b(0xD1CA) == 0:\n            self.stub('2CB4', side)", "        if self.b(0xD1CA) != 0:\n            self.stub('2CB4', side)"),
    ("            self.stub('2CB4', side)", "            self.stub('2CB4', kept)"),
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
