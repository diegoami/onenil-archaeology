"""T283 (F278): the match engine's line records and position walk `0AB9:6D83`, `6F6E`, `759A`, `75E5`, `760C`, `6F98`, `70D5`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t283_check", ROOT / "runs/T283/check.py")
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


def test_the_tables_hold():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert len(check.table_problems(raw=bytes([255, 2]))) == 2
    assert check.table_problems(model=mutated_model("DIRECTION = (255, 1)", "DIRECTION = (1, 255)")) != []
    assert check.table_problems(model=mutated_model("SLOT = (11, 0)", "SLOT = (0, 11)")) != []
    assert check.table_problems(model=mutated_model("BLOCKED = (6, 0, 3,", "BLOCKED = (7, 0, 3,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("LINE_RECORDS, LINE_STRIDE = 0xCF2E, 7", "LINE_RECORDS, LINE_STRIDE = 0xCF2F, 7"),
    ("LINE_RECORDS, LINE_STRIDE = 0xCF2E, 7", "LINE_RECORDS, LINE_STRIDE = 0xCF2E, 8"),
    ("NEW_CELL = {1: (0, -1), 2: (0, 1), 3: (1, -1), 4: (1, 1)}", "NEW_CELL = {1: (0, 1), 2: (0, -1), 3: (1, -1), 4: (1, 1)}"),
    ("NEW_CELL = {1: (0, -1), 2: (0, 1), 3: (1, -1), 4: (1, 1)}", "NEW_CELL = {1: (0, -1), 2: (0, 1), 3: (0, -1), 4: (1, 1)}"),
    ("STOP_CODE = 5", "STOP_CODE = 4"),
    ("BOUND_CELLS = (8, 0x25)", "BOUND_CELLS = (9, 0x25)"),
    ("BOUND_CELLS = (8, 0x25)", "BOUND_CELLS = (8, 0x26)"),
    ("FREE_KIND = 5", "FREE_KIND = 4"),
    ("SIDE_LINE = 0xCF2F", "SIDE_LINE = 0xCF30"),
    ("ORDER_STATES = (5, 8)", "ORDER_STATES = (6, 8)"),
    ("ORDER_STATES = (5, 8)", "ORDER_STATES = (5, 9)"),
    ("STATE_EXTRA = 0xB", "STATE_EXTRA = 0xC"),
    ("STATE_FIRST = 7", "STATE_FIRST = 6"),
    ("DRAW = 5", "DRAW = 4"),
    ("TURN_ID = 0x42", "TURN_ID = 0x41"),
    ("SHIFT = 3", "SHIFT = 2"),
    ("                ask('1E14', TURN_ID)\n                ds[GLOBALS['chosen']] = 0\n                value = 1", "                ask('1E14', TURN_ID)\n                ds[GLOBALS['chosen']] = 0\n                value = 0"),
    ("            if below(window(ds[GLOBALS['chosen']])) != side:", "            if below(window(ds[GLOBALS['chosen']])) == side:"),
    ("            side = 1 if ds[ACTOR] < SIDE_SPLIT else 0\n            if below(window", "            side = 1 if ds[ACTOR] <= SIDE_SPLIT else 0\n            if below(window"),
    ("        ds[ACTOR] = rec[7]\n        put16(ds, GLOBALS['step_len'], 0)", "        ds[ACTOR] = rec[0]\n        put16(ds, GLOBALS['step_len'], 0)"),
    ("        ds[GLOBALS['mode']] = 0\n    elif name == '759A':", "        ds[GLOBALS['mode']] = 1\n    elif name == '759A':"),
    ("        ds[GLOBALS['kick']] = 0\n        ds[GLOBALS['mode']] = 0", "        ds[GLOBALS['mode']] = 0"),
    ("ds[line & 0xFFFF] = (facing(window(SLOT[side] + 1)) << SHIFT) & 0xFF", "ds[line & 0xFFFF] = (facing(window(SLOT[side])) << SHIFT) & 0xFF"),
    ("        put16(ds, line + 2, w16(ds, line))\n    elif name == '75E5':", "        put16(ds, line + 4, w16(ds, line))\n    elif name == '75E5':"),
    ("        for side in (1, 0):", "        for side in (1, 1):"),
    ("        ds[0xCF3D] = 0\n        ds[0xCF3C] = 1", "        ds[0xCF3D] = 1\n        ds[0xCF3C] = 1"),
    ("        put16(ds, 0xCF43, w16(ds, 0xCF3C))", "        put16(ds, 0xCF43, 0)"),
    ("            d = facing(window(SLOT[i] + 1)) & 0xFFFF", "            d = facing(window(SLOT[i])) & 0xFFFF"),
    ("            for j in range(SLOT[i] + 2, SLOT[i] + 0xC):", "            for j in range(SLOT[i] + 1, SLOT[i] + 0xC):"),
    ("            for j in range(SLOT[i] + 2, SLOT[i] + 0xC):", "            for j in range(SLOT[i] + 2, SLOT[i] + 0xB):"),
    ("                if s16(product) < s8(ds[(line + 1) & 0xFFFF]):", "                if s16(product) > s8(ds[(line + 1) & 0xFFFF]):"),
    ("                if s16(product) < s8(ds[(line + 1) & 0xFFFF]):", "                if product < s8(ds[(line + 1) & 0xFFFF]):"),
    ("            ds[(line + 1) & 0xFFFF] = (s8(ds[(line + 1) & 0xFFFF]) * d) & 0xFF", "            ds[(line + 1) & 0xFFFF] = (s8(ds[(line + 1) & 0xFFFF])) & 0xFF"),
    ("            pitch('087B', [], line)", "            pass"),
    ("if (s8(ds[(line + 1) & 0xFFFF]) > 0) == (s8(ds[GLOBALS['spot_y']]) > 0) and", "if (s8(ds[(line + 1) & 0xFFFF]) > 0) != (s8(ds[GLOBALS['spot_y']]) > 0) and"),
    ("and ds[GLOBALS['start']] and ds[(line + 1) & 0xFFFF]:", "and ds[(line + 1) & 0xFFFF]:"),
    ("and ds[GLOBALS['start']] and ds[(line + 1) & 0xFFFF]:", "and ds[GLOBALS['start']]:"),
    ("pitch('09A3', [w16(ds, GLOBALS['tile']), w16(ds, line)], 0xCF56)", "pitch('09A3', [w16(ds, line), w16(ds, GLOBALS['tile'])], 0xCF56)"),
    ("        put16(rec, 0, w16(rec, 2))\n        code = rec[0x10]", "        put16(rec, 2, w16(rec, 0))\n        code = rec[0x10]"),
    ("        if rec[0x10] == STOP_CODE:\n            return 1\n        if not (", "        if rec[0x10] == STOP_CODE:\n            return 0\n        if not ("),
    ("        if not (abs(s8(rec[0])) <= BOUND_CELLS[0] and abs(s8(rec[1])) <= BOUND_CELLS[1]):", "        if not (abs(s8(rec[0])) < BOUND_CELLS[0] and abs(s8(rec[1])) <= BOUND_CELLS[1]):"),
    ("        if not (abs(s8(rec[0])) <= BOUND_CELLS[0] and abs(s8(rec[1])) <= BOUND_CELLS[1]):", "        if not (abs(s8(rec[1])) <= BOUND_CELLS[0] and abs(s8(rec[0])) <= BOUND_CELLS[1]):"),
    ("        if not ds[GLOBALS['wide']] or rec[7] == ds[GLOBALS['excluded']] or rec[7] == ds[ACTOR]:", "        if ds[GLOBALS['wide']] or rec[7] == ds[GLOBALS['excluded']] or rec[7] == ds[ACTOR]:"),
    ("        if not ds[GLOBALS['wide']] or rec[7] == ds[GLOBALS['excluded']] or rec[7] == ds[ACTOR]:", "        if not ds[GLOBALS['wide']] or rec[7] == ds[GLOBALS['excluded']]:"),
    ("        if rows[8 * w16(rec, 0xE) + 6] == 0:\n            return 1", "        if rows[8 * w16(rec, 0xE) + 6] == 1:\n            return 1"),
    ("spot = (s8(rec[0]) * 0xA0 + s8(rec[1]) * 2) & 0xFFFF", "spot = (s8(rec[1]) * 0xA0 + s8(rec[0]) * 2) & 0xFFFF"),
    ("        if map_a[(spot + 0x90F) & 0xFFFF] == FREE_KIND:", "        if map_a[(spot + 0x90E) & 0xFFFF] == FREE_KIND:"),
    ("return 0 if BLOCKED[tile >> 3] & (1 << (tile & 7)) else 1", "return 1 if BLOCKED[tile >> 3] & (1 << (tile & 7)) else 0"),
    ("return 0 if BLOCKED[tile >> 3] & (1 << (tile & 7)) else 1", "return 0 if BLOCKED[tile >> 3] & (1 << (7 - (tile & 7))) else 1"),
    ("        if not (ds[GLOBALS['flag53']] and s8(ds[GLOBALS['spot_y']]) * d > s8(rec[1]) * d) and rec[7] != ds[ACTOR] and rec[7] != ds[GLOBALS['excluded']]:", "        if not (ds[GLOBALS['flag53']] and s8(ds[GLOBALS['spot_y']]) * d >= s8(rec[1]) * d) and rec[7] != ds[ACTOR] and rec[7] != ds[GLOBALS['excluded']]:"),
    ("            if (d > 0) == (s8(rec[9]) > 0) and abs(s8(rec[9])) >= line and", "            if (d > 0) == (s8(rec[9]) > 0) and abs(s8(rec[9])) > line and"),
    ("                rec[9] = (s8(ds[SIDE_LINE + LINE_STRIDE * idx]) - d) & 0xFF", "                rec[9] = (s8(ds[SIDE_LINE + LINE_STRIDE * idx]) + d) & 0xFF"),
    ("            idx = 1 if below(rec) == 0 else 0", "            idx = 1 if below(rec) == 1 else 0"),
    ("        if w16(rec, 0) == w16(rec, 8):", "        if w16(rec, 0) == w16(rec, 2):"),
    ("            rec[0x10] = (1 if s8(lo) > 0 else 0) + 1 if abs(s8(lo)) > 0 else (1 if s8(hi) > 0 else 0) + 3", "            rec[0x10] = (1 if s8(lo) > 0 else 0) + 1 if abs(s8(lo)) > 1 else (1 if s8(hi) > 0 else 0) + 3"),
    ("            rec[0x10] = (1 if s8(hi) > 0 else 0) + 3 if abs(s8(hi)) > 0 else (1 if s8(lo) > 0 else 0) + 1", "            rec[0x10] = (1 if s8(hi) > 0 else 0) + 3 if abs(s8(hi)) > 1 else (1 if s8(lo) > 0 else 0) + 1"),
    ("            rec[0x10] = (1 if s8(lo) > 0 else 0) + 1 if abs(s8(lo)) > 0 else (1 if s8(hi) > 0 else 0) + 3", "            rec[0x10] = (1 if s8(lo) > 0 else 0) + 3 if abs(s8(lo)) > 0 else (1 if s8(hi) > 0 else 0) + 3"),
    ("            rec[0x10] = ask('0D01', DRAW) & 0xFF", "            rec[0x10] = ask('0D01', DRAW) & 0x3"),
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
