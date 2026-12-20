"""T345 (F340): four leaves of the match engine's lineup and condition code `0AB9:6489`, `6549`, `67D0`, `6A7A`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t345_check", ROOT / "runs/T345/check.py")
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
    ('CLUBS = 0xD6E4', 'CLUBS = 0xD6E5'),
    ('COUNTS = 0xD0DA', 'COUNTS = 0xD0DB'),
    ('TEAM = 0x3E', 'TEAM = 0x3D'),
    ('NEED, SHORT = 0xB, 3', 'NEED, SHORT = 0xA, 3'),
    ('NEED, SHORT = 0xB, 3', 'NEED, SHORT = 0xB, 4'),
    ('PLAYERS = 0x14', 'PLAYERS = 0x13'),
    ('ROW15, STATUS = 15, 0xB', 'ROW15, STATUS = 15, 0xA'),
    ('ROW15, STATUS = 15, 0xB', 'ROW15, STATUS = 14, 0xB'),
    ('SET_BIT, CLEAR_BIT = 6, 5', 'SET_BIT, CLEAR_BIT = 5, 5'),
    ('SET_BIT, CLEAR_BIT = 6, 5', 'SET_BIT, CLEAR_BIT = 6, 6'),
    ('FORM, FORM_OWNER = 6, 0xE', 'FORM, FORM_OWNER = 7, 0xE'),
    ('FORM, FORM_OWNER = 6, 0xE', 'FORM, FORM_OWNER = 6, 0xF'),
    ('FORM_MIN, FORM_MAX, FORM_CAP = 1, 0xFF, 0x20', 'FORM_MIN, FORM_MAX, FORM_CAP = 0, 0xFF, 0x20'),
    ('FORM_MIN, FORM_MAX, FORM_CAP = 1, 0xFF, 0x20', 'FORM_MIN, FORM_MAX, FORM_CAP = 1, 0xFE, 0x20'),
    ('FORM_MIN, FORM_MAX, FORM_CAP = 1, 0xFF, 0x20', 'FORM_MIN, FORM_MAX, FORM_CAP = 1, 0xFF, 0x21'),
    ('CAPS, CAP_SIDE = 0xD197, 0x14', 'CAPS, CAP_SIDE = 0xD198, 0x14'),
    ('CAPS, CAP_SIDE = 0xD197, 0x14', 'CAPS, CAP_SIDE = 0xD197, 0x13'),
    ('WINDOW, WINDOW_SIZE = 0xF00, 0xA0', 'WINDOW, WINDOW_SIZE = 0xF01, 0xA0'),
    ('WINDOW, WINDOW_SIZE = 0xF00, 0xA0', 'WINDOW, WINDOW_SIZE = 0xF00, 0x9F'),
    ('MESSAGES = (0x2E06, 0x2E3C)', 'MESSAGES = (0x2E3C, 0x2E06)'),
    ('DELAYS = 0xB14', 'DELAYS = 0xB15'),
    ('KEY = 0xDE8A', 'KEY = 0xDE8B'),
    ("        if ask('0E7A', club) & 0xFF:", "        if ask('0E7A', club):"),
    ("            value = 1 if total < SHORT else 0", "            value = 1 if total <= SHORT else 0"),
    ("            value = 1 if usable > NEED and total < SHORT else 0", "            value = 1 if usable >= NEED and total < SHORT else 0"),
    ("            value = 1 if usable > NEED and total < SHORT else 0", "            value = 1 if usable > NEED or total < SHORT else 0"),
    ("                if not ask('4F89', u16(teams, club * TEAM - TEAM + 2 * k - 2)) & 0xFF:", "                if ask('4F89', u16(teams, club * TEAM - TEAM + 2 * k - 2)) & 0xFF:"),
    ("        rows15[at] &= ~(1 << (CLEAR_BIT - 1)) & 0xFF", "        rows15[at] &= ~(1 << CLEAR_BIT) & 0xFF"),
    ("        ds[counter] = (ds[counter] + 1) & 0xFF", "        ds[counter] = (ds[counter] + 2) & 0xFF"),
    ("        form = FORM_MIN if total >= 0x8000 else min(max(total, FORM_MIN), FORM_MAX)", "        form = FORM_MIN if total > 0x8000 else min(max(total, FORM_MIN), FORM_MAX)"),
    ("        if flag & 0xFF:\n            who", "        if flag:\n            who"),
    ("            ds[(CAPS + CAP_SIDE * side + who) & 0xFFFF] = min(s8(form), FORM_CAP) & 0xFF", "            ds[(CAPS + CAP_SIDE * side + who) & 0xFFFF] = min(form, FORM_CAP) & 0xFF"),
    ("            side = s8(ask('1CBB', 0x4E00, 0x10) & 0xFF)", "            side = ask('1CBB', 0x4E00, 0x10) & 0xFF"),
    ("        if (flag & 0xFF) == 0:", "        if (flag & 0xFF) != 0:"),
    ("            ask('0EE3', u16(ds, CLUBS + 2 * s8(slot & 0xFF)), 0x19, 1)", "            ask('0EE3', u16(ds, CLUBS + 2 * s8(slot & 0xFF)), 0x19, 2)"),
    ("        if ask('0C58') & 0xFF:", "        if ask('0C58'):"),
    ("        scr_a[WINDOW:WINDOW + WINDOW_SIZE] = saved", "        scr_a[WINDOW:WINDOW + WINDOW_SIZE] = window"),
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
