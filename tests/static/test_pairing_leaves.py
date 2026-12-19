"""T319 (F314): the leaves `1B55:678A`, `06E8:08A3`, `1B55:3C82`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t319_check", ROOT / "runs/T319/check.py")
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


def test_the_tables_hold():
    assert check.table_problems() == []


def test_no_table_is_pinned():
    assert check.table_problems() == []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_a_changed_table_is_found():
    assert check.table_problems(raw=bytes(39)) != []
    assert check.table_problems(model=mutated_model("SWAP_TABLES = (0x1139, 0x114B)", "SWAP_TABLES = (0x114B, 0x1139)")) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('SLOTS = 0xD4FB', 'SLOTS = 0xD4FC'),
    ('BLOCKS = 0xD7D5', 'BLOCKS = 0xD7D6'),
    ('BLOCK = 8', 'BLOCK = 7'),
    ('ROW8, ROW15 = 8, 15', 'ROW8, ROW15 = 8, 14'),
    ('ROW8, ROW15 = 8, 15', 'ROW8, ROW15 = 7, 15'),
    ('SWAP_TABLES = (0x1139, 0x114B)', 'SWAP_TABLES = (0x1139, 0x114C)'),
    ('CHOICES = 3', 'CHOICES = 4'),
    ('SWAPS = 6', 'SWAPS = 5'),
    ('PAIRS_PER_STEP = 2', 'PAIRS_PER_STEP = 1'),
    ('for _ in range(n // 2):', 'for _ in range((n + 1) // 2):'),
    ('swap(SLOTS + pick, SLOTS + n, 1)', 'swap(SLOTS + pick, SLOTS + n - 1, 1)'),
    ('pick = ask(\'0D01\', n)', 'pick = ask(\'0D01\', n - 1)'),
    ('ds[(SLOTS + n + 2) & 0xFFFF], ds[(SLOTS + n + 1) & 0xFFFF]', 'ds[(SLOTS + n + 1) & 0xFFFF], ds[(SLOTS + n + 2) & 0xFFFF]'),
    ('(\'3B99\', a & 0xFF, b & 0xFF, c & 0xFF,', '(\'3B99\', b & 0xFF, a & 0xFF, c & 0xFF,'),
    ('rows[who * ROW8 + i] = 0', 'rows[who * ROW8 + i] = 1'),
    ('rows15[who * ROW15 + i] = 0', 'rows15[who * ROW15 + i] = 1'),
    ('rows15[who * ROW15 + i] = 0', 'rows15[who * ROW8 + i] = 0'),
    ('swap(BLOCKS + ds[SWAP_TABLES[0] + 6 * which + i], BLOCKS + ds[SWAP_TABLES[1] + 6 * which + i], BLOCK)', 'swap(BLOCKS + ds[SWAP_TABLES[0] + 6 * which + i], BLOCKS + ds[SWAP_TABLES[1] + 6 * which + i - 1], BLOCK)'),
    ('SWAP_TABLES[0] + 6 * which + i', 'SWAP_TABLES[0] + 5 * which + i'),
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
