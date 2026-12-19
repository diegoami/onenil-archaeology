"""T301 (F296): the match engine's post-match rating update `1998:0F06`, `10CA`, `0F7E`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t301_check", ROOT / "runs/T301/check.py")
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


def test_no_table_is_pinned():
    assert check.table_problems() == []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('TEAM_WORDS = (0xD6E4, 0xD6E6)', 'TEAM_WORDS = (0xD6E6, 0xD6E4)'),
    ('TEAM_SIZE = 0x3E', 'TEAM_SIZE = 0x3D'),
    ('FIRST, SIDE_PLAYERS, ALL_PLAYERS = 1, 11, 20', 'FIRST, SIDE_PLAYERS, ALL_PLAYERS = 2, 11, 20'),
    ('FIRST, SIDE_PLAYERS, ALL_PLAYERS = 1, 11, 20', 'FIRST, SIDE_PLAYERS, ALL_PLAYERS = 1, 10, 20'),
    ('FIRST, SIDE_PLAYERS, ALL_PLAYERS = 1, 11, 20', 'FIRST, SIDE_PLAYERS, ALL_PLAYERS = 1, 11, 19'),
    ('ROW_BYTES, ROW15 = 8, 15', 'ROW_BYTES, ROW15 = 8, 16'),
    ('FLAGS_BYTE, FLAG_BIT = 0xB, 3', 'FLAGS_BYTE, FLAG_BIT = 0xC, 3'),
    ('FLAGS_BYTE, FLAG_BIT = 0xB, 3', 'FLAGS_BYTE, FLAG_BIT = 0xB, 4'),
    ('BENCH = 12', 'BENCH = 13'),
    ('STARTER_BYTE = 7', 'STARTER_BYTE = 6'),
    ('OFFERED = 0xD0C4', 'OFFERED = 0xD0C5'),
    ('SCORES = 0xD146', 'SCORES = 0xD148'),
    ('OFFSET = 0x37', 'OFFSET = 0x38'),
    ('WRAP = (0x1388, 0x2710)', 'WRAP = (0x1389, 0x2710)'),
    ('WRAP = (0x1388, 0x2710)', 'WRAP = (0x1388, 0x2711)'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-49, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-50, -4), (1, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (81, 0), (150, 1), (300, 2))'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (149, 1), (300, 2))'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (301, 2))'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-50, -4), (0, -3), (19, -2), (40, -1), (80, 0), (150, 1), (300, 2))'),
    ('CLASSES = ((-50, -4), (0, -3), (20, -2), (40, -1), (80, 0), (150, 1), (300, 2))', 'CLASSES = ((-50, -4), (0, -3), (20, -2), (41, -1), (80, 0), (150, 1), (300, 2))'),
    ('LAST_CLASS = 3', 'LAST_CLASS = 2'),
    ('RATING_BYTE = 6', 'RATING_BYTE = 5'),
    ('            adjust(player(d, i), b, abs(s16(b)) & 0xFFFF)\n            adjust(player(c, i), a, abs(s16(a)) & 0xFFFF)', '            adjust(player(d, i), a, abs(s16(a)) & 0xFFFF)\n            adjust(player(c, i), b, abs(s16(b)) & 0xFFFF)'),
    ('            adjust(player(d, i), b, abs(s16(b)) & 0xFFFF)\n            adjust(player(c, i), a, abs(s16(a)) & 0xFFFF)', '            adjust(player(c, i), a, abs(s16(a)) & 0xFFFF)\n            adjust(player(d, i), b, abs(s16(b)) & 0xFFFF)'),
    ('            adjust(player(d, i), b, abs(s16(b)) & 0xFFFF)', '            adjust(player(d, i), b, abs(s16(b) + 1) & 0xFFFF)'),
    ('            adjust(player(c, i), a, abs(s16(a)) & 0xFFFF)', '            adjust(player(c, i), a, abs(a) & 0xFFFF)'),
    ('            update(player(d, i), i)', '            update(player(d, i), i + 1)'),
    ('        if who == 0:\n            return', '        if who == 1:\n            return'),
    ('        if position >= BENCH and not (rows15[who * ROW15 + FLAGS_BYTE] >> (FLAG_BIT - 1)) & 1:', '        if position > BENCH and not (rows15[who * ROW15 + FLAGS_BYTE] >> (FLAG_BIT - 1)) & 1:'),
    ('        if position >= BENCH and not (rows15[who * ROW15 + FLAGS_BYTE] >> (FLAG_BIT - 1)) & 1:', '        if position >= BENCH and (rows15[who * ROW15 + FLAGS_BYTE] >> (FLAG_BIT - 1)) & 1:'),
    ('        if rows[row + STARTER_BYTE] == 0:', '        if rows[row + STARTER_BYTE] != 0:'),
    ('            side = 1 if rows[row] == w16(ds, TEAM_WORDS[0]) else 0\n            if ds[(OFFERED + side) & 0xFFFF] == 0:', '            side = 1 if rows[row] == w16(ds, TEAM_WORDS[1]) else 0\n            if ds[(OFFERED + side) & 0xFFFF] == 0:'),
    ('            if ds[(OFFERED + side) & 0xFFFF] == 0:\n                value = FIXED', '            if ds[(OFFERED + side) & 0xFFFF] != 0:\n                value = FIXED'),
    ('            side = 1 if rows[row] == w16(ds, TEAM_WORDS[1]) else 0\n            value = s16', '            side = 0 if rows[row] == w16(ds, TEAM_WORDS[1]) else 1\n            value = s16'),
    ('            side = 1 if rows[row] == w16(ds, TEAM_WORDS[1]) else 0\n            value = s16', '            side = 1 if rows[row] == w16(ds, TEAM_WORDS[0]) else 0\n            value = s16'),
    ('            value = s16(w16(ds, SCORES + 40 * side + 2 * position) - OFFSET)', '            value = s16(w16(ds, SCORES + 40 * side + position) - OFFSET)'),
    ('            value = s16(w16(ds, SCORES + 40 * side + 2 * position) - OFFSET)', '            value = s16(w16(ds, SCORES + 42 * side + 2 * position) - OFFSET)'),
    ('        if value > WRAP[0]:', '        if value >= WRAP[0]:'),
    ('            if value < limit:', '            if value <= limit:'),
    ('        total = s8(rows15[who * ROW15 + RATING_BYTE]) + step + T266.step(rows15, who)', '        total = s8(rows15[who * ROW15 + RATING_BYTE]) + step'),
    ('        total = s8(rows15[who * ROW15 + RATING_BYTE]) + step + T266.step(rows15, who)', '        total = s8(rows15[who * ROW15 + RATING_BYTE]) - step + T266.step(rows15, who)'),
    ('        rows15[who * ROW15 + RATING_BYTE] = T266.clamp(total) & 0xFF', '        rows15[who * ROW15 + RATING_BYTE] = total & 0xFF'),
    ('        return w16(teams, (team * TEAM_SIZE + 2 * position - 0x40) & 0xFFFF)', '        return w16(teams, (team * TEAM_SIZE + 2 * position - 0x3E) & 0xFFFF)'),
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
