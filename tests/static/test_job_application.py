"""T260 (F255): the job application `0006:01D0` and what follows (`1B55:6C6B`, `01EF:38C0`, `368A`, `27E1`): the listing, the rule against the routines' machine code, the record."""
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
spec = importlib.util.spec_from_file_location("t260_check", ROOT / "runs/T260/check.py")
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


def apply_cases(n=120):
    rng = random.Random(31)
    out = []
    for _ in range(n):
        state, m = check.random_state(rng)
        club = rng.randrange(1, check.CLUBS + 1)
        if rng.random() < 0.3:
            state['game'] = bytes(state['game'][:0x18 + m]) + bytes([club]) + bytes(state['game'][0x19 + m:])
        out.append((state, club, [rng.random() < 0.6]))
    return out


def accept_cases(n=200):
    rng = random.Random(32)
    out = []
    for _ in range(n):
        state, m = check.random_state(rng)
        out.append((state, rng.randrange(0, 10), rng.randrange(1, check.CLUBS + 1)))
    return out


def take_cases(n=60):
    rng = random.Random(33)
    out = []
    for _ in range(n):
        state, m = check.random_state(rng)
        out.append((state, m, rng.randrange(1, check.CLUBS + 1)))
    return out


def setup_cases(n=60):
    rng = random.Random(34)
    out = []
    for _ in range(n):
        state, m = check.random_state(rng, squad=True)
        if state['dcb9'].get(m, 0) == 0:
            state['dcb9'][m] = rng.randrange(1, check.CLUBS + 1)
        out.append((state, m, rng.randrange(1 << 32), rng.randrange(256)))
    return out


