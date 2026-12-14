"""T257 (F252): the Return key of the fixture list, `1B55:4119` and `40DF`: the listing, the rule against the routine's machine code, the record."""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t257_check", ROOT / "runs/T257/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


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
    assert check.listing_problems(pins={('1B55', '9999'): ('seg_1B55_07.asm', '0', 1)}, cited=[]) == ['1B55:9999 is not in seg_1B55_07.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []
    assert check.listing_problems(pins={}, cited=[site]) == []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_a_wrong_claim_is_found():
    assert check.claim_problems(claims=[('x', dict(week=5, calendar={(10, 6): (1, 20, 0)}), 10, [10])]) != []
    assert check.claim_problems(claims=[('x', dict(week=5, calendar={(10, 6): (1, 20, 0)}), 10, [])]) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("return game_week == 0x3A or", "return game_week == 0x39 or"),
    ("return game_week == 0x3A or", "return game_week > 0x3A or"),
    ("opponent(state, club, game_week) == 0", "opponent(state, club, game_week) != 0"),
    ("return entry[1] if entry else 0", "return entry[0] if entry else 0"),
    ("return entry[1] if entry else 0", "return entry[2] if entry else 0"),
    ("game_week = state['week'] + 1", "game_week = state['week']"),
    ("game_week = state['week'] + 1", "game_week = state['week'] + 2"),
    ("if club in humans or rival in humans:", "if club in humans and rival in humans:"),
    ("if club in humans or rival in humans:", "if club in humans:"),
    ("if club in humans or rival in humans:", "if rival in humans:"),
    ("humans = set(state['humans'])", "humans = set(state['humans'][:1])"),
    ("humans = set(state['humans'])", "humans = set(state['humans'][1:])"),
    ("flags[club] = 1 if flags[club] == 0 else 0", "flags[club] = 1"),
    ("flags[club] = 1 if flags[club] == 0 else 0", "flags[club] = 0 if flags[club] == 1 else 1"),
    ("flags[club] = 1 if flags[club] == 0 else 0", "flags[club] = flags[club]"),
    ("flags[rival] = 1 if flags[rival] == 0 else 0", "flags[rival] = 1"),
    ("flags[rival] = 1 if flags[rival] == 0 else 0", "flags[rival] = 0 if flags[rival] == 1 else 1"),
    ("flags[rival] = 1 if flags[rival] == 0 else 0", "flags[rival] = flags[rival]"),
    ("flags[rival] = 1 if flags[rival] == 0 else 0", "flags[rival] = flags[club]"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new)) != []


def test_the_model_is_pure():
    st, club = check.random_state(__import__('random').Random(4))
    before = copy.deepcopy(st)
    check.MODEL.press_return(st, club)
    assert st == before


def test_the_machine_code_changes_nothing_but_the_flags():
    st = check.state(week=5, calendar={(10, 6): (1, 20, 0)})
    r = check.ORACLE.Fixture().press_return(st, 10)
    assert r['calendar_unchanged'] and r['game'][0] == 5 and [c for c in range(177) if r['flags'][c]] == [10, 20]


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['flags_after'] = [10]
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the claims differ in number']


def test_the_record_holds_the_toggles_and_the_refusals():
    after = {c['claim']: c['flags_after'] for c in RECORD['cases']}
    assert after['a game between two computer clubs: both flags are set'] == [10, 20]
    assert after['a flag set goes out again'] == []
    assert after['the flags are toggled one by one: a club set and its opponent not'] == [20]
    assert after['a club of the first human: nothing'] == after['the opponent of the second human: nothing'] == []


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T257 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
