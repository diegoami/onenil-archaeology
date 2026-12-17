"""T277 (F272): the match engine's step of a player `0AB9:3977`, `3BCF`, `3D66`, `35F8`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t277_check", ROOT / "runs/T277/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(500)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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


def test_the_tables_hold():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert len(check.table_problems(raw=bytes([255, 2]))) == 2
    assert check.table_problems(model=mutated_model("DIRECTION = (255, 1)", "DIRECTION = (1, 255)")) != []
    assert check.table_problems(model=mutated_model("CHOICE = (4, 3)", "CHOICE = (3, 3)")) != []
    assert check.table_problems(model=mutated_model("ROLE_DRAW = (3, 2, 1,", "ROLE_DRAW = (3, 2, 2,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("KEEPERS = (1, 12)", "KEEPERS = (1, 13)"),
    ("KEEPER_ROW = 0x1A", "KEEPER_ROW = 0x1B"),
    ("TARGET = {'center': 0x26, 'edge': 0x14}", "TARGET = {'center': 0x27, 'edge': 0x14}"),
    ("STATE_WIDE, STATE_FAR = 9, 0xB", "STATE_WIDE, STATE_FAR = 8, 0xB"),
    ("STATE_WIDE, STATE_FAR = 9, 0xB", "STATE_WIDE, STATE_FAR = 9, 0xC"),
    ("REACH_LIMIT = 0x14", "REACH_LIMIT = 0x15"),
    ("LOW_FLOOR = 0x14", "LOW_FLOOR = 0x13"),
    ("CLAMP_TOP = 0x2A", "CLAMP_TOP = 0x29"),
    ("STEP_ID, STEP_ID_ALT = 0x11, 0x12", "STEP_ID, STEP_ID_ALT = 0x10, 0x12"),
    ("STEP_ID, STEP_ID_ALT = 0x11, 0x12", "STEP_ID, STEP_ID_ALT = 0x11, 0x13"),
    ("FEET = 0x28", "FEET = 0x27"),
    ("SPEED_LIMIT = 8", "SPEED_LIMIT = 9"),
    ("NEAR_Y = -20", "NEAR_Y = -19"),
    ("KICK_DRAW = 4", "KICK_DRAW = 5"),
    ("WORD_D34 = 0xD34", "WORD_D34 = 0xD36"),
    ("SHIFT_KEEPER = (9, 0xFFFB)", "SHIFT_KEEPER = (10, 0xFFFB)"),
    ("SHIFT_KEEPER = (9, 0xFFFB)", "SHIFT_KEEPER = (9, 0xFFFC)"),
    ("KEEPER_FACTOR = -0x1A", "KEEPER_FACTOR = -0x19"),
    ("FAR_LIMIT, ROW_SPAN = 0x1C, 12", "FAR_LIMIT, ROW_SPAN = 0x1D, 12"),
    ("FAR_LIMIT, ROW_SPAN = 0x1C, 12", "FAR_LIMIT, ROW_SPAN = 0x1C, 13"),
    ("LIMIT = (2, 4)", "LIMIT = (2, 5)"),
    ("BOX = (25, 5)", "BOX = (24, 5)"),
    ("if same_side() and (role_of() > 4 or reach(0)):", "if same_side() and (role_of() > 5 or reach(0)):"),
    ("if same_side() and (role_of() > 4 or reach(0)):", "if same_side() and (role_of() > 4 and reach(0)):"),
    ("rec[0xD] = (rec[0xD] + m269('340D')) & 0xFF", "rec[0xD] = (rec[0xD] - m269('340D')) & 0xFF"),
    ("rec[0xD] = (rec[0xD] - m269('350C')) & 0xFF", "rec[0xD] = (rec[0xD] + m269('350C')) & 0xFF"),
    ("if (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2:", "if rec[7] == 2:"),
    ("rec[0xC] = (-s8(rec[0xA])) & 0xFF", "rec[0xC] = (s8(rec[0xA])) & 0xFF"),
    ("if forward() < -SPEED_LIMIT or cycle() == 1:", "if forward() < -SPEED_LIMIT and cycle() == 1:"),
    ("elif role in (3, 4):", "elif role in (3, 5):"),
    ("            if ask('1A4C', 'rec', 1) & 0xFF:\n                ask('293A', 'rec', rec[7])\n            else:\n                m270('24EB')\n        elif role in (7, 8):", "            if not ask('1A4C', 'rec', 1) & 0xFF:\n                ask('293A', 'rec', rec[7])\n            else:\n                m270('24EB')\n        elif role in (7, 8):"),
    ("if ask('1A4C', 'rec', 1) & 0xFF and not ask('0D1C', 3) & 0xFF:", "if ask('1A4C', 'rec', 1) & 0xFF and ask('0D1C', 3) & 0xFF:"),
    ("elif role in (0xA, 0xB):", "elif role in (0xA, 0xC):"),
    ("if ask('0D1C', CHOICE[1 if role == 0xC else 0]) & 0xFF:", "if ask('0D1C', CHOICE[0 if role == 0xC else 1]) & 0xFF:"),
    ("            lo, hi = rec[0xA], rec[0xB]\n", "            lo, hi = rec[0xB], rec[0xA]\n"),
    ("wide = rec[0x13] == STATE_WIDE or (rec[0x13] == STATE_FAR and s8(ds[GLOBALS['spot_y']]) * facing(rec) > REACH_LIMIT)", "wide = rec[0x13] == STATE_WIDE or (rec[0x13] == STATE_FAR and s8(ds[GLOBALS['spot_y']]) * facing(rec) >= REACH_LIMIT)"),
    ("wide = rec[0x13] == STATE_WIDE or (rec[0x13] == STATE_FAR and s8(ds[GLOBALS['spot_y']]) * facing(rec) > REACH_LIMIT)", "wide = rec[0x13] == STATE_WIDE or (rec[0x13] == STATE_FAR and s8(ds[GLOBALS['spot_y']]) > REACH_LIMIT)"),
    ("if role_of() == 1 or 3 <= role_of() <= 5:", "if role_of() == 1 or 3 <= role_of() <= 4:"),
    ("rec[0xD] = (abs(s8(rec[0xB])) + cycle()) & 0xFF", "rec[0xD] = (s8(rec[0xB]) + cycle()) & 0xFF"),
    ("rec[0xD] = (TARGET['center'] - s8(rec[0xB]) - cycle()) & 0xFF", "rec[0xD] = (TARGET['center'] - s8(rec[0xB]) + cycle()) & 0xFF"),
    ("rec[0xD] = (-TARGET['center'] - s8(rec[0xB]) + cycle()) & 0xFF", "rec[0xD] = (-TARGET['center'] + s8(rec[0xB]) + cycle()) & 0xFF"),
    ("rec[0xD] = max(LOW_FLOOR, THRESHOLD_STOP[4 * x + category]) & 0xFF", "rec[0xD] = min(LOW_FLOOR, THRESHOLD_STOP[4 * x + category]) & 0xFF"),
    ("x = s8(ask('1A4C', 'rec', 7) & 0xFF)\n                rec[0xD]", "x = s8(ask('1A4C', 'rec', 6) & 0xFF)\n                rec[0xD]"),
    ("if behind_reach(FEET):", "if reach(FEET):"),
    ("rec[0xD] = (-facing(rec)) & 0xFF", "rec[0xD] = (facing(rec)) & 0xFF"),
    ("top = min(CLAMP_TOP, 2 * abs(s8(ds[GLOBALS['spot_y']])))", "top = min(CLAMP_TOP, abs(s8(ds[GLOBALS['spot_y']])))"),
    ("rec[0xD] = min(max(s8(THRESHOLD_GO[8 * x + 4 * y + category]), 0), top) & 0xFF", "rec[0xD] = min(max(s8(THRESHOLD_GO[8 * x + 4 * y + category]), 1), top) & 0xFF"),
    ("y = s8(ask('1A4C', 'rec', 6) & 0xFF)\n                x = s8(ask('1A4C', 'rec', 5) & 0xFF)", "y = s8(ask('1A4C', 'rec', 5) & 0xFF)\n                x = s8(ask('1A4C', 'rec', 6) & 0xFF)"),
    ("        if not (ds[ACTOR] == rec[7] and ds[GLOBALS['flag53']] == 0):", "        if not (ds[ACTOR] == rec[7] or ds[GLOBALS['flag53']] == 0):"),
    ("        if not (ds[ACTOR] == rec[7] and ds[GLOBALS['flag53']] == 0):", "        if not (ds[ACTOR] == rec[7] and ds[GLOBALS['flag53']] != 0):"),
    ("            if abs(s8(rec[1])) == KEEPER_ROW:\n                m271('2C84')", "            if abs(s8(rec[1])) != KEEPER_ROW:\n                m271('2C84')"),
    ("elif abs(s8(rec[9])) != KEEPER_ROW:", "elif abs(s8(rec[9])) == KEEPER_ROW:"),
    ("rec[9] = (facing(rec) * KEEPER_FACTOR) & 0xFF", "rec[9] = (KEEPER_FACTOR) & 0xFF"),
    ("if m267('3D37', [0]) or (abs(s8(rec[0])) < 2 and forward() > cycle() + 0x14):", "if m267('3D37', [0]) or (abs(s8(rec[0])) <= 2 and forward() > cycle() + 0x14):"),
    ("if m267('3D37', [0]) or (abs(s8(rec[0])) < 2 and forward() > cycle() + 0x14):", "if m267('3D37', [0]) and (abs(s8(rec[0])) < 2 and forward() > cycle() + 0x14):"),
    ("if m267('3D37', [0]) or (abs(s8(rec[0])) < 2 and forward() > cycle() + 0x14):", "if m267('3D37', [0]) or (abs(s8(rec[0])) < 2 and forward() >= cycle() + 0x14):"),
    ("                    if ds[GLOBALS['kick']]:\n                        m274('2EEA')\n                    else:\n                        m274('2ED4', [STEP_ID])\n                ds[GLOBALS['kick']] = 0\n            elif near_ball():", "                    if not ds[GLOBALS['kick']]:\n                        m274('2EEA')\n                    else:\n                        m274('2ED4', [STEP_ID])\n                ds[GLOBALS['kick']] = 0\n            elif near_ball():"),
    ("if ds[GLOBALS['kick']] or m267('3D37', [0]) or ask('0D1C', ROLE_DRAW[role_of()]) & 0xFF:", "if ds[GLOBALS['kick']] and m267('3D37', [0]) or ask('0D1C', ROLE_DRAW[role_of()]) & 0xFF:"),
    ("if in_box_ahead():                              # `2129(rec, word +0)`", "if not in_box_ahead():                              # `2129(rec, word +0)`"),
    ("m274('2ED4', [STEP_ID_ALT])", "m274('2ED4', [STEP_ID])"),
    ("        if forward() < 0:\n            return False", "        if forward() < 0:\n            return True"),
    ("if abs(s8(rec[1])) < rows[8 * w16(rec, 0xE) + 6] + ROW_SPAN:", "if abs(s8(rec[1])) <= rows[8 * w16(rec, 0xE) + 6] + ROW_SPAN:"),
    ("return abs(s8(rec[0])) <= LIMIT[1 if abs(s8(rec[1])) > FAR_LIMIT else 0]", "return abs(s8(rec[0])) < LIMIT[1 if abs(s8(rec[1])) > FAR_LIMIT else 0]"),
    ("        if forward() < NEAR_Y:\n            if ask('0D1C', KICK_DRAW) & 0xFF:", "        if forward() <= NEAR_Y:\n            if ask('0D1C', KICK_DRAW) & 0xFF:"),
    ("elif forward() > cycle() + 0x14 and abs(s8(rec[0])) > 3:", "elif forward() > cycle() + 0x14 and abs(s8(rec[0])) > 2:"),
    ("elif ask('1A4C', 'rec', 2) & 0xFF and ask('0D3F') & 0xFF:", "elif ask('1A4C', 'rec', 2) & 0xFF or ask('0D3F') & 0xFF:"),
    ("elif ask('0D1C', int(s8(rows15[15 * w16(rec, 0xE) + 8]) / 2) & 0xFFFF) & 0xFF:", "elif ask('0D1C', int(s8(rows15[15 * w16(rec, 0xE) + 8])) & 0xFFFF) & 0xFF:"),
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
