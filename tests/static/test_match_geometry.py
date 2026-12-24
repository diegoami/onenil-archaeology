"""T265 (F260): the match engine's small geometry and side predicates (`0AB9:1C7E` ... `2304`): the listing, the tables, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest
from fast_mutants import first_difference

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t265_check", ROOT / "runs/T265/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(160)] + [named[1:] for named in check.NAMED + check.EXTRA] + check.boundary_cases()


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


# ---------------------------------------------------------------- the listing and the table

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
    assert len(check.table_problems(raw=bytes([255, 1, 11, 0, 2, 5]))) == 2
    assert check.table_problems(model=mutated_model("DIRECTION = (255, 1)", "DIRECTION = (1, 255)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_pages_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("DIRECTION = (255, 1)", "DIRECTION = (1, 255)"),
    ("DIRECTION = (255, 1)", "DIRECTION = (255, 255)"),
    ("SLOT = (11, 0)", "SLOT = (12, 0)"),
    ("SLOT = (11, 0)", "SLOT = (11, 1)"),
    ("LIMIT = (2, 4)", "LIMIT = (3, 4)"),
    ("LIMIT = (2, 4)", "LIMIT = (2, 5)"),
    ("SIDE_SPLIT = 12", "SIDE_SPLIT = 11"),
    ("SIDE_SPLIT = 12", "SIDE_SPLIT = 13"),
    ("NEAR = (33, 2)", "NEAR = (32, 2)"),
    ("NEAR = (33, 2)", "NEAR = (33, 3)"),
    ("BOX = (25, 5)", "BOX = (24, 5)"),
    ("BOX = (25, 5)", "BOX = (25, 6)"),
    ("FAR_LIMIT = 0x1C", "FAR_LIMIT = 0x1B"),
    ("FAR_LIMIT = 0x1C", "FAR_LIMIT = 0x1D"),
    ("ROW_SPAN = 12", "ROW_SPAN = 11"),
    ("PLAYERS, STRIDE = 22, 25", "PLAYERS, STRIDE = 21, 25"),
    ("PLAYERS, STRIDE = 22, 25", "PLAYERS, STRIDE = 23, 25"),
    ("PLAYERS, STRIDE = 22, 25", "PLAYERS, STRIDE = 22, 24"),
    ("return 1 if record[7] < SIDE_SPLIT else 0", "return 1 if record[7] <= SIDE_SPLIT else 0"),
    ("turned = 1 if g['D0AE'] > s8(g['D0AC']) else 0", "turned = 1 if g['D0AE'] >= s8(g['D0AC']) else 0"),
    ("turned = 1 if g['D0AE'] > s8(g['D0AC']) else 0", "turned = 1 if g['D0AE'] > g['D0AC'] else 0"),
    ("return DIRECTION[below(record) ^ turned]", "return DIRECTION[below(record)]"),
    ("value = 1 if below(record) == (1 if g['D09F'] < SIDE_SPLIT else 0) else 0", "value = 1 if below(record) != (1 if g['D09F'] < SIDE_SPLIT else 0) else 0"),
    ("value = 1 if g['D09F'] < SIDE_SPLIT else 0", "value = 1 if g['D09F'] <= SIDE_SPLIT else 0"),
    ("row = (w16(record, 0xE) * 15) & 0xFFFF", "row = (w16(record, 0xE) * 16) & 0xFFFF"),
    ("table_b[(row + 8) & 0xFFFF]", "table_b[(row + 7) & 0xFFFF]"),
    ("size = (0x21 - s8(", "size = (0x20 - s8("),
    ("value = draws[0] & 0xFF", "value = draws[0] & 0x7F"),
    ("value = 1 if g['D09F'] == record[7] and g['CF53'] == 0 else 0", "value = 1 if g['D09F'] == record[7] or g['CF53'] == 0 else 0"),
    ("value = 1 if s8(d) * s8(record[1]) < 0 else 0", "value = 1 if s8(d) * s8(record[1]) <= 0 else 0"),
    ("a, b = args[0] & 0xFF, (args[0] >> 8) & 0xFF", "a, b = (args[0] >> 8) & 0xFF, args[0] & 0xFF"),
    ("value = 1 if w16(record, 0) == w16(record, 8) else 0", "value = 1 if w16(record, 0) == w16(record, 6) else 0"),
    ("value = 1 if w16(record, 0) == g['CF46'] else 0", "value = 1 if record[0] == g['CF46'] else 0"),
    ("value = 1 if s8(g['CF46'] >> 8) * s8(d) > args[0] + s8(d) * s8(record[1]) else 0", "value = 1 if s8(g['CF46'] >> 8) * s8(d) >= args[0] + s8(d) * s8(record[1]) else 0"),
    ("value = 1 if s8(g['CF46'] >> 8) * s8(d) > args[0] + s8(d) * s8(record[1]) else 0", "value = 1 if s8(g['CF46'] >> 8) * s8(d) > args[0] - s8(d) * s8(record[1]) else 0"),
    ("value = 1 if args[0] + s8(g['CF46'] >> 8) * s8(d) < s8(d) * s8(record[1]) else 0", "value = 1 if args[0] + s8(g['CF46'] >> 8) * s8(d) <= s8(d) * s8(record[1]) else 0"),
    ("value = 1 if args[0] + s8(g['CF46'] >> 8) * s8(d) < s8(d) * s8(record[1]) else 0", "value = 1 if args[0] + s8(g['CF46']) * s8(d) < s8(d) * s8(record[1]) else 0"),
    ("value = 1 if along * s8(d) <= -NEAR[0] and abs(across) <= NEAR[1] else 0", "value = 1 if along * s8(d) < -NEAR[0] and abs(across) <= NEAR[1] else 0"),
    ("value = 1 if along * s8(d) <= -NEAR[0] and abs(across) <= NEAR[1] else 0", "value = 1 if along * s8(d) >= NEAR[0] and abs(across) <= NEAR[1] else 0"),
    ("value = 1 if along * s8(d) <= -NEAR[0] and abs(across) <= NEAR[1] else 0", "value = 1 if along * s8(d) <= -NEAR[0] and abs(across) < NEAR[1] else 0"),
    ("value = 1 if abs(s8(args[0] >> 8)) >= BOX[0] and abs(s8(args[0])) <= BOX[1] else 0", "value = 1 if abs(s8(args[0] >> 8)) > BOX[0] and abs(s8(args[0])) <= BOX[1] else 0"),
    ("value = 1 if abs(s8(args[0] >> 8)) >= BOX[0] and abs(s8(args[0])) <= BOX[1] else 0", "value = 1 if abs(s8(args[0] >> 8)) >= BOX[0] and abs(s8(args[0])) < BOX[1] else 0"),
    ("value = 1 if (along <= -BOX[0] if name == '20F5' else along >= BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0", "value = 1 if (along < -BOX[0] if name == '20F5' else along >= BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0"),
    ("value = 1 if (along <= -BOX[0] if name == '20F5' else along >= BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0", "value = 1 if (along <= -BOX[0] if name == '20F5' else along > BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0"),
    ("value = 1 if (along <= -BOX[0] if name == '20F5' else along >= BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0", "value = 1 if (along <= -BOX[0] if name == '2129' else along >= BOX[0]) and abs(s8(args[0])) <= BOX[1] else 0"),
    ("along = s8(args[0] >> 8) * s8(d)", "along = s8(args[0]) * s8(d)"),
    ("if rule('1F33', (), record, g, table_a, table_b, draws)[0] != 0:", "if rule('1F33', (), record, g, table_a, table_b, draws)[0] == 0:"),
    ("row = (w16(record, 0xE) << 3) & 0xFFFF", "row = (w16(record, 0xE) << 4) & 0xFFFF"),
    ("reach = table_a[(row + 6) & 0xFFFF] + ROW_SPAN", "reach = table_a[(row + 7) & 0xFFFF] + ROW_SPAN"),
    ("if abs(s8(record[1])) < reach:", "if abs(s8(record[1])) <= reach:"),
    ("limit = LIMIT[1 if abs(s8(record[1])) > FAR_LIMIT else 0]", "limit = LIMIT[1 if abs(s8(record[1])) >= FAR_LIMIT else 0]"),
    ("value = 1 if abs(s8(record[0])) <= limit else 0", "value = 1 if abs(s8(record[0])) < limit else 0"),
    ("value = (SLOT[below(record)] + args[0]) & 0xFFFF", "value = (SLOT[1 - below(record)] + args[0]) & 0xFFFF"),
    ("wrote = {STRIDE * i: args[0] & 0xFF for i in range(1, PLAYERS + 1)}", "wrote = {STRIDE * i: args[0] & 0xFF for i in range(0, PLAYERS)}"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert first_difference(check, mutated_model(old, new), SMALL) != []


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
