"""T349 (F344): the match engine's per-side substitution pass `0AB9:6B2F`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t349_check", ROOT / "runs/T349/check.py")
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
    ('SIDES = 2', 'SIDES = 1'),
    ('CLUBS = 0xD6E4', 'CLUBS = 0xD6E5'),
    ('FIRST = 0xD56', 'FIRST = 0xD57'),
    ('RECORD, RECORDS, OWNER = 0x19, 0xCCEF, 0xE', 'RECORD, RECORDS, OWNER = 0x18, 0xCCEF, 0xE'),
    ('RECORD, RECORDS, OWNER = 0x19, 0xCCEF, 0xE', 'RECORD, RECORDS, OWNER = 0x19, 0xCCF0, 0xE'),
    ('RECORD, RECORDS, OWNER = 0x19, 0xCCEF, 0xE', 'RECORD, RECORDS, OWNER = 0x19, 0xCCEF, 0xF'),
    ('PLAYER = 0xCCFD', 'PLAYER = 0xCCFE'),
    ('ROW15, STATUS, FORM = 15, 0xB, 8', 'ROW15, STATUS, FORM = 15, 0xA, 8'),
    ('ROW15, STATUS, FORM = 15, 0xB, 8', 'ROW15, STATUS, FORM = 15, 0xB, 7'),
    ('STATUS_BIT = 6', 'STATUS_BIT = 5'),
    ('TEAM = 0x3E', 'TEAM = 0x3D'),
    ('COUNT, FATIGUE = 0xD0AE, 0xD0B4', 'COUNT, FATIGUE = 0xD0AE, 0xD0B5'),
    ('LOW_COUNT, HIGH_COUNT, BOUND = 1, 0x23, 0x5A', 'LOW_COUNT, HIGH_COUNT, BOUND = 2, 0x23, 0x5A'),
    ('LOW_COUNT, HIGH_COUNT, BOUND = 1, 0x23, 0x5A', 'LOW_COUNT, HIGH_COUNT, BOUND = 1, 0x24, 0x5A'),
    ('LOW_COUNT, HIGH_COUNT, BOUND = 1, 0x23, 0x5A', 'LOW_COUNT, HIGH_COUNT, BOUND = 1, 0x23, 0x5B'),
    ('TIRED = 0xD146', 'TIRED = 0xD147'),
    ('PAIR = 0x28', 'PAIR = 0x27'),
    ('HUMAN_SIDE = 0xD6E0', 'HUMAN_SIDE = 0xD6E1'),
    ('OPEN, BUSY, KEY = 0xD6E2, 0xD0BA, 0xDE8A', 'OPEN, BUSY, KEY = 0xD6E3, 0xD0BA, 0xDE8A'),
    ('OPEN, BUSY, KEY = 0xD6E2, 0xD0BA, 0xDE8A', 'OPEN, BUSY, KEY = 0xD6E2, 0xD0BB, 0xDE8A'),
    ('OPEN, BUSY, KEY = 0xD6E2, 0xD0BA, 0xDE8A', 'OPEN, BUSY, KEY = 0xD6E2, 0xD0BA, 0xDE8B'),
    ('PLACES = 0xB', 'PLACES = 0xA'),
    ("        if ask('0E7A', u16(ds, CLUBS + 2 * side)) & 0xFF:", "        if ask('0E7A', u16(ds, CLUBS + 2 * side)):"),
    ("            answer = ask('4F89', player) & 0xFF", "            answer = ask('4F89', player)"),
    ("                if answer == 0:", "                if answer != 0:"),
    ("                    if (u16(ds, COUNT) + u16(ds, FATIGUE)) & 0xFFFF == 0:", "                    if u16(ds, COUNT) == 0:"),
    ("                    if ask('4759', side) & 0xFFFF == 0:\n                        continue\n                if", "                    if ask('4759', side) & 0xFF == 0:\n                        continue\n                if"),
    ("                ds[KEY] = ask('6A7A', answer, side, ds[BUSY]) & 0xFF", "                ds[KEY] = ask('6A7A', side, answer, ds[BUSY]) & 0xFF"),
    ("                if not (ds[KEY] == 1 and answer == 0):", "                if not (ds[KEY] == 1 or answer == 0):"),
    ("                ds[BUSY] = 0", "                pass"),
    ("        if ask('4759', side) & 0xFFFF == 0:\n            continue\n        for place", "        if ask('4759', side) & 0xFFFF != 0:\n            continue\n        for place"),
    ("            if not (rows15[row + STATUS] >> (STATUS_BIT - 1)) & 1:", "            if (rows15[row + STATUS] >> (STATUS_BIT - 1)) & 1:"),
    ("                if 0 < rows15[row + FORM] < 0x80 and", "                if 0 <= rows15[row + FORM] < 0x80 and"),
    ("                    if tired >= 0x8000 or tired < bound:", "                    if tired < bound:"),
    ("                    if tired >= 0x8000 or tired < bound:", "                    if tired >= 0x8000 or tired <= bound:"),
    ("                        if ds[HUMAN_SIDE + side] == 0:\n                            break", "                        if ds[HUMAN_SIDE + side] != 0:\n                            break"),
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
