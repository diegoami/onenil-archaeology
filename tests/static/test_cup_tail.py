"""T322 (F317): the cup tail `0AB9:E87A` and the week step `1B55:73D5`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t322_check", ROOT / "runs/T322/check.py")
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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_22.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_22.asm']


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
    ("        for i in range(1, self.w(0xD686) + 1):", "        for i in range(0, self.w(0xD686) + 1):"),
    ("        for i in range(1, self.w(0xD686) + 1):", "        for i in range(1, self.w(0xD686)):"),
    ("        for i in range(1, self.w(0xD686) + 1):", "        for i in range(1, self.b(0xD686) + 1):"),
    ("            club = self.b(0xD4FB + i)", "            club = self.b(0xD4FA + i)"),
    ("kind = self.table[(0xAE * club + 3 * week - 0xB1) & 0xFFFF]", "kind = self.table[(0xAD * club + 3 * week - 0xB1) & 0xFFFF]"),
    ("kind = self.table[(0xAE * club + 3 * week - 0xB1) & 0xFFFF]", "kind = self.table[(0xAE * club + 2 * week - 0xB1) & 0xFFFF]"),
    ("kind = self.table[(0xAE * club + 3 * week - 0xB1) & 0xFFFF]", "kind = self.table[(0xAE * club + 3 * week - 0xB0) & 0xFFFF]"),
    ("            if self.b(0x0D0C + s8(kind)) == week:", "            if self.b(0x0D0C + kind) == week:"),
    ("            if self.b(0x0D0C + s8(kind)) == week:", "            if self.b(0x0D0C + s8(kind)) != week:"),
    ("            if self.b(0x0D0C + s8(kind)) == week:", "            if self.b(0x0D0D + s8(kind)) == week:"),
    ("                self.r73D5(BP_E87A - FRAME_E87A)", "                self.r73D5(BP_E87A)"),
    ("FRAME_E87A = 8 + 4 + 4 + 2", "FRAME_E87A = 8 + 4 + 4"),
    ("BP_73D5 = 0xFFE6", "BP_73D5 = 0xFFE4"),
    ("        if self.bank[0] in FINALS:", "        if self.bank[0] not in FINALS:"),
    ("FINALS[self.bank[0]] + (bp,))", "(bp,) + FINALS[self.bank[0]])"),
    ("0x25: (3, 8, 2)", "0x25: (3, 8, 3)"),
    ("0x25: (3, 8, 2)", "0x24: (3, 8, 2)"),
    ("0x33: (4, 7, 2)", "0x33: (4, 8, 2)"),
    ("0x33: (4, 7, 2)", "0x34: (4, 7, 2)"),
    ("0x30: (7, 7, 4)", "0x30: (7, 7, 2)"),
    ("0x30: (7, 7, 4)", "0x31: (7, 7, 4)"),
    ("0x35: (8, 8, 4)", "0x35: (8, 7, 4)"),
    ("0x35: (8, 8, 4)", "0x36: (8, 8, 4)"),
    ("0x39: (6, 6, 6)", "0x39: (6, 6, 4)"),
    ("0x39: (6, 6, 6)", "0x38: (6, 6, 6)"),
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
