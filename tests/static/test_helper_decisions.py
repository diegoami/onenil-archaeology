"""T267 (F262): ten decision and set-up helpers of the match engine (`0AB9:1A38`, `1BD6`, `1CEC`, `2DB4`, `3098`, `32DA`, `3399`, `3B21`, `3B5A`, `3D37`): the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t267_check", ROOT / "runs/T267/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(300)] + [named[1:] for named in check.NAMED] + check.boundary_cases()[::3]


SMALL = small_cases()


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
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
    assert check.table_problems(model=mutated_model("POSITION = (0, 5, 7,", "POSITION = (0, 5, 8,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("SIDE_SPLIT = 12", "SIDE_SPLIT = 13"),
    ("STATE_KEEPER = 0xD", "STATE_KEEPER = 0xC"),
    ("WAIT, WAIT_KEEPER = 4, 10", "WAIT, WAIT_KEEPER = 5, 10"),
    ("WAIT, WAIT_KEEPER = 4, 10", "WAIT, WAIT_KEEPER = 4, 11"),
    ("KEEPERS = (1, 12)", "KEEPERS = (1, 13)"),
    ("KEEPERS = (1, 12)", "KEEPERS = (0, 12)"),
    ("CYCLE_WRAP = 0xFF", "CYCLE_WRAP = 0x100"),
    ("put16(ds, CYCLE, 1 if cycle == CYCLE_WRAP else cycle + 1)", "put16(ds, CYCLE, 0 if cycle == CYCLE_WRAP else cycle + 1)"),
    ("BOX = (25, 5)", "BOX = (24, 5)"),
    ("BOX = (25, 5)", "BOX = (25, 4)"),
    ("LINE_STRIDE = 7", "LINE_STRIDE = 8"),
    ("value = 1 if line < along < 0x23 else 0", "value = 1 if line < along <= 0x23 else 0"),
    ("value = 1 if line < along < 0x23 else 0", "value = 1 if line <= along < 0x23 else 0"),
    ("along = facing(r) * s8(r[1])", "along = abs(s8(r[1]))"),
    ("along = facing(r) * s8(r[1])", "along = -facing(r) * s8(r[1])"),
    ("line = abs(s8(ds[(LINES + LINE_STRIDE * (0 if actor_side() else 1)) & 0xFFFF]))", "line = abs(s8(ds[(LINES + LINE_STRIDE * (1 if actor_side() else 0)) & 0xFFFF]))"),
    ("value = 1 if a >= k else 0\n        ds[CALLED] = value", "value = 1 if a > k else 0\n        ds[CALLED] = value"),
    ("value = 1 if a >= k else 0\n        ds[CALLED] = value", "value = 1 if a >= k else 0"),
    ("k = abs(s8(ds[(record(other_keeper_base()) + 1) & 0xFFFF]))", "k = s8(ds[(record(other_keeper_base()) + 1) & 0xFFFF])"),
    ("return SLOT[0 if actor_side() else 1] + 1", "return SLOT[1 if actor_side() else 0] + 1"),
    ("return SLOT[0 if actor_side() else 1] + 1", "return SLOT[0 if actor_side() else 1]"),
    ("value = 1 if ds[(record(other_keeper_base()) + 0x13) & 0xFFFF] == STATE_KEEPER else 0", "value = 1 if ds[(record(other_keeper_base()) + 0x12) & 0xFFFF] == STATE_KEEPER else 0"),
    ("value = 1 if r >= 0x8000 or rating > r else 0", "value = 1 if rating > r else 0"),
    ("value = 1 if r >= 0x8000 or rating > r else 0", "value = 1 if r >= 0x8000 or rating >= r else 0"),
    ("r = draw(w16(ds, HIGH_WORD + 2 * side))", "r = draw(w16(ds, HIGH_WORD + 2 * (1 - side)))"),
    ("rating = ask('1AE2', 'rec', args[0])", "rating = ask('1AE2', 'rec', args[0] + 1)"),
    ("rec[0xC] = (draw(5) - 3) & 0xFF if rec[0x13] == 9 else (draw(15) - 8) & 0xFF", "rec[0xC] = (draw(5) - 3) & 0xFF if rec[0x13] == 8 else (draw(15) - 8) & 0xFF"),
    ("rec[0xC] = (draw(5) - 3) & 0xFF if rec[0x13] == 9 else (draw(15) - 8) & 0xFF", "rec[0xC] = (draw(5) - 3) & 0xFF if rec[0x13] == 9 else (draw(15) - 7) & 0xFF"),
    ("elif role == 0xD:", "elif role == 0xC:"),
    ("if s8(rec[0xD]) < 2:", "if s8(rec[0xD]) <= 2:"),
    ("if s8(rec[0xD]) < 2:", "if rec[0xD] < 2:"),
    ("rec[0xC] = (rec[0xC] - int(s8(rec[0xA]) / 2)) & 0xFF", "rec[0xC] = (rec[0xC] - (s8(rec[0xA]) // 2)) & 0xFF"),
    ("rec[9] = (s8(rec[0xD]) + s8(rec[0xB])) & 0xFF", "rec[9] = (s8(rec[0xD]) + s8(rec[0xA])) & 0xFF"),
    ("rec[8] = (s8(rec[0xC]) + s8(rec[0xA])) & 0xFF", "rec[8] = (s8(rec[0xC]) + s8(rec[0xB])) & 0xFF"),
    ("rec[8], rec[9] = (s8(rec[8]) * d) & 0xFF, (s8(rec[9]) * d) & 0xFF", "rec[8], rec[9] = (s8(rec[8]) * d) & 0xFF, rec[9]"),
    ("ahead = (rec[0xB] + POSITION[rows[8 * w16(rec, 0xE) + 6]]) & 0xFF", "ahead = rec[0xB]"),
    ("value = 1 if abs(across - s8(rec[0xA])) < 4 and abs(along - s8(ahead) * facing(rec)) < 9 else 0", "value = 1 if abs(across - s8(rec[0xA])) <= 4 and abs(along - s8(ahead) * facing(rec)) < 9 else 0"),
    ("value = 1 if abs(across - s8(rec[0xA])) < 4 and abs(along - s8(ahead) * facing(rec)) < 9 else 0", "value = 1 if abs(across - s8(rec[0xA])) < 4 and abs(along - s8(ahead) * facing(rec)) <= 9 else 0"),
    ("value = 1 if abs(across - s8(rec[0xA])) < 4 and abs(along - s8(ahead) * facing(rec)) < 9 else 0", "value = 1 if abs(across - s8(rec[0xA])) < 4 and abs(along - s8(ahead)) < 9 else 0"),
    ("across, along = s8(args[0]), s8(args[0] >> 8)", "across, along = s8(args[0] >> 8), s8(args[0])"),
    ("rec[0x13] = STATE_KEEPER", "rec[0x13] = 0"),
    ("rec[8], rec[9] = rec[0], rec[1]", "rec[8], rec[9] = rec[1], rec[0]"),
    ("rec[0x11] = (taken + WAIT) & 0xFF", "rec[0x11] = taken & 0xFF"),
    ("quick = ask('0D1C', (0x12 - (ask('4E0C', w16(rec, 0xE)) & 0xFF)) & 0xFFFF) & 0xFF", "quick = ask('0D1C', (0x13 - (ask('4E0C', w16(rec, 0xE)) & 0xFF)) & 0xFFFF) & 0xFF"),
    ("if quick or ask('1A4C', 'rec', 4) & 0xFF:", "if quick and ask('1A4C', 'rec', 4) & 0xFF:"),
    ("if quick or ask('1A4C', 'rec', 4) & 0xFF:", "if quick or ask('1A4C', 'rec', 3) & 0xFF:"),
    ("value = 1 if second ^ 0x8000 > first ^ 0x8000 else 0      # a signed compare of two words", "value = 1 if second > first else 0"),
    ("value = 1 if second ^ 0x8000 > first ^ 0x8000 else 0      # a signed compare of two words", "value = 1 if second ^ 0x8000 >= first ^ 0x8000 else 0      # a signed compare of two words"),
    ("first = draw(ask('4E0C', w16(ds, record(ds[ACTOR]) + 0xE)) & 0xFF)", "first = draw(ask('4E0C', w16(rec, 0xE)) & 0xFF)"),
    ("base = SLOT[actor_side()]", "base = SLOT[1 - actor_side()]"),
    ("for i in range(base + 2, base + 0xC):", "for i in range(base + 1, base + 0xC):"),
    ("for i in range(base + 2, base + 0xC):", "for i in range(base + 2, base + 0xB):"),
    ("if r[7] == args[0] & 0xFFFF:", "if r[7] != args[0] & 0xFFFF:"),
    ("if ask('4F89', w16(r, 0xE)) & 0xFF:", "if not ask('4F89', w16(r, 0xE)) & 0xFF:"),
    ("if not (along >= BOX[0] and abs(s8(point)) <= BOX[1]):", "if not (along >= BOX[0] and abs(s8(point)) < BOX[1]):"),
    ("if not (along >= BOX[0] and abs(s8(point)) <= BOX[1]):", "if not (abs(along) >= BOX[0] and abs(s8(point)) <= BOX[1]):"),
    ("out[0], out[1] = r[0], r[1]", "out[0], out[1] = r[2], r[3]"),
    ("if rows[8 * w16(r, 0xE) + 6] in (2, 0xC):", "if rows[8 * w16(r, 0xE) + 6] in (2, 0xD):"),
    ("ds[0xD0BC] = 0", "ds[0xD0BC] = 1"),
    ("calls.append(('093F', ('ds', 0xCF56)))", "calls.append(('093F', ('ds', 0xCF57)))"),
]


@pytest.mark.parametrize('old,new', MUTANTS, ids=[str(i) for i in range(len(MUTANTS))])
def test_a_wrong_rule_is_found(old, new):
    assert check.comparison_problems(model=mutated_model(old, new), cases=SMALL) != []


# ---------------------------------------------------------------- the record

def test_the_record_holds():
    assert check.record_problems() == []


def test_a_changed_record_is_found():
    record = json.loads(json.dumps(RECORD))
    record['cases'][1]['value'] ^= 1
    assert check.record_problems(record) != []
    assert check.record_problems({**RECORD, 'cases': RECORD['cases'][:-1]}) == ['the record and the cases differ in number']


def test_the_check_script_passes_and_refuses_to_overwrite():
    out = subprocess.run([sys.executable, '-B', str(check.HERE / 'check.py'), '--record'], capture_output=True, text=True)
    assert out.returncode == 1 and 'never overwritten' in out.stdout
