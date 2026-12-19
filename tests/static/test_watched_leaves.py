"""T329 (F324): the watched engine's leaves `0AB9:ABD9`, `DB68`, `1998:02DF`, `0B76`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t329_check", ROOT / "runs/T329/check.py")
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
    ("NOTICE = ('cs', 0xABB6)", "NOTICE = ('cs', 0xABB5)"),
    ('KEY = 0xDE88', 'KEY = 0xDE89'),
    ('SHOWN = 0xD91', 'SHOWN = 0xD92'),
    ('BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CC', 'BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD075, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CC'),
    ('BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CC', 'BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AF, 0xD0B9, 0xD0B8, 0xD1CC'),
    ('BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CC', 'BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B8, 0xD0B9, 0xD1CC'),
    ('BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CC', 'BUSY, SWITCH, LOCK, HOLD, SHOWING = 0xD074, 0xD0AE, 0xD0B9, 0xD0B8, 0xD1CD'),
    ('FLAG = 0xD075', 'FLAG = 0xD076'),
    ('PROMPT = (0xE, SEG, 0xDB5F, 0x19, 0x1E, DS_SEG, 0xDD58)', 'PROMPT = (0xE, SEG, 0xDB5F, 0x19, 0x1D, DS_SEG, 0xDD58)'),
    ('LOW, HIGH = 0xD0C4, 0xD0C5', 'LOW, HIGH = 0xD0C5, 0xD0C4'),
    ('WIDTH = 0x70', 'WIDTH = 0x71'),
    ('COLUMNS, LINE = (2, 4), 0x13', 'COLUMNS, LINE = (4, 2), 0x13'),
    ('COLUMNS, LINE = (2, 4), 0x13', 'COLUMNS, LINE = (2, 4), 0x14'),
    ('SHIFT, TABLE = 0xD6DD, 0xD58', 'SHIFT, TABLE = 0xD6DD, 0xD59'),
    ('EXTRA = 0xB', 'EXTRA = 0xC'),
    ('            row = (who << 3) & 0xFFFF', '            row = (who << 2) & 0xFFFF'),
    ("1 if rows[row + 7] == 0 else 0", "1 if rows[row + 7] != 0 else 0"),
    ("1 if rows[row + 7] == 0 else 0", "1 if rows[row + 6] == 0 else 0"),
    ("            if not ask('0098', NOTICE, 1 if rows[row + 7] == 0 else 0) & 0xFF:", "            if not ask('0098', NOTICE, 1 if rows[row + 7] == 0 else 0):"),
    ('                ds[KEY] = 6 if flag & 0xFF else 5', '                ds[KEY] = 5 if flag & 0xFF else 6'),
    ('                ds[KEY] = 6 if flag & 0xFF else 5', '                ds[KEY] = 6 if flag else 5'),
    ("                rows[row + 6] = (rows[row + 6] - 1) & 0xFF\n", "                rows[row + 6] = (rows[row + 6] - 2) & 0xFF\n"),
    ('                ds[KEY] = 0\n', '                ds[KEY] = 5\n'),
    ('                if ds[SHOWN]:', '                if not ds[SHOWN]:'),
    ('        if not (ds[BUSY] or (ds[SWITCH] | ds[SWITCH + 1]) == 0 or ds[LOCK]):', '        if not (ds[BUSY] or (ds[SWITCH] | ds[SWITCH + 1]) == 0):'),
    ('        if not (ds[BUSY] or (ds[SWITCH] | ds[SWITCH + 1]) == 0 or ds[LOCK]):', '        if not (ds[BUSY] or ds[SWITCH] == 0 or ds[LOCK]):'),
    ('        if not (ds[BUSY] or (ds[SWITCH] | ds[SWITCH + 1]) == 0 or ds[LOCK]):', '        if not (ds[BUSY] or (ds[SWITCH] | ds[SWITCH + 1]) == 0 or not ds[LOCK]):'),
    ('                ds[BUSY], ds[FLAG], ds[SHOWING] = 1, 1, 0', '                ds[BUSY], ds[FLAG], ds[SHOWING] = 1, 0, 0'),
    ('                ds[BUSY], ds[FLAG], ds[SHOWING] = 1, 1, 0', '                ds[BUSY], ds[FLAG], ds[SHOWING] = 1, 1, 1'),
    ("                ask('045C', 0, 1)", "                ask('045C', 1, 0)"),
    ('                if not ds[SHOWING]:', '                if ds[SHOWING]:'),
    ('                ds[SHOWING] = 1', '                ds[SHOWING] = 2'),
    ('        for column, source in zip(COLUMNS, (HIGH, LOW)):', '        for column, source in zip(COLUMNS, (LOW, HIGH)):'),
    ("            ask('030C', column, LINE, 'rec')", "            ask('030C', LINE, column, 'rec')"),
    ('        value = (ds[(TABLE + s8(ds[SHIFT])) & 0xFFFF] + EXTRA + ds[SHIFT]) & 0xFFFF', '        value = (ds[(TABLE + ds[SHIFT]) & 0xFFFF] + EXTRA + ds[SHIFT]) & 0xFFFF'),
    ('        value = (ds[(TABLE + s8(ds[SHIFT])) & 0xFFFF] + EXTRA + ds[SHIFT]) & 0xFFFF', '        value = (ds[(TABLE + s8(ds[SHIFT])) & 0xFFFF] + EXTRA + ds[SHIFT]) & 0xFF'),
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