APPLY, ACCEPT, TAKE, SETUP = apply_cases(), accept_cases(), take_cases(), setup_cases()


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
    assert check.listing_problems(pins={('0006', '9999'): ('seg_0006_01.asm', '0', 1)}, cited=[]) == ['0006:9999 is not in seg_0006_01.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.apply_problems() == []
    assert check.accept_problems() == []
    assert check.take_problems() == []
    assert check.leave_problems() == []
    assert check.setup_problems() == []


def test_the_claims_hold():
    assert check.claim_problems() == []


def test_a_wrong_claim_is_found():
    assert check.claim_problems(claims=[('x', 'accept', ['ask'], 1)]) != []


ACCEPT_MUTANTS = [      # the acceptance test `6C6B`
    ("if entry[1] == club:", "if entry[1] != club:"),
    ("if record[0x36] <= 3:", "if record[0x36] < 3:"),
    ("if record[0x36] <= 3:", "if record[0x36] <= 4:"),
    ("limit = max(entry[2], 32)", "limit = max(entry[2], 33)"),
    ("limit = max(entry[2], 32)", "limit = entry[2]"),
    ("limit = max(entry[2], 32)", "limit = min(entry[2], 32)"),
    ("if current[2] >= limit:", "if current[2] > limit:"),
    ("return not is_human(state, club)", "return True"),
    ("return club in (state['dcb9'][1], state['dcb9'][2])", "return club == state['dcb9'][1]"),
    ("return club in (state['dcb9'][1], state['dcb9'][2])", "return club == state['dcb9'][2]"),
    ("current = state['managers'][word(record, 0x28)]", "current = state['managers'][record[0x28]]"),
]
APPLY_MUTANTS = [       # `01D0`
    ("if game[0x18 + m] == club:", "if game[0x18 + m] != club:"),
    ("interested = accepts(state, word(game, 3 + 2 * m), club)", "interested = not accepts(state, word(game, 3 + 2 * m), club)"),
    ("interested = accepts(state, word(game, 3 + 2 * m), club)", "interested = accepts(state, word(game, 4 + 2 * m), club)"),
    ("name + ' are not interested'", "name + ' is not interested'"),
    ("name + ' agree to employ you - ok'", "name + ' agree to employ you'"),
    ("if not answers[0]:", "if answers[0]:"),
    ("for i in (1, 2):", "for i in (1,):"),
    ("for i in (1, 2):", "for i in (2,):"),
    ("game[0x18 + i] = 0", "game[0x18 + i] = 1"),
    ("events.append(('take', m, club))", "events.append(('take', club, m))"),
    ("return events, 1, game", "return events, 0, game"),
]
TAKE_MUTANTS = [        # `38C0`
    ("if old != 0:\n        events.append(('leave', m))", "if old == 0:\n        events.append(('leave', m))"),
    ("events.append(('fire', club, word(record, 0x28)))", "events.append(('fire', club, word(record, 0x26)))"),
    ("events.append(('hire', club, word(game, 3 + 2 * m)))", "events.append(('hire', club, word(game, 2 + 2 * m)))"),
    ("dcb9 = {**state['dcb9'], m: club}", "dcb9 = dict(state['dcb9'])"),
    ("events.append(('fill', old))", "events.append(('fill', club))"),
    ("events.append(('setup', m))", "events.append(('setup', club))"),
    ("if old != 0:\n        events.append(('fill', old))", "if old == 0:\n        events.append(('fill', old))"),
]
SETUP_MUTANTS = [       # `27E1`
    ("1 if byte >= 128 else", "1 if byte > 128 else"),
    ("1 if byte >= 128 else", "1 if byte >= 129 else"),
    ("1 if byte >= 128 else", "0 if byte >= 128 else"),
    ("1 if byte >= 128 else", "2 if byte >= 128 else"),
    ("else max(byte // 2, 1)", "else max(byte // 2, 0)"),
    ("else max(byte // 2, 1)", "else max(byte // 2, 2)"),
    ("else max(byte // 2, 1)", "else max(byte // 3, 1)"),
    ("byte = players[pid][6]", "byte = players[pid][7]"),
    ("for slot in range(1, 21):", "for slot in range(1, 20):"),
    ("human[82:86] = (value", "human[80:84] = (value"),
    ("game[base + 2] = (game[0] + 1) & 0xFF", "game[base + 2] = game[0]"),
    ("game[base + 1] = 0", "game[base + 1] = 1"),
    ("game[base] = tag", "game[base] = 0"),
    ("base = 0x18 + 3 * m", "base = 0x18 + 2 * m"),
    ("human[:] = bytes(94)", "human[:] = human"),
]


@pytest.mark.parametrize('old,new', ACCEPT_MUTANTS, ids=[str(i) for i in range(len(ACCEPT_MUTANTS))])
def test_a_wrong_acceptance_is_found(old, new):
    assert check.accept_problems(model=mutated_model(old, new), cases=ACCEPT) != [] or check.apply_problems(model=mutated_model(old, new), cases=APPLY) != []


@pytest.mark.parametrize('old,new', APPLY_MUTANTS, ids=[str(i) for i in range(len(APPLY_MUTANTS))])
def test_a_wrong_application_is_found(old, new):
    assert check.apply_problems(model=mutated_model(old, new), cases=APPLY) != []


@pytest.mark.parametrize('old,new', TAKE_MUTANTS, ids=[str(i) for i in range(len(TAKE_MUTANTS))])
def test_a_wrong_move_is_found(old, new):
    assert check.take_problems(model=mutated_model(old, new), cases=TAKE) != []


@pytest.mark.parametrize('old,new', SETUP_MUTANTS, ids=[str(i) for i in range(len(SETUP_MUTANTS))])
def test_a_wrong_set_up_is_found(old, new):
    assert check.setup_problems(model=mutated_model(old, new), cases=SETUP) != []


def test_the_listing_prints_a_16_bit_cbw_as_cwde():
    """The byte at 27E1+0x57 is 0x98: in 16-bit code it is CBW (a signed byte), whatever the listing's mnemonic says."""
    lines = [l for l in check.read_listing('seg_01EF_04.asm').splitlines() if l.startswith('283B  ')]
    assert lines and lines[0].split()[1] == '98' and lines[0].split()[2] == 'cwde'


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    rec = copy.deepcopy(RECORD)
    rec['cases'][0]['result'] = 7
    assert len(check.record_problems(rec)) == 1
    rec = copy.deepcopy(RECORD)
    del rec['cases'][-1]
    assert check.record_problems(rec) == ['the record and the cases differ in number']


def test_the_record_holds_the_signed_halving():
    halved = RECORD['cases'][-1]['byte6_after']
    assert (halved['70'], halved['127'], halved['128'], halved['255'], halved['3'], halved['0']) == (35, 63, 1, 1, 1, 1)


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--check'], capture_output=True, text=True)
    assert out.returncode == 0 and out.stdout.startswith('T260 ok')
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
