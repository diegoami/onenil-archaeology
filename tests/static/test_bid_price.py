"""T398 (F393): the bid screen `01EF:0B1F`'s price path: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t398_check", ROOT / "runs/T398/check.py")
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
    ('        row = 62 * club - 0x3E', '        row = 62 * club - 0x3D'),
    ('        kept = self.clubs[row + 0x36]', '        kept = self.clubs[row + 0x35]'),
    ('        if kept == 0:', '        if kept != 0:'),
    ('self.rows8[(self.clubs[row] | self.clubs[row + 1] << 8) * 8 + 5]', 'self.rows8[(self.clubs[row] | self.clubs[row + 1] << 8) * 8 + 4]'),
    ('        return 0xB1 - self.clubs[row + 0x33] + 0x10 - kept & 0xFFFF', '        return 0xB0 - self.clubs[row + 0x33] + 0x10 - kept & 0xFFFF'),
    ('        return 0xB1 - self.clubs[row + 0x33] + 0x10 - kept & 0xFFFF', '        return 0xB1 - self.clubs[row + 0x34] + 0x10 - kept & 0xFFFF'),
    ('        return 0xB1 - self.clubs[row + 0x33] + 0x10 - kept & 0xFFFF', '        return 0xB1 - self.clubs[row + 0x33] + 0x11 - kept & 0xFFFF'),
    ('max(level - second + first, 4)', 'max(level - second + first, 5)'),
    ('max(level - second + first, 4), 0xFF)', 'max(level - second + first, 4), 0xFE)'),
    ('self.clubs[row - 7]', 'self.clubs[row - 6]'),
    ('self.b(0x1274 + self.signed(self.clubs[row - 7], 8))', 'self.b(0x1274 + self.clubs[row - 7])'),
    ('            score += (self.rows15[15 * player + 2] | self.rows15[15 * player + 3] << 8) // 10', '            score += (self.rows15[15 * player + 2] | self.rows15[15 * player + 3] << 8) // 8'),
    ('            score += (self.rows15[15 * player + 2] | self.rows15[15 * player + 3] << 8) // 10', '            score += (self.rows15[15 * player + 2]) // 10'),
    ('        index = min(0x100, wish * score // 16)', '        index = min(0xFF, wish * score // 16)'),
    ('        index = min(0x100, wish * score // 16)', '        index = min(0x100, wish * score // 15)'),
    ('        return self.w(0x9828 + 2 * index) * 1000 & 0xFFFFFFFF', '        return self.w(0x9828 + 2 * index) * 999 & 0xFFFFFFFF'),
    ('        club = self.b(0xDCB9 + self.rec[4])', '        club = self.b(0xDCB9 + self.rec[3])'),
    ('        if self.rows15[15 * player + 0xD] == 0:', '        if self.rows15[15 * player + 0xD] != 0:'),
    ('        bid = self.price0(player)\n        self.mem[0x9A2A] = 0', '        bid = price\n        self.mem[0x9A2A] = 0'),
    ('        self.mem[0x9A2A] = 0\n', '        self.mem[0x9A2A] = 1\n'),
    ('self.mem[0xDD64], self.mem[0xDD65] = 0x70, 0', 'self.mem[0xDD64], self.mem[0xDD65] = 0x71, 0'),
    ('        for text in (0x145E, 0x1862, 0x1746):', '        for text in (0x145E, 0x1746, 0x1862):'),
    ("        self.stub('101E', bid >> 16, bid & 0xFFFF, 0xC, 0x4C)", "        self.stub('101E', bid & 0xFFFF, bid >> 16, 0xC, 0x4C)"),
    ("        self.stub('101E', bid >> 16, bid & 0xFFFF, 0xC, 0x4C)", "        self.stub('101E', bid >> 16, bid & 0xFFFF, 0xC, 0x4D)"),
    ('        low = self.b(0x1284 + (r8(7) == 0))', '        low = self.b(0x1284 + (r8(7) != 0))'),
    ('        wish = min(0x10, max(0x10 - (r8(1) - low), 0))', '        wish = min(0x10, max(0x11 - (r8(1) - low), 0))'),
    ('        wish = min(0x10, max(0x10 - (r8(1) - low), 0))', '        wish = min(0x11, max(0x10 - (r8(1) - low), 0))'),
    ('        wish = min(0x10, max(0x10 - (r8(1) - low), 0))', '        wish = max(0x10 - (r8(1) - low), 0)'),
    ('        row = 62 * r8(0)', '        row = 62 * r8(1)'),
    ('        score = max(r8(4) + self.signed(', '        score = max(r8(2) + self.signed('),
    ('        if r8(7) != 0 and r8(1) <= r8(2) + 2:', '        if r8(7) != 0 and r8(1) < r8(2) + 2:'),
    ('        if r8(7) != 0 and r8(1) <= r8(2) + 2:', '        if r8(7) == 0 and r8(1) <= r8(2) + 2:'),
    ('        if r8(7) != 0 and r8(1) <= r8(2) + 2:', '        if r8(7) != 0 and r8(1) <= r8(2) + 3:'),
    ('        gap = self.signed(original - 0x50 & 0xFFFF, 16) - self.signed(mine, 16)', '        gap = self.signed(original - 0x4F & 0xFFFF, 16) - self.signed(mine, 16)'),
    ('        gap = self.signed(original - 0x50 & 0xFFFF, 16) - self.signed(mine, 16)', '        gap = self.signed(original - 0x50 & 0xFFFF, 16) - mine'),
    ('self.draw(min(0xFF, original + max(gap, 0)))', 'self.draw(min(0xFE, original + max(gap, 0)))'),
    ('self.draw(min(0xFF, original + max(gap, 0)))', 'self.draw(min(0xFF, original + max(gap, 1)))'),
    ('self.draw(min(0xFF, original + max(gap, 0)))', 'self.draw(min(0xFF, original + gap))'),
    ('        return min(max(level - second + first, 4), 0xFF)', '        return min(max(level - first + second, 4), 0xFF)'),
    ('            price = price * 4 // 3 ', '            price = price * 4 // 4 '),
    ('            price = price * 4 // 3 ', '            price = price * 3 // 3 '),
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
