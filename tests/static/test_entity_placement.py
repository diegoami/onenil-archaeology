"""T357 (F352): the match engine's entity placement `0AB9:6E28`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t357_check", ROOT / "runs/T357/check.py")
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
    ('NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x10', 'NEW, OLD, KIND, OWNER, MARK = 1, 2, 4, 7, 0x10'),
    ('NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x10', 'NEW, OLD, KIND, OWNER, MARK = 0, 3, 4, 7, 0x10'),
    ('NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x10', 'NEW, OLD, KIND, OWNER, MARK = 0, 2, 5, 7, 0x10'),
    ('NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x10', 'NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 8, 0x10'),
    ('NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x10', 'NEW, OLD, KIND, OWNER, MARK = 0, 2, 4, 7, 0x11'),
    ('CURRENT = 0xD2E', 'CURRENT = 0xD2F'),
    ('SIDE = 0xD09F', 'SIDE = 0xD0A0'),
    ('CELLS, ROW, SHIFT = 0x90E, 0xA0, 2', 'CELLS, ROW, SHIFT = 0x90F, 0xA0, 2'),
    ('CELLS, ROW, SHIFT = 0x90E, 0xA0, 2', 'CELLS, ROW, SHIFT = 0x90E, 0x9F, 2'),
    ('CELLS, ROW, SHIFT = 0x90E, 0xA0, 2', 'CELLS, ROW, SHIFT = 0x90E, 0xA0, 1'),
    ('PLACED = 0xCF46', 'PLACED = 0xCF45'),
    ('STEP = 0xCF47', 'STEP = 0xCF48'),
    ('STEP_BACK, STEP_UP = (0x26, 0x24), (0xDA, 0xDC)', 'STEP_BACK, STEP_UP = (0x27, 0x24), (0xDA, 0xDC)'),
    ('STEP_BACK, STEP_UP = (0x26, 0x24), (0xDA, 0xDC)', 'STEP_BACK, STEP_UP = (0x26, 0x25), (0xDA, 0xDC)'),
    ('STEP_BACK, STEP_UP = (0x26, 0x24), (0xDA, 0xDC)', 'STEP_BACK, STEP_UP = (0x26, 0x24), (0xDB, 0xDC)'),
    ('STEP_BACK, STEP_UP = (0x26, 0x24), (0xDA, 0xDC)', 'STEP_BACK, STEP_UP = (0x26, 0x24), (0xDA, 0xDD)'),
    ("    ask('02D7', DS_SEG, REC)\n", "    ask('02D7', DS_SEG, REC + 1)\n"),
    ("    if u16(ds, REC + OLD) != u16(ds, CURRENT) and u16(ds, REC + OLD) != u16(ds, REC + NEW):", "    if u16(ds, REC + OLD) != u16(ds, CURRENT) or u16(ds, REC + OLD) != u16(ds, REC + NEW):"),
    ("        put16(map_a, at, u16(map_b, at))", "        put16(map_a, at, u16(map_a, at))"),
    ("    put16(ds, REC + OLD, u16(ds, REC + NEW))", "    put16(ds, REC + OLD, u16(ds, REC + OLD))"),
    ("    if u16(ds, REC + NEW) != u16(ds, CURRENT):", "    if u16(ds, REC + NEW) == u16(ds, CURRENT):"),
    ("        mine = 1 if ds[REC + KIND] == 1 and ds[SIDE] == ds[REC + OWNER] else 0", "        mine = 1 if ds[REC + KIND] == 1 or ds[SIDE] == ds[REC + OWNER] else 0"),
    ("        mine = 1 if ds[REC + KIND] == 1 and ds[SIDE] == ds[REC + OWNER] else 0", "        mine = 1 if ds[REC + KIND] == 2 and ds[SIDE] == ds[REC + OWNER] else 0"),
    ("    if ask('1F0C', DS_SEG, REC) & 0xFF:", "    if ask('1F0C', DS_SEG, REC):"),
    ("        if ask('0000', ds[REC + OWNER]) & 0xFF:", "        if ask('0000', ds[REC + OWNER]):"),
    ("            if step in (1, 2, 5):", "            if step in (1, 2):"),
    ("            elif step == 3:", "            elif step == 4:"),
    ("                ds[STEP] = (ds[STEP] - 1) & 0xFF", "                ds[STEP] = (ds[STEP] + 1) & 0xFF"),
    ("    ask('0A16', DS_SEG, PLACED, ds[PLACED], ds[STEP])", "    ask('0A16', DS_SEG, PLACED, ds[STEP], ds[PLACED])"),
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
