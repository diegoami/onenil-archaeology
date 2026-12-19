"""T338 (F333): the menu screen `0AB9:B271`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t338_check", ROOT / "runs/T338/check.py")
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
    ("        at = 15 * who + 0xA", "        at = 15 * who + 0xB"),
    ("        at = 15 * who + 0xA", "        at = 14 * who + 0xA"),
    ("        self.setb(0x9A2A, 0)", "        self.setb(0x9A2A, 1)"),
    ("        self.stub('052F', DS, 0x176C, DS, 0xDD5C)", "        self.stub('052F', DS, 0x176D, DS, 0xDD5C)"),
    ("        self.stub('052F', DS, 0x145E, DS, 0xDD5C)", "        self.stub('052F', DS, 0x145F, DS, 0xDD5C)"),
    ("        self.stub('052F', DS, 0x176C, DS, 0xDD5C)\n        self.stub('052F', DS, 0x145E, DS, 0xDD5C)", "        self.stub('052F', DS, 0x145E, DS, 0xDD5C)\n        self.stub('052F', DS, 0x176C, DS, 0xDD5C)"),
    ("        if self.b(0x0D91) != 0 and self.rows8[(who << 3) + 6] > 1 and self.b(0x037E) < 0xC and self.stub('4F89', who) & 0xFF == 0:", "        if self.b(0x0D91) == 0 and self.rows8[(who << 3) + 6] > 1 and self.b(0x037E) < 0xC and self.stub('4F89', who) & 0xFF == 0:"),
    ("self.rows8[(who << 3) + 6] > 1 and", "self.rows8[(who << 3) + 6] >= 1 and"),
    ("self.rows8[(who << 3) + 6] > 1 and", "self.rows8[(who << 3) + 5] > 1 and"),
    ("self.b(0x037E) < 0xC and", "self.b(0x037E) <= 0xC and"),
    ("self.b(0x037E) < 0xC and", "self.b(0x037F) < 0xC and"),
    ("self.stub('4F89', who) & 0xFF == 0:", "self.stub('4F89', who) & 0xFF != 0:"),
    ("self.stub('4F89', who) & 0xFF == 0:", "self.stub('4F89', who) == 0:"),
    ("        if self.b(0x0C74) == 5 and free == 0:\n            self.setb(0x0C74, 1)", "        if self.b(0x0C74) == 5 and free == 1:\n            self.setb(0x0C74, 1)"),
    ("        if self.b(0x0C74) == 5 and free == 0:\n            self.setb(0x0C74, 1)", "        if self.b(0x0C74) == 4 and free == 0:\n            self.setb(0x0C74, 1)"),
    ("        if self.b(0x0C74) == 5 and free == 0:\n            self.setb(0x0C74, 1)", "        if self.b(0x0C74) == 5 and free == 0:\n            self.setb(0x0C74, 2)"),
    ("            self.stub('95B3', who)", "            self.stub('95B3', who + 1)"),
    ("            self.stub('0203', self.b(0x0C74) + 0xD, 2, 0x23)", "            self.stub('0203', self.b(0x0C74) + 0xC, 2, 0x23)"),
    ("            self.stub('0203', self.b(0x0C74) + 0xD, 2, 0x23)", "            self.stub('0203', self.b(0x0C74) + 0xD, 2, 0x22)"),
    ("            self.stub('0F8B', DS, 0x0C74, free + 4)", "            self.stub('0F8B', DS, 0x0C74, free + 5)"),
    ("            self.stub('0F8B', DS, 0x0C74, free + 4)", "            self.stub('0F8B', DS, 0x0C75, free + 4)"),
    ("            if self.b(0xDE88) == 2:\n                line", "            if self.b(0xDE88) == 3:\n                line"),
    ("                if line == 5:\n                    self.stub('B0F5', who, BP)", "                if line == 4:\n                    self.stub('B0F5', who, BP)"),
    ("                    self.stub('B0F5', who, BP)", "                    self.stub('B0F5', who, BP - 2)"),
    ("                elif self.stub('0259', line + 4, self.rows15[at]) & 0xFF == 0:", "                elif self.stub('0259', line + 4, self.rows15[at]) & 0xFF != 0:"),
    ("                elif self.stub('0259', line + 4, self.rows15[at]) & 0xFF == 0:", "                elif self.stub('0259', line + 3, self.rows15[at]) & 0xFF == 0:"),
    ("                    self.bit(at, line + 4, False)\n                    self.bit(at, line, True)", "                    self.bit(at, line + 4, True)\n                    self.bit(at, line, False)"),
    ("                    self.bit(at, line + 4, False)\n                    self.bit(at, line, True)", "                    self.bit(at, line + 3, False)\n                    self.bit(at, line, True)"),
    ("                elif self.stub('0259', line, self.rows15[at]) & 0xFF == 0:\n                    self.bit(at, line, False)", "                elif self.stub('0259', line, self.rows15[at]) & 0xFF != 0:\n                    self.bit(at, line, False)"),
    ("                elif self.stub('0259', line, self.rows15[at]) & 0xFF == 0:\n                    self.bit(at, line, False)", "                elif self.stub('0259', line, self.rows15[at]) & 0xFF == 0:\n                    self.bit(at, line, True)"),
    ("                    self.bit(at, line + 4, True)\n                    mark", "                    self.bit(at, line + 4, False)\n                    mark"),
    ("                    self.bit(at, line + 4, True)\n                    mark", "                    self.bit(at, line, True)\n                    mark"),
    ("mark = self.stub('0259', line, self.clubs[62 * self.rows8[who << 3] - 5 & 0xFFFF])", "mark = self.stub('0259', line, self.clubs[62 * self.rows8[who << 3] - 4 & 0xFFFF])"),
    ("mark = self.stub('0259', line, self.clubs[62 * self.rows8[who << 3] - 5 & 0xFFFF])", "mark = self.stub('0259', line, self.clubs[62 * self.rows8[who << 3 + 1] - 5 & 0xFFFF])"),
    ("self.stub('011D', line, ROWS15_SEG, at & 0xFFFF, mark)", "self.stub('011D', line, ROWS15_SEG, at & 0xFFFF, mark & 0xFF)"),
    ("self.stub('011D', line, ROWS15_SEG, at & 0xFFFF, mark)", "self.stub('011D', line, ROWS15_SEG, at + 1 & 0xFFFF, mark)"),
    ("            if self.b(0xDE88) in (1, 0xD):\n                break", "            if self.b(0xDE88) in (1, 0xC):\n                break"),
    ("            if self.b(0xDE88) in (1, 0xD):\n                break", "            if self.b(0xDE88) in (0, 0xD):\n                break"),
    ("        if self.b(0xDE88) == 0xD:\n            self.setb(0x9A2A, 1 if self.b(0x9A2A) == 0 else 0)", "        if self.b(0xDE88) == 1:\n            self.setb(0x9A2A, 1 if self.b(0x9A2A) == 0 else 0)"),
    ("            self.setb(0x9A2A, 1 if self.b(0x9A2A) == 0 else 0)", "            self.setb(0x9A2A, 1)"),
    ("            self.setb(0x9A2A, 1 if self.b(0x9A2A) == 0 else 0)", "            self.setb(0x9A2A, 0 if self.b(0x9A2A) == 0 else 1)"),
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
