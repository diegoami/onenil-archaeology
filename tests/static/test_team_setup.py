"""T333 (F328): the match engine's per-team set-up loop `0AB9:1539`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t333_check", ROOT / "runs/T333/check.py")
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
    ('HUMAN_TEST = 0xD18', 'HUMAN_TEST = 0xD19'),
    ('PICKS = 0xCF5E', 'PICKS = 0xCF5F'),
    ('SKILLS = 0x9F6', 'SKILLS = 0x9F7'),
    ('FIRST = 0xD56', 'FIRST = 0xD57'),
    ('RECORDS, RECORD, BONUS_AT = 0xCCEF, 0x19, 0x12', 'RECORDS, RECORD, BONUS_AT = 0xCCF0, 0x19, 0x12'),
    ('RECORDS, RECORD, BONUS_AT = 0xCCEF, 0x19, 0x12', 'RECORDS, RECORD, BONUS_AT = 0xCCEF, 0x18, 0x12'),
    ('RECORDS, RECORD, BONUS_AT = 0xCCEF, 0x19, 0x12', 'RECORDS, RECORD, BONUS_AT = 0xCCEF, 0x19, 0x13'),
    ('TEAMS, COUNT = 2, 11', 'TEAMS, COUNT = 1, 11'),
    ('TEAMS, COUNT = 2, 11', 'TEAMS, COUNT = 2, 10'),
    ('SKILL_FIRST, SKILL_LAST = 2, 5', 'SKILL_FIRST, SKILL_LAST = 1, 5'),
    ('SKILL_FIRST, SKILL_LAST = 2, 5', 'SKILL_FIRST, SKILL_LAST = 2, 4'),
    ('LIMIT = 0xB', 'LIMIT = 0xA'),
    ('LIMIT = 0xB', 'LIMIT = 0xC'),
    ("        human = ask('0E7A', word(ds, CLUBS + 2 * t)) & 0xFF", "        human = ask('0E7A', word(ds, CLUBS + 2 * t))"),
    ("        if human and ds[HUMAN_TEST]:", "        if human or ds[HUMAN_TEST]:"),
    ("            again = bool(ask('4F89', word(ds, pick)) & 0xFF)", "            again = bool(ask('4F89', word(ds, pick)))"),
    ("                again = ask('577F', t, 1) > LIMIT", "                again = ask('577F', t, 1) >= LIMIT"),
    ("                value = ask('B6BD', t, 1) & 0xFFFF", "                value = ask('B6BD', t, 1) & 0xFF"),
    ("            if not human:", "            if human:"),
    ("                value = ask('13B8', t) & 0xFFFF", "                value = ask('13B8', t) & 0xFF"),
    ("                ask('1455', t, ds[SKILLS + k], k)", "                ask('1455', t, ds[SKILLS + k], k + 1)"),
    ("            record = (RECORDS + RECORD * (ds[FIRST + t] + k)) & 0xFFFF", "            record = (RECORDS + RECORD * (ds[FIRST + t] + k - 1)) & 0xFFFF"),
    ("(ask('4EBF', word(ds, pick)) << 1)", "(ask('4EBF', word(ds, pick)))"),
    ("(ask('4EBF', word(ds, pick)) << 1)) & 0xFF", "(ask('4EBF', word(ds, pick)) << 1)) & 0xFFFF"),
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
