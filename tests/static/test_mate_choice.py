"""T270 (F265): the match engine's choice of a team-mate and of a spot (`0AB9:2327`, `24EB`, `2505`): the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t270_check", ROOT / "runs/T270/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(800)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert check.table_problems(model=mutated_model("SLOT = (11, 0)", "SLOT = (0, 11)")) != []
    assert check.table_problems(model=mutated_model("COST_START = (2, 24)", "COST_START = (2, 25)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("COST_START = (2, 24)", "COST_START = (3, 24)"),
    ("KEEPERS = (1, 12)", "KEEPERS = (1, 13)"),
    ("STATE_KEEPER = 0xD", "STATE_KEEPER = 0xC"),
    ("FIRST, LAST = 2, 0xB", "FIRST, LAST = 1, 0xB"),
    ("FIRST, LAST = 2, 0xB", "FIRST, LAST = 2, 0xA"),
    ("REACH_FAR = 10", "REACH_FAR = 9"),
    ("LINE_STRIDE = 7", "LINE_STRIDE = 6"),
    ("BLOCKED = (1, 4)", "BLOCKED = (1, 5)"),
    ("BLOCKED = (1, 4)", "BLOCKED = (2, 4)"),
    ("far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0", "far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) < 0) else 0"),
    ("far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0", "far = 1 if ask('1A4C', 'rec', 3) & 0xFF and (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0"),
    ("far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0", "far = 1 if ask('1A4C', 'rec', 2) & 0xFF or (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0"),
    ("far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) < 0 and rec[7] not in KEEPERS) else 0", "far = 1 if ask('1A4C', 'rec', 3) & 0xFF or (facing(rec) * s8(rec[1]) <= 0 and rec[7] not in KEEPERS) else 0"),
    ("put16(ds, CYCLE, 1 if cycle == CYCLE_WRAP else cycle + 1)", "put16(ds, CYCLE, 0 if cycle == CYCLE_WRAP else cycle + 1)"),
    ("cost = COST_START[far] + taken", "cost = COST_START[far]"),
    ("cost = COST_START[far] + taken", "cost = COST_START[1 - far] + taken"),
    ("for i in range(high, low - 1, -1):", "for i in range(low, high + 1):"),
    ("if rec[7] == i or rejected(i) or reach(mate, REACH_FAR) or mate[0x13] == STATE_KEEPER:", "if rec[7] == i or rejected(i) or not reach(mate, REACH_FAR) or mate[0x13] == STATE_KEEPER:"),
    ("if rec[7] == i or rejected(i) or reach(mate, REACH_FAR) or mate[0x13] == STATE_KEEPER:", "if rec[7] == i or rejected(i) or reach(mate, REACH_FAR) or mate[0x12] == STATE_KEEPER:"),
    ("if rec[7] == i or rejected(i) or reach(mate, REACH_FAR) or mate[0x13] == STATE_KEEPER:", "if rec[7] == i or reach(mate, REACH_FAR) or mate[0x13] == STATE_KEEPER:"),
    ("cost = abs(s8(mate[0]) - s8(rec[0])) + abs(s8(mate[1]) - s8(rec[1]))", "cost = abs(s8(mate[0]) - s8(rec[0]))"),
    ("cost = abs(s8(mate[0]) - s8(rec[0])) + abs(s8(mate[1]) - s8(rec[1]))", "cost = abs(s8(mate[0]) - s8(rec[0])) + abs(s8(mate[1]) + s8(rec[1]))"),
    ("if (1 if cost > before else 0) == far and (rec[7] == best or ask('0D3F') & 0xFF):", "if (1 if cost >= before else 0) == far and (rec[7] == best or ask('0D3F') & 0xFF):"),
    ("if (1 if cost > before else 0) == far and (rec[7] == best or ask('0D3F') & 0xFF):", "if (1 if cost > before else 0) != far and (rec[7] == best or ask('0D3F') & 0xFF):"),
    ("if (1 if cost > before else 0) == far and (rec[7] == best or ask('0D3F') & 0xFF):", "if (1 if cost > before else 0) == far and (rec[7] != best or ask('0D3F') & 0xFF):"),
    ("if (1 if cost > before else 0) == far and (rec[7] == best or ask('0D3F') & 0xFF):", "if (1 if cost > before else 0) == far and (rec[7] == best and ask('0D3F') & 0xFF):"),
    ("best = mate[7]\n            else:\n                cost = before", "best = mate[7]\n            else:\n                cost = cost"),
    ("if rec[7] == best:\n            for i in range(low, high + 1):", "if rec[7] != best:\n            for i in range(low, high + 1):"),
    ("                if rec[7] != i and not rejected(i):\n                    best = window(i)[7]", "                if rec[7] != i:\n                    best = window(i)[7]"),
    ("            value = ask('293A', 'rec', best)", "            value = ask('293A', 'rec', rec[7])"),
    ("if not ds[GLOBALS['first']]:\n            ds[GLOBALS['first']] = 1", "if not ds[GLOBALS['first']]:\n            ds[GLOBALS['first']] = 2"),
    ("for i in range(slot_of(rec, 1), slot_of(rec, LAST) + 1):", "for i in range(slot_of(rec, 2), slot_of(rec, LAST) + 1):"),
    ("for i in range(slot_of(rec, 1), slot_of(rec, LAST) + 1):", "for i in range(slot_of(rec, 1), slot_of(rec, LAST)):"),
    ("if mate[7] == rec[7] or ds[GLOBALS['chosen']] or mate[7] == ds[GLOBALS['excluded']] or not behind_reach(mate, 0):", "if mate[7] == rec[7] or mate[7] == ds[GLOBALS['excluded']] or not behind_reach(mate, 0):"),
    ("if mate[7] == rec[7] or ds[GLOBALS['chosen']] or mate[7] == ds[GLOBALS['excluded']] or not behind_reach(mate, 0):", "if mate[7] == rec[7] or ds[GLOBALS['chosen']] or not behind_reach(mate, 0):"),
    ("if mate[7] == rec[7] or ds[GLOBALS['chosen']] or mate[7] == ds[GLOBALS['excluded']] or not behind_reach(mate, 0):", "if mate[7] == rec[7] or ds[GLOBALS['chosen']] or mate[7] == ds[GLOBALS['excluded']] or behind_reach(mate, 0):"),
    ("if abs(s8(mate[1])) <= abs(s8(ds[LINES + LINE_STRIDE * (0 if actor_side() else 1)])):", "if abs(s8(mate[1])) < abs(s8(ds[LINES + LINE_STRIDE * (0 if actor_side() else 1)])):"),
    ("if abs(s8(mate[1])) <= abs(s8(ds[LINES + LINE_STRIDE * (0 if actor_side() else 1)])):", "if abs(s8(mate[1])) <= abs(s8(ds[LINES + LINE_STRIDE * (1 if actor_side() else 0)])):"),
    ("if (s8(mate[1]) >= 1) != FORWARD[facing(mate)] or mate[0x11]:", "if (s8(mate[1]) >= 1) == FORWARD[facing(mate)] or mate[0x11]:"),
    ("if (s8(mate[1]) >= 1) != FORWARD[facing(mate)] or mate[0x11]:", "if (s8(mate[1]) >= 2) != FORWARD[facing(mate)] or mate[0x11]:"),
    ("if (s8(mate[1]) >= 1) != FORWARD[facing(mate)] or mate[0x11]:", "if (s8(mate[1]) >= 1) != FORWARD[facing(mate)]:"),
    ("ds[GLOBALS['chosen']] = i & 0xFF", "ds[GLOBALS['chosen']] = mate[7]"),
    ("put16(ds, GLOBALS['spot'], w16(mate, 0))", "put16(ds, GLOBALS['spot'], w16(mate, 2))"),
    ("ds[GLOBALS['cleared']] = 0", "ds[GLOBALS['cleared']] = 1"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][0]['value'] ^= 1
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
