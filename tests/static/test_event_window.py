"""T353 (F348): the match engine's event-window routine `0AB9:6305`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t353_check", ROOT / "runs/T353/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    cases = []
    for seed, count in check.FUZZ:
        rng = random.Random(seed)
        cases += [check.random_case(rng) for _ in range(count)]
    return cases + [named[1:] for named in check.NAMED] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    mod.__file__ = str(check.HERE / 'model.py')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the tables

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
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_03.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_03.asm']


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
    ('RECORDS, RECORD = 0xCCEF, 0x19', 'RECORDS, RECORD = 0xCCF0, 0x19'),
    ('RECORDS, RECORD = 0xCCEF, 0x19', 'RECORDS, RECORD = 0xCCEF, 0x18'),
    ('SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x14, 8', 'SHOWN, STATE, DELAY, STAMP = 1, 0x13, 0x14, 8'),
    ('SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x14, 8', 'SHOWN, STATE, DELAY, STAMP = 0, 0x12, 0x14, 8'),
    ('SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x14, 8', 'SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x15, 8'),
    ('SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x14, 8', 'SHOWN, STATE, DELAY, STAMP = 0, 0x13, 0x14, 9'),
    ('CURRENT, CLOCK = 0xD2E, 0xD30', 'CURRENT, CLOCK = 0xD2F, 0xD30'),
    ('CURRENT, CLOCK = 0xD2E, 0xD30', 'CURRENT, CLOCK = 0xD2E, 0xD31'),
    ('BUSY = 0xCF53', 'BUSY = 0xCF54'),
    ('HOLD, KEYS, FROZEN = 0xD0B8, 0xD0BA, 0xD074', 'HOLD, KEYS, FROZEN = 0xD0B9, 0xD0BA, 0xD074'),
    ('HOLD, KEYS, FROZEN = 0xD0B8, 0xD0BA, 0xD074', 'HOLD, KEYS, FROZEN = 0xD0B8, 0xD0BB, 0xD074'),
    ('HOLD, KEYS, FROZEN = 0xD0B8, 0xD0BA, 0xD074', 'HOLD, KEYS, FROZEN = 0xD0B8, 0xD0BA, 0xD075'),
    ('ACTIVE = 0xC', 'ACTIVE = 0xD'),
    ('SCREEN = 0x16', 'SCREEN = 0x15'),
    ('TABLE2_BYTE = 2', 'TABLE2_BYTE = 1'),
    ("    if u16(ds, rec + SHOWN) == u16(ds, CURRENT):", "    if u16(ds, rec + SHOWN) != u16(ds, CURRENT):"),
    ("    ds[BUSY] = 1", "    ds[BUSY] = 0"),
    ("    put16(ds, rec + DELAY, 0)", "    put16(ds, rec + DELAY, 1)"),
    ("    put16(ds, rec + STAMP, u16(ds, CLOCK))", "    put16(ds, rec + STAMP, u16(ds, CURRENT))"),
    ("    ds[HOLD] = ds[KEYS] = 0", "    ds[HOLD] = 0"),
    ("    ds[HOLD] = ds[KEYS] = 0", "    ds[KEYS] = 0"),
    ("    if ds[FROZEN] == 0:\n        while True:", "    if ds[FROZEN] != 0:\n        while True:"),
    ("                ask('00D6', table2[TABLE2_BYTE])", "                ask('00D6', table2[TABLE2_BYTE] & 0x7F)"),
    ("                if ask('0C58') & 0xFF:", "                if ask('0C58'):"),
    ("            if ask('1F99', DS_SEG, rec, ds[(rec + STATE) & 0xFFFF], ds[HOLD], ds[KEYS]) & 0xFF:", "            if ask('1F99', DS_SEG, rec, ds[(rec + STATE) & 0xFFFF], ds[HOLD], ds[KEYS]):"),
    ("    ds[KEYS], ds[HOLD] = keys, hold", "    ds[KEYS], ds[HOLD] = hold, keys"),
    ("    put16(ds, rec + SHOWN, u16(ds, CURRENT))", "    put16(ds, rec + SHOWN, u16(ds, CLOCK))"),
    ("    ds[(rec + STATE) & 0xFFFF] = 0", "    ds[(rec + STATE) & 0xFFFF] = ACTIVE"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['balanced'] = not record['cases'][0]['balanced']
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
