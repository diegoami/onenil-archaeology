"""T288 (F283): the routine `0AB9:B0F5`: the listing, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t288_check", ROOT / "runs/T288/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng, name) for name in check.NAMES for _ in range(40)] + [n[1:4] for n in check.NAMED] + check.boundary_cases()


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
    assert f'{key[0]}:{key[1]} in {name} changed' in problems


def test_a_missing_routine_is_found():
    assert check.listing_problems(pins={('0AB9', '9999'): ('seg_0AB9_17.asm', '0', 1)}, cited=[]) == ['0AB9:9999 is not in seg_0AB9_17.asm']


@pytest.mark.parametrize('site', check.CITED[::7] + check.CITED[-1:], ids=lambda s: f'{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


def test_the_named_claims_set_the_state_they_name():
    """Each named call writes whole data-segment addresses (the lesson of T280)."""
    for claim, routine, args, spec in check.NAMED:
        for key in spec['ds']:
            assert 0 <= key < 0x10000, claim
    assert check.build_state(check.call('B0F5', (1,), ds={0xDCE0: 9})[2])['ds'][0xDCE0] == 9


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAMS, PLAYERS, P8 = 0xD7C2, 0xD7BE, 0xD7BA', 'TEAMS, PLAYERS, P8 = 0xD7BE, 0xD7C2, 0xD7BA'),
    ('TEAMS, PLAYERS, P8 = 0xD7C2, 0xD7BE, 0xD7BA', 'TEAMS, PLAYERS, P8 = 0xD7C2, 0xD7BA, 0xD7BE'),
    ('SIDES = 0xD6E4', 'SIDES = 0xD6E5'),
    ('BASES = 0x0D56', 'BASES = 0x0D57'),
    ('ENTRIES = 0xCCEF', 'ENTRIES = 0xCCF0'),
    ("side = int(reg['p8'][rec8 & 0xFFFF] == u16(ds, SIDES + 2))", "side = int(reg['p8'][rec8 & 0xFFFF] == u16(ds, SIDES))"),
    ("side = int(reg['p8'][rec8 & 0xFFFF] == u16(ds, SIDES + 2))", "side = int(reg['p8'][rec8 & 0xFFFF] != u16(ds, SIDES + 2))"),
    ('other = int(side == 0)', 'other = side'),
    ('(club * 0x3E & 0xFFFF) + 2 * count - 0x40)', '(club * 0x3E & 0xFFFF) + 2 * count - 0x3E)'),
    ('(club * 0x3E & 0xFFFF) + 2 * count - 0x40)', '(club * 0x3E & 0xFFFF) + count - 0x40)'),
    ("if reg['p8'][(rec8 + 6) & 0xFFFF] < 2:", "if reg['p8'][(rec8 + 6) & 0xFFFF] < 3:"),
    ("if reg['p8'][(rec8 + 6) & 0xFFFF] < 2:", "if reg['p8'][(rec8 + 6) & 0xFFFF] <= 2:"),
    ("if reg['p8'][(rec8 + 6) & 0xFFFF] < 2:", "if reg['p8'][(rec8 + 5) & 0xFFFF] < 2:"),
    ("calls.append(('00F8', 7, seg, (rec + 0xB) & 0xFFFF))\n    else:", "calls.append(('00D5', 7, seg, (rec + 0xB) & 0xFFFF))\n    else:"),
    ("calls.append(('00F8', 7, seg, (rec + 0xB) & 0xFFFF))\n    else:", "calls.append(('00F8', 7, seg, (rec + 0xA) & 0xFFFF))\n    else:"),
    ('(frame[FRAME + 4] | frame[FRAME + 5] << 8)) * 0x19', '(frame[FRAME + 4] | frame[FRAME + 5] << 8)) * 0x18'),
    ('(frame[FRAME + 4] | frame[FRAME + 5] << 8)) * 0x19', '(frame[FRAME + 4])) * 0x19'),
    ('(frame[FRAME + 4] | frame[FRAME + 5] << 8)) * 0x19', '(frame[FRAME + 6] | frame[FRAME + 5] << 8)) * 0x19'),
    ("if ask('0259', 7, reg['players'][(rec + 0xB) & 0xFFFF]):", "if ask('0259', 7, reg['players'][(rec + 0xC) & 0xFFFF]):"),
    ("if ask('0259', 7, reg['players'][(rec + 0xB) & 0xFFFF]):", "if not ask('0259', 7, reg['players'][(rec + 0xB) & 0xFFFF]):"),
    ('for count in range(0xB, 0, -1):', 'for count in range(0xC, 0, -1):'),
    ('for count in range(0xB, 0, -1):', 'for count in range(0xB, 1, -1):'),
    ('if squad_word(count) == u16(ds, entry + 0x14):', 'if squad_word(count) == u16(ds, entry + 0x13):'),
    ('if squad_word(count) == u16(ds, entry + 0x14):', 'if squad_word(count) != u16(ds, entry + 0x14):'),
    ('            if count > 0xB:', '            if count > 0xC:'),
    ('            if count > 0xB:', '            if count >= 0xB:'),
    ('            if count > 0xB:\n                count = 0', '            if count > 0xB:\n                count = 1'),
    ('if count < 2 or not ask(', 'if count < 3 or not ask('),
    ('if count < 2 or not ask(', 'if count < 1 or not ask('),
    ('if count < 2 or not ask(', 'if count < 2 or ask('),
    ('(ds[BASES + other] + count) * 0x19 + ENTRIES + 0xE)', '(ds[BASES + side] + count) * 0x19 + ENTRIES + 0xE)'),
    ('(ds[BASES + other] + count) * 0x19 + ENTRIES + 0xE)', '(ds[BASES + other] + count) * 0x19 + ENTRIES + 0xF)'),
    ("calls.append(('00F8' if count == 0 else '00D5', 7, seg, (rec + 0xB) & 0xFFFF))", "calls.append(('00F8' if count == 1 else '00D5', 7, seg, (rec + 0xB) & 0xFFFF))"),
    ('word = squad_word(count) if count > 1 else 0', 'word = squad_word(count) if count > 2 else 0'),
    ('word = squad_word(count) if count > 1 else 0', 'word = squad_word(count) if count > 0 else 0'),
    ('ds[(entry + 0x14) & 0xFFFF], ds[(entry + 0x15) & 0xFFFF] = word & 0xFF, word >> 8', 'ds[(entry + 0x14) & 0xFFFF], ds[(entry + 0x15) & 0xFFFF] = word & 0xFF, 0'),
    ("    calls.append(('10B9',))\n", '    pass\n'),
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
