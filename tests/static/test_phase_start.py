"""T286 (F281): the match engine's line tile set-up and phase start `0AB9:033E`, `0143`, `770E`, `6935`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t286_check", ROOT / "runs/T286/check.py")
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
    assert check.table_problems(model=mutated_model("SPRITE_BASE = (150, 140)", "SPRITE_BASE = (140, 150)")) != []
    assert check.table_problems(model=mutated_model("BLOCKED = (6, 0, 3,", "BLOCKED = (7, 0, 3,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('SPRITE_BASE = (150, 140)', 'SPRITE_BASE = (151, 140)'),
    ('SPRITE_BASE = (150, 140)', 'SPRITE_BASE = (150, 141)'),
    ('TILE_BASE = 0x500', 'TILE_BASE = 0x501'),
    ('SPEED = 4', 'SPEED = 3'),
    ('CLAMP = (-5, 5)', 'CLAMP = (-4, 5)'),
    ('CLAMP = (-5, 5)', 'CLAMP = (-5, 6)'),
    ('DRAW = 2', 'DRAW = 3'),
    ('ROUNDS = 10', 'ROUNDS = 9'),
    ('FIRST_PHASE = 4', 'FIRST_PHASE = 3'),
    ('SHIFT = 2', 'SHIFT = 1'),
    ("HEIGHT = {'up': (1, 0x1E), 'down': (-1, -0x1E)}", "HEIGHT = {'up': (1, 0x1D), 'down': (-1, -0x1E)}"),
    ("HEIGHT = {'up': (1, 0x1E), 'down': (-1, -0x1E)}", "HEIGHT = {'up': (1, 0x1E), 'down': (-1, -0x1D)}"),
    ("HEIGHT = {'up': (1, 0x1E), 'down': (-1, -0x1E)}", "HEIGHT = {'up': (2, 0x1E), 'down': (-1, -0x1E)}"),
    ('            ahead = 1 if s8(new_y) * d > s8(old_y) * d else 0', '            ahead = 1 if new_y * d > old_y * d else 0'),
    ('            backward = 1 if ahead == backward else 0', '            backward = 1 if ahead != backward else 0'),
    ('            base = SPRITE_BASE[1] + 2', '            base = SPRITE_BASE[1] + 3'),
    ('            base = SPRITE_BASE[1] + 2', '            base = SPRITE_BASE[0] + 2'),
    ('        base += 6\n', '        base += 5\n'),
    ('        if old_y != new_y:', '        if old_y == new_y:'),
    ('        elif old_x != new_x:', '        elif old_x == new_x:'),
    ('        if old_x != new_x or old_y != new_y:\n            record[6]', '        if old_x != new_x:\n            record[6]'),
    ('        if old_x != new_x or old_y != new_y:\n            record[6]', '        if old_y != new_y:\n            record[6]'),
    ('        side = 1 if ds[ACTOR] < SIDE_SPLIT else 0\n        base', '        side = 1 if ds[ACTOR] <= SIDE_SPLIT else 0\n        base'),
    ('        base = ACTORS + STRIDE * (SLOT[side] + 1)', '        base = ACTORS + STRIDE * SLOT[side]'),
    ('            put16(ds, line + 4, index_of(actor_rec, w16(ds, line), w16(ds, line + 2)) + TILE_BASE)', '            put16(ds, line + 4, index_of(actor_rec, w16(ds, line + 2), w16(ds, line)) + TILE_BASE)'),
    ('        put16(ds, 0xCF40, index_of(actor_rec, w16(ds, 0xCF3C), w16(ds, 0xCF3E)) + TILE_BASE)', '        put16(ds, 0xCF42, index_of(actor_rec, w16(ds, 0xCF3C), w16(ds, 0xCF3E)) + TILE_BASE)'),
    ("            ds[R + 7] = (s8(ds[GLOBALS['x']]) + 1) & 0xFF", "            ds[R + 7] = (s8(ds[GLOBALS['x']])) & 0xFF"),
    ("            ds[R + 8] = ds[GLOBALS['y']]\n", "            ds[R + 8] = ds[GLOBALS['x']]\n"),
    ('            ds[R + 1] = (ds[R + 1] + s8(DIRECTION[1 if s8(ds[R + 8]) > s8(ds[R + 1]) else 0])) & 0xFF\n            ds[R] = (ds[R] + s8(DIRECTION[1 if s8(ds[R + 7]) > s8(ds[R]) else 0])) & 0xFF\n            tiles()', '            ds[R + 1] = (ds[R + 1] + s8(DIRECTION[1 if s8(ds[R + 8]) >= s8(ds[R + 1]) else 0])) & 0xFF\n            ds[R] = (ds[R] + s8(DIRECTION[1 if s8(ds[R + 7]) > s8(ds[R]) else 0])) & 0xFF\n            tiles()'),
    ('            ds[R] = (ds[R] + s8(DIRECTION[1 if s8(ds[R + 7]) > s8(ds[R]) else 0])) & 0xFF\n            tiles()', '            ds[R] = (ds[R] + s8(DIRECTION[1 if s8(ds[R + 7]) >= s8(ds[R]) else 0])) & 0xFF\n            tiles()'),
    ('            map_a[cell(ds[R], ds[R + 1])] = ds[R + 4]', '            map_a[cell(ds[R + 1], ds[R])] = ds[R + 4]'),
    ('            map_a[cell(ds[R], ds[R + 1]) + 1] = ds[R + 5]', '            map_a[cell(ds[R], ds[R + 1]) + 1] = ds[R + 4]'),
    ('        if y > 0:', '        if y >= 0:'),
    ("            ds[R + 8] = min(y + HEIGHT['up'][0]", "            ds[R + 8] = max(y + HEIGHT['up'][0]"),
    ("            ds[R + 8] = max(y + HEIGHT['down'][0]", "            ds[R + 8] = min(y + HEIGHT['down'][0]"),
    ('        ds[R + 7] = (int(s8(ds[R + 8]) / SPEED) + 1) & 0xFF', '        ds[R + 7] = (s8(ds[R + 8]) // SPEED + 1) & 0xFF'),
    ('        ds[R + 7] = max(CLAMP[0], min(CLAMP[1], s8(ds[R + 7]))) & 0xFF', '        ds[R + 7] = min(CLAMP[1], s8(ds[R + 7])) & 0xFF'),
    ('        if w16(ds, R + 7) != w16(ds, R + 2):', '        if ds[R + 7] != ds[R + 2]:'),
    ('            if ds[R + 8] != ds[R + 1]:', '            if ds[R + 8] != ds[R + 3]:'),
    ('            if ds[R + 7] != ds[R]:\n                ds[R] =', '            if ds[R + 7] != ds[R + 2]:\n                ds[R] ='),
    ('            if BLOCKED[tile >> 3] & (1 << (tile & 7)):', '            if not BLOCKED[tile >> 3] & (1 << (tile & 7)):'),
    ('            if BLOCKED[tile >> 3] & (1 << (tile & 7)):', '            if BLOCKED[tile >> 3] & (1 << (7 - (tile & 7))):'),
    ('            tile = map_b[cell(ds[R], ds[R + 1])]', '            tile = map_a[cell(ds[R], ds[R + 1])]'),
    ('                put16(ds, R, w16(ds, R + 2))', '                put16(ds, R, w16(ds, R + 4))'),
    ("        ds[GLOBALS['wide']] = 0\n        ask('01E0'", "        ds[GLOBALS['wide']] = 1\n        ask('01E0'"),
    ("            for who in (ACTOR, GLOBALS['excluded']):", "            for who in (GLOBALS['excluded'], ACTOR):"),
    ("                ask('00D6', table2[2] << SHIFT)", "                ask('00D6', table2[1] << SHIFT)"),
    ("        ds[GLOBALS['start']] = 0\n        ds[GLOBALS['end']] = 0", "        ds[GLOBALS['end']] = 0"),
    ("        ds[GLOBALS['start']] = 0\n        ds[GLOBALS['end']] = 0", "        ds[GLOBALS['start']] = 0"),
    ("        ask('093F', ('ds', 0xCF56))", "        ask('093F', ('ds', 0xCF5A))"),
    ('            move_line(args[0])\n        ask(\'093F\'', '            move_line(0)\n        ask(\'093F\''),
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
