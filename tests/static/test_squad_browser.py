"""T259 (F254): the squad browser `0AB9:AD43` and the squad screen `01EF:0F98`: the listing, the stored legends, the rule against the routines' machine code, the record."""
import copy
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t259_check", ROOT / "runs/T259/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.build_state(rng) for _ in range(200)]


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the legends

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
    assert check.listing_problems(pins={}, cited=[site]) == []


def test_the_stored_legends_hold():
    assert check.legend_problems() == []


@pytest.mark.parametrize('address', sorted(check.LEGEND_TEXT))
def test_a_changed_legend_is_found(address):
    row, column, text = check.LEGEND_TEXT[address]
    assert check.legend_problems({address: (row, column, text.replace('e', 'E', 1) if 'e' in text else text + 'x')}) != []
    assert check.legend_problems({address: (row, column + 1, text)}) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_a_wrong_claim_is_found():
    assert check.claim_problems(claims=[('x', 'browser', dict(), [1], ['draw'])]) != []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("return cursor - 1 if cursor - 1 >= 1 else", "return cursor - 1 if cursor - 1 > 1 else"),
    ("else cursor - 1 + SLOTS - 1 + 1", "else cursor - 1 + SLOTS - 1"),
    ("return cursor + 1 if cursor + 1 <= SLOTS else", "return cursor + 1 if cursor + 1 < SLOTS else"),
    ("else cursor + 1 - SLOTS + 1 - 1", "else cursor + 1 - SLOTS + 1"),
    ("if key in (KEY_HOME, KEY_PGUP):\n        return 1", "if key in (KEY_HOME, KEY_PGUP):\n        return 2"),
    ("if key in (KEY_HOME, KEY_PGUP):", "if key in (KEY_HOME,):"),
    ("if key in (KEY_END, KEY_PGDN):\n        return SLOTS", "if key in (KEY_END, KEY_PGDN):\n        return SLOTS - 1"),
    ("if key in (KEY_END, KEY_PGDN):", "if key in (KEY_END,):"),
    ("SLOTS = 20 ", "SLOTS = 19 "),
    ("stepped = 0 if key in (KEY_LEFT, KEY_RIGHT) else key", "stepped = 0 if key in (KEY_LEFT,) else key"),
    ("stepped = 0 if key in (KEY_LEFT, KEY_RIGHT) else key", "stepped = key"),
    ("toggle = 1 if toggle == 0 else 0", "toggle = 1"),
    ("toggle = 1 if toggle == 0 else 0", "toggle = 0 if toggle == 1 else 1"),
    ("if key in (KEY_ESCAPE, KEY_RETURN):", "if key in (KEY_ESCAPE,):"),
    ("if key in (KEY_ESCAPE, KEY_RETURN):", "if key in (KEY_RETURN,):"),
    ("if state.get('flag8606', 0) != 0:", "if state.get('flag8606', 0) == 0:"),
    ("return 2 if own not in (0, club) else 0", "return 2 if own != club else 0"),
    ("return 2 if own not in (0, club) else 0", "return 2 if own not in (0,) else 0"),
    ("return 2 if own not in (0, club) else 0", "return 0"),
    ("if key == KEY_RETURN and mode == 2:", "if key == KEY_RETURN:"),
    ("if key == KEY_RETURN and mode == 2:", "if key == KEY_RETURN or mode == 2:"),
    ("words[cursor - 1] if 0 <= cursor - 1 < len(words) else 0", "words[cursor] if 0 <= cursor < len(words) else 0"),
    ("if player != 0:", "if player == 0:"),
    ("if key == KEY_ESCAPE:                                               # 0FF9", "if key in (KEY_ESCAPE, KEY_RETURN):   # 0FF9"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


def test_the_model_does_not_change_its_state():
    state, club, keys = check.build_state(random.Random(5))
    before = copy.deepcopy(state)
    check.MODEL.squad_screen(state, club, keys + [1], 0)
    assert state == before


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['events'].pop()
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the cases differ in number']


def test_the_record_holds_the_bid_and_its_refusals():
    bids = {c['claim']: [e for e in c['events'] if e[0] == 'bid'] for c in RECORD['cases']}
    assert bids['Return on a player of another club (mode 2) opens the bid screen'] == [['bid', 103]]
    assert sum(bool(v) for v in bids.values()) == 1


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T259 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
