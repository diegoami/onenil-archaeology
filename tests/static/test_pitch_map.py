"""T266 (F261): the match engine's entity-record and pitch-map helpers (`1998:081B` ... `0E25`): the listing, the table, the rule against the routines' machine code, the record."""
import importlib.util
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t266_check", ROOT / "runs/T266/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(160)] + [named[1:] for named in check.NAMED + check.EXTRA] + check.boundary_cases()[::2]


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
    assert check.listing_problems(pins={('1998', '9999'): ('seg_1998_01.asm', '0', 1)}, cited=[]) == ['1998:9999 is not in seg_1998_01.asm']


@pytest.mark.parametrize('site', check.CITED, ids=lambda s: f'{s[0]}:{s[1]}')
def test_a_changed_instruction_is_found(site):
    name, address, text = site
    assert check.listing_problems(pins={}, cited=[(name, address, text + ' ')]) != []


def test_the_table_holds():
    assert check.table_problems() == []


def test_a_changed_table_is_found():
    assert len(check.table_problems(raw=bytes([255, 2]))) == 2
    assert check.table_problems(model=mutated_model("DIRECTION = (255, 1)", "DIRECTION = (1, 255)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_pages_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("DIRECTION = (255, 1)", "DIRECTION = (255, 255)"),
    ("CELLS = 0x90E", "CELLS = 0x90F"),
    ("ROW_BYTES, CELL_BYTES = 0xA0, 2", "ROW_BYTES, CELL_BYTES = 0xA1, 2"),
    ("ROW_BYTES, CELL_BYTES = 0xA0, 2", "ROW_BYTES, CELL_BYTES = 0xA0, 1"),
    ("FREE_TILES = (0xCFE, 0xEFE, 0xEAF, 0xEAE)", "FREE_TILES = (0xCFE, 0xEFE, 0xEAF)"),
    ("FREE_TILES = (0xCFE, 0xEFE, 0xEAF, 0xEAE)", "FREE_TILES = (0xCFE, 0xEFE, 0xEAE)"),
    ("FREE_TILES = (0xCFE, 0xEFE, 0xEAF, 0xEAE)", "FREE_TILES = (0xCFF, 0xEFE, 0xEAF, 0xEAE)"),
    ("FREE_KIND = 5", "FREE_KIND = 4"),
    ("BOUNDS = {'081B': (9, 0x27), '084B': (8, 0x25)}", "BOUNDS = {'081B': (8, 0x27), '084B': (8, 0x25)}"),
    ("BOUNDS = {'081B': (9, 0x27), '084B': (8, 0x25)}", "BOUNDS = {'081B': (9, 0x26), '084B': (8, 0x25)}"),
    ("BOUNDS = {'081B': (9, 0x27), '084B': (8, 0x25)}", "BOUNDS = {'081B': (9, 0x27), '084B': (9, 0x25)}"),
    ("BOUNDS = {'081B': (9, 0x27), '084B': (8, 0x25)}", "BOUNDS = {'081B': (9, 0x27), '084B': (8, 0x26)}"),
    ("RATING = (8, 0x10, 0x18)", "RATING = (9, 0x10, 0x18)"),
    ("RATING = (8, 0x10, 0x18)", "RATING = (8, 0x11, 0x18)"),
    ("RATING = (8, 0x10, 0x18)", "RATING = (8, 0x10, 0x19)"),
    ("CLAMP = (1, 0x20)", "CLAMP = (0, 0x20)"),
    ("CLAMP = (1, 0x20)", "CLAMP = (1, 0x21)"),
    ("START_TILE = 0xF07", "START_TILE = 0xF08"),
    ("ROW_SIZE = 15", "ROW_SIZE = 16"),
    ("RATING_BYTE = 6", "RATING_BYTE = 5"),
    ("abs(s8(args[0])) <= BOUNDS[name][0] and abs(s8(args[0] >> 8)) <= BOUNDS[name][1]", "abs(s8(args[0])) < BOUNDS[name][0] and abs(s8(args[0] >> 8)) <= BOUNDS[name][1]"),
    ("abs(s8(args[0])) <= BOUNDS[name][0] and abs(s8(args[0] >> 8)) <= BOUNDS[name][1]", "abs(s8(args[0] >> 8)) <= BOUNDS[name][0] and abs(s8(args[0])) <= BOUNDS[name][1]"),
    ("abs(s8(args[0])) <= BOUNDS[name][0] and abs(s8(args[0] >> 8)) <= BOUNDS[name][1]", "abs(s8(args[0])) <= BOUNDS[name][0] or abs(s8(args[0] >> 8)) <= BOUNDS[name][1]"),
    ("spot = cell(rec[2], rec[3])", "spot = cell(rec[0], rec[1])"),
    ("if a[spot + 1] == FREE_KIND or w16(a, spot) in FREE_TILES:", "if a[spot + 1] == FREE_KIND and w16(a, spot) in FREE_TILES:"),
    ("if a[spot + 1] == FREE_KIND or w16(a, spot) in FREE_TILES:", "if a[spot + 1] != FREE_KIND or w16(a, spot) in FREE_TILES:"),
    ("put16(a, spot, w16(b, spot))", "put16(a, spot, w16(a, spot))"),
    ("put16(rec, 2, w16(rec, 0))\n        put16(a, cell(rec[0], rec[1]), w16(rec, 4))", "put16(a, cell(rec[0], rec[1]), w16(rec, 4))"),
    ("put16(a, cell(rec[0], rec[1]), w16(rec, 4))", "put16(a, cell(rec[1], rec[0]), w16(rec, 4))"),
    ("put16(a, cell(rec[0], rec[1]), w16(rec, 4))", "put16(a, cell(rec[0], rec[1]), w16(rec, 2))"),
    ("put16(rec, 0, v['0D32'])", "put16(rec, 0, v['0D2E'])"),
    ("rec[6] = 0", "rec[6] = 1"),
    ("rec[1] = (s8(packed >> 8) + s8(DIRECTION[0 if tile == 0xEAE else 1])) & 0xFF", "rec[1] = (s8(packed >> 8) + s8(DIRECTION[1 if tile == 0xEAE else 0])) & 0xFF"),
    ("rec[1] = (s8(packed >> 8) + s8(DIRECTION[0 if tile == 0xEAE else 1])) & 0xFF", "rec[1] = (s8(packed >> 8) - s8(DIRECTION[0 if tile == 0xEAE else 1])) & 0xFF"),
    ("rec[0] = packed & 0xFF", "rec[0] = (packed >> 8) & 0xFF"),
    ("if v['D074'] == 0:", "if v['D074'] != 0:"),
    ("put16(rec, 4, START_TILE)", "put16(rec, 4, 0)"),
    ("rec[0xD] = rec[0xE] = 0", "rec[0xD] = 0"),
    ("put16(rec, 0xB, 0)", "put16(rec, 0xA, 0)"),
    ("put16(rec, 0, v['0D2E'])\n        put16(rec, 2, w16(rec, 0))\n    elif name == '0B3F':", "put16(rec, 0, v['0D2E'])\n    elif name == '0B3F':"),
    ("value = ((abs(s16(w16(rec, 7))) + abs(s16(w16(rec, 9)))) * w16(rec, 0xB)) & 0xFFFF", "value = ((abs(s16(w16(rec, 7))) + abs(s16(w16(rec, 9)))) * w16(rec, 0xD)) & 0xFFFF"),
    ("value = ((abs(s16(w16(rec, 7))) + abs(s16(w16(rec, 9)))) * w16(rec, 0xB)) & 0xFFFF", "value = ((w16(rec, 7) + w16(rec, 9)) * w16(rec, 0xB)) & 0xFFFF"),
    ("return 2 if r < RATING[0] else 1 if r < RATING[1] else 0 if r < RATING[2] else -1", "return 2 if r < RATING[0] else 1 if r < RATING[1] else 0 if r < RATING[2] else 0"),
    ("r = s8(rows[index * ROW_SIZE + RATING_BYTE])", "r = rows[index * ROW_SIZE + RATING_BYTE]"),
    ("if sign > 0:\n            first, second = draw(2), draw(spread + 2)\n            total = base + second - first + t", "if sign > 0:\n            first, second = draw(2), draw(spread + 2)\n            total = base + second + first + t"),
    ("total = base - second + first + t", "total = base - second - first + t"),
    ("first, second = draw(spread + 2), draw(spread + 2)", "first, second = draw(spread + 2), draw(spread + 1)"),
    ("index, sign, spread, other = args[0], s16(args[1]), args[2], args[3]", "index, sign, spread, other = args[0], args[1], args[2], args[3]"),
    ("first, second = draw(2), draw(spread + 2)\n            total = base + second - first + t", "second, first = draw(spread + 2), draw(2)\n            total = base + second - first + t"),
    ("v = s8(v)\n    return max(CLAMP[0], min(CLAMP[1], v))", "return max(CLAMP[0], min(CLAMP[1], v))"),
    ("return max(CLAMP[0], min(CLAMP[1], v))", "return min(CLAMP[0], max(CLAMP[1], v))"),
    ("rw[index * ROW_SIZE + RATING_BYTE] = clamp(total) & 0xFF", "rw[index * ROW_SIZE + RATING_BYTE] = total & 0xFF"),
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
