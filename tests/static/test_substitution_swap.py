"""T341 (F336): the match engine's substitution-swap check `0AB9:C866`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t341_check", ROOT / "runs/T341/check.py")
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
    ('SIDE, HELD, STATE = -0x10, -0xC, -0xA', 'SIDE, HELD, STATE = -0xF, -0xC, -0xA'),
    ('SIDE, HELD, STATE = -0x10, -0xC, -0xA', 'SIDE, HELD, STATE = -0x10, -0xB, -0xA'),
    ('SIDE, HELD, STATE = -0x10, -0xC, -0xA', 'SIDE, HELD, STATE = -0x10, -0xC, -0x9'),
    ('CURRENT = 0x37E', 'CURRENT = 0x37F'),
    ('SIDES = 0xD6E0', 'SIDES = 0xD6E1'),
    ('ROWS_FLAG = 6', 'ROWS_FLAG = 5'),
    ('ROW_OUT = 7', 'ROW_OUT = 6'),
    ('SPLIT = 12', 'SPLIT = 11'),
    ('SPLIT = 12', 'SPLIT = 13'),
    ('TABLE, TEAM_CLUB, CLUBS = 4, 0xDCB9, 0x3E', 'TABLE, TEAM_CLUB, CLUBS = 3, 0xDCB9, 0x3E'),
    ('TABLE, TEAM_CLUB, CLUBS = 4, 0xDCB9, 0x3E', 'TABLE, TEAM_CLUB, CLUBS = 4, 0xDCBA, 0x3E'),
    ('TABLE, TEAM_CLUB, CLUBS = 4, 0xDCB9, 0x3E', 'TABLE, TEAM_CLUB, CLUBS = 4, 0xDCB9, 0x3D'),
    ('SQUAD = 11', 'SQUAD = 10'),
    ('BIT = 6', 'BIT = 5'),
    ('ROW15, ROW15_AT = 15, 0xB', 'ROW15, ROW15_AT = 15, 0xA'),
    ('ROW15, ROW15_AT = 15, 0xB', 'ROW15, ROW15_AT = 14, 0xB'),
    ('SWAP_WORDS, SWAP_BYTES = 0xD146, 0xD197', 'SWAP_WORDS, SWAP_BYTES = 0xD147, 0xD197'),
    ('SWAP_WORDS, SWAP_BYTES = 0xD146, 0xD197', 'SWAP_WORDS, SWAP_BYTES = 0xD146, 0xD198'),
    ('PAIR, SINGLE = 0x28, 0x14', 'PAIR, SINGLE = 0x27, 0x14'),
    ('PAIR, SINGLE = 0x28, 0x14', 'PAIR, SINGLE = 0x28, 0x13'),
    ('FIRST_ROW = 0xD56', 'FIRST_ROW = 0xD57'),
    ('RESET = 0xD6E2', 'RESET = 0xD6E3'),
    ("NOTICES = (0xC7CB, 0xC7E3, 0xC80E, 0xC823, 0xC85D)", "NOTICES = (0xC7E3, 0xC7CB, 0xC80E, 0xC823, 0xC85D)"),
    ("PLAYER_NOTICE = 0xC850", "PLAYER_NOTICE = 0xC851"),
    ("        if ask('0098', ('cs', NOTICES[0]), 1 if who == 0 else 0) & 0xFF:", "        if ask('0098', ('cs', NOTICES[0]), 0 if who == 0 else 1) & 0xFF:"),
    ("        refused = ds[(SIDES + s8(frame[LOW + SIDE])) & 0xFFFF] != 0 or rows[who * 8 + ROWS_FLAG] == 0", "        refused = ds[(SIDES + s8(frame[LOW + SIDE])) & 0xFFFF] != 0 and rows[who * 8 + ROWS_FLAG] == 0"),
    ("        frame[LOW + HELD] = current\n", "        frame[LOW + HELD] = current + 1\n"),
    ("        frame[LOW + STATE] = 1\n", "        frame[LOW + STATE] = 2\n"),
    ("    frame[LOW + STATE] = 0\n    if ask", "    if ask"),
    ("1 if (held < SPLIT) == (current < SPLIT) else 0", "1 if (held < SPLIT) != (current < SPLIT) else 0"),
    ("    high, low = max(held, current), min(held, current)", "    high, low = min(held, current), max(held, current)"),
    ("    if rows[u16(teams, base + 2 * high - 2) * 8 + ROW_OUT] == 0:", "    if rows[u16(teams, base + 2 * low - 2) * 8 + ROW_OUT] == 0:"),
    ("    if rows[u16(teams, base + 2 * high - 2) * 8 + ROW_OUT] == 0:", "    if rows[u16(teams, base + 2 * high - 2) * 8 + ROW_OUT] != 0:"),
    ("            if k == low:", "            if k == high:"),
    ("            ok = not ask('4F89', player) & 0xFF and rows[player * 8 + ROW_OUT] == 0", "            ok = not ask('4F89', player) and rows[player * 8 + ROW_OUT] == 0"),
    ("            ok = not ask('4F89', player) & 0xFF and rows[player * 8 + ROW_OUT] == 0", "            ok = not ask('4F89', player) & 0xFF or rows[player * 8 + ROW_OUT] == 0"),
    ("    mover = u16(lst, 2 * high - 2)", "    mover = u16(lst, 2 * low - 2)"),
    ("flag & 0xFF) & 0xFF:", "flag) & 0xFF:"),
    ("rows15[u16(lst, 2 * low - 2) * ROW15 + ROW15_AT]", "rows15[u16(lst, 2 * high - 2) * ROW15 + ROW15_AT]"),
    ("    for i in range(2):                          # the two places of the list exchange", "    for i in range(1):                          # the two places of the list exchange"),
    ("    swap(SWAP_WORDS + PAIR * side + 2 * current, SWAP_WORDS + PAIR * side + 2 * held, 2)", "    swap(SWAP_WORDS + PAIR * side + 2 * current, SWAP_WORDS + PAIR * side + 2 * held, 1)"),
    ("    swap(SWAP_BYTES + SINGLE * side + current, SWAP_BYTES + SINGLE * side + held, 1)", "    swap(SWAP_BYTES + SINGLE * side + current, SWAP_BYTES + SINGLE * side + held, 2)"),
    ("    calls.append(('AEB8', frame[LOW + SIDE], (ds[(FIRST_ROW + side) & 0xFFFF] + low) & 0xFFFF, high))", "    calls.append(('AEB8', frame[LOW + SIDE], (ds[(FIRST_ROW + side) & 0xFFFF] + high) & 0xFFFF, low))"),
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
