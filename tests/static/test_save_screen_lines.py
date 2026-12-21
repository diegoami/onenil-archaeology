"""T394 (F389): `0AB9:ADD0`, `1B55:0258` and `1B55:02A9`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t394_check", ROOT / "runs/T394/check.py")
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
    ("for line, who, column in (('030C', a, 0x1D), ('041B', b, 0x26)):", "for line, who, column in (('030C', a, 0x1E), ('041B', b, 0x26)):"),
    ("for line, who, column in (('030C', a, 0x1D), ('041B', b, 0x26)):", "for line, who, column in (('030C', a, 0x1D), ('041B', b, 0x27)):"),
    ("for line, who, column in (('030C', a, 0x1D), ('041B', b, 0x26)):", "for line, who, column in (('030C', b, 0x1D), ('041B', a, 0x26)):"),
    ('        top = self.w(0xDD58) + 0xF00', '        top = self.w(0xDD58) + 0xF0'),
    ("        self.stub('01C2', self.w(0xDD5A), top, SS, local, 0xA0)", "        self.stub('01C2', top, self.w(0xDD5A), SS, local, 0xA0)"),
    ("        self.stub('052F', DS, 0x2EB8, DS, 0xDD5C)", "        self.stub('052F', DS, 0x2EB9, DS, 0xDD5C)"),
    ("            answer = self.stub('724A', who, self.rows8[8 * who + 6])", "            answer = self.stub('724A', who, self.rows8[8 * who + 5])"),
    ("            self.stub('44DC', who)", "            self.stub('44DC', answer)"),
    ("        self.stub('01C2', self.w(0xDD5E), self.w(0xDD5C) + 0xF00, self.w(0xDD5A), top, 0xA0)", "        self.stub('01C2', self.w(0xDD5E), self.w(0xDD5C) + 0xF00, self.w(0xDD5A), top, 0xA1)"),
    ("        self.stub('19A6', 2)", "        self.stub('19A6', 3)"),
    ("        if self.stub('0C58') & 0xFF != 0:", "        if self.stub('0C58') != 0:"),
    ("        self.stub('01C2', SS, local, self.w(0xDD5A), top, 0xA0)", "        self.stub('01C2', SS, local, top, self.w(0xDD5A), 0xA0)"),
    ('        count = self.counter() + 1', '        count = self.counter()'),
    ("        answer = self.stub('0BFE', CS_1B55, 0x256, SS, pointer - 0x24)", "        answer = self.stub('0BFE', CS_1B55, 0x257, SS, pointer - 0x24)"),
    ("        self.stub('0B91', SS, pointer - 0x24, 1, answer - 1)", "        self.stub('0B91', SS, pointer - 0x24, 1, answer)"),
    ('pointer + 13 * count - 0x257, 0xC)', 'pointer + 12 * count - 0x257, 0xC)'),
    ('pointer + 13 * count - 0x257, 0xC)', 'pointer + 13 * count - 0x257, 0xD)'),
    ('        length = min(self.words[offset], 0xC)', '        length = min(self.words[offset], 0xD)'),
    ('        length = min(self.words[offset], 0xC)', '        length = self.words[offset]'),
    ("        self.stub('26B8:0000', SS, 0xFFD8, 0x20, SS, pointer - 0x42)", "        self.stub('26B8:0000', SS, 0xFFD8, 0x21, SS, pointer - 0x42)"),
    ('self.counter() < 0x28:', 'self.counter() <= 0x28:'),
    ('        while self.w(0xF924) == 0 and', '        while self.w(0xF924) != 0 and'),
    ('            self.r0258(pointer, 0xFED2)', '            self.r0258(pointer, 0xFEEA)'),
    ("            self.stub('26B8:003E', SS, pointer - 0x42)", "            self.stub('26B8:003E', SS, pointer - 0x41)"),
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
