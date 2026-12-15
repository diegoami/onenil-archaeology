"""T258 (F253): the Insert key, `1B55:3108`, `232A:0EC4`, `24BC:048C`, `042B`: the listing, the rule against the routine's machine code, the record."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t258_check", ROOT / "runs/T258/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())
SMALL = [(v, 0xD, h) for h in (0, 1, 0xFF) for v in (0, 1, 2, 3, 4, 5, 6, 100, 255)]


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing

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
    assert check.listing_problems(pins={('1B55', '9999'): ('seg_1B55_05.asm', '0', 1)}, cited=[]) == ['1B55:9999 is not in seg_1B55_05.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []
    assert check.listing_problems(pins={}, cited=[site]) == []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code_for_every_view():
    assert check.comparison_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_a_wrong_claim_is_found():
    assert check.claim_problems(claims=[('x', 3, 0, 4)]) != []
    assert check.claim_problems(claims=[('x', 2, 1, 3)]) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("KEY_AFTER = 6", "KEY_AFTER = 5"),
    ("if high != 0:", "if high == 0:"),
    ("return view   ", "return 0   "),
    ("stepped = view + 1", "stepped = view + 2"),
    ("stepped = view + 1", "stepped = view"),
    ("stepped if stepped <= 3", "stepped if stepped < 3"),
    ("stepped if stepped <= 3", "stepped if stepped <= 4"),
    ("stepped - 3 + 1 - 1", "stepped - 3 + 1"),
    ("stepped - 3 + 1 - 1", "stepped - 3 + 1 - 2"),
    ("stepped - 3 + 1 - 1", "stepped - 4 + 1 - 1"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


def test_the_model_steps_the_view_with_the_game_key_word():
    assert [check.MODEL.insert_view(v, 0) for v in (1, 2, 3)] == [2, 3, 1]


def test_the_starting_key_byte_does_not_matter():
    results = {tuple(sorted(check.machine(v, k, 0).items())) for v in (1, 3) for k in check.KEYS}
    assert len(results) == 2


def test_the_stack_is_balanced_and_nothing_else_is_asked():
    r = check.machine(1)
    assert r == {'view': 2, 'key': 6, 'key_high': 0, 'sp': 0xFFF0}


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['view_after'] = 9
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the claims differ in number']


def test_the_record_holds_the_cycle():
    after = {c['view_before']: c['view_after'] for c in RECORD['cases'] if c['key_high_byte'] == 0}
    assert [after[1], after[2], after[3]] == [2, 3, 1]


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T258 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
