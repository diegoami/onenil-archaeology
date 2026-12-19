"""T295 (F290): the match engine's action chain `0AB9:4AB1`, `40C3`, `4267`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t295_check", ROOT / "runs/T295/check.py")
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
    assert len(check.table_problems(raw=bytes([255, 2, 0, 0]))) == 2
    assert check.table_problems(model=mutated_model("SLOT = (11, 0)", "SLOT = (0, 11)")) != []
    assert check.table_problems(model=mutated_model("DIRECTION = (255, 1)", "DIRECTION = (1, 255)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('SPREAD = 0xA9C', 'SPREAD = 0xA9D'),
    ('SCORES = 0xD146', 'SCORES = 0xD148'),
    ('DRAWS = 0xD12A', 'DRAWS = 0xD12C'),
    ('SIDE_SPLIT = 12', 'SIDE_SPLIT = 13'),
    ('AIM_MODE = 6', 'AIM_MODE = 5'),
    ('GAMBLE = (5, 100)', 'GAMBLE = (5, 101)'),
    ('GAMBLE = (5, 100)', 'GAMBLE = (6, 100)'),
    ('RESET_ID, AGAIN_ID, STAGE_ID = 0xE, 0x21, 0xC', 'RESET_ID, AGAIN_ID, STAGE_ID = 0xF, 0x21, 0xC'),
    ('RESET_ID, AGAIN_ID, STAGE_ID = 0xE, 0x21, 0xC', 'RESET_ID, AGAIN_ID, STAGE_ID = 0xE, 0x22, 0xC'),
    ('RESET_ID, AGAIN_ID, STAGE_ID = 0xE, 0x21, 0xC', 'RESET_ID, AGAIN_ID, STAGE_ID = 0xE, 0x21, 0xD'),
    ('KEEPER_ID, FREE_ID = 0x41, 0xB', 'KEEPER_ID, FREE_ID = 0x42, 0xB'),
    ('KEEPER_ID, FREE_ID = 0x41, 0xB', 'KEEPER_ID, FREE_ID = 0x41, 0xC'),
    ('RAISE = 10', 'RAISE = 11'),
    ('BOX = (25, 5)', 'BOX = (24, 5)'),
    ('BOX = (25, 5)', 'BOX = (25, 6)'),
    ('REACH = 12', 'REACH = 13'),
    ('LIMIT = (2, 4, 28)', 'LIMIT = (3, 4, 28)'),
    ('LIMIT = (2, 4, 28)', 'LIMIT = (2, 4, 27)'),
    ('DRAW_BONUS = 2', 'DRAW_BONUS = 3'),
    ('POINT_WORD = 0xCF46', 'POINT_WORD = 0xCF48'),
    ('        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0', '        return 1 if rating > (r & 0xFFFF) else 0'),
    ('        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0', '        return 1 if s16(r) < 0 or rating >= (r & 0xFFFF) else 0'),
    ('        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0', '        return 1 if s16(r) < 0 or s16(rating) > s16(r) else 0'),
    ('        side = 1 if rec[7] < SIDE_SPLIT else 0\n        r = ask', '        side = 1 if ds[ACTOR] < SIDE_SPLIT else 0\n        r = ask'),
    ('        return in_box(point) if product < 0 else 0', '        return in_box(point) if product > 0 else 0'),
    ('        product = s16(s8(point >> 8) * facing(rec))', '        product = s16(s8(point & 0xFF) * facing(rec))'),
    ('        return 1 if abs(s8(point >> 8)) >= BOX[0] and abs(s8(point & 0xFF)) <= BOX[1] else 0', '        return 1 if abs(s8(point >> 8)) > BOX[0] and abs(s8(point & 0xFF)) <= BOX[1] else 0'),
    ('        return 1 if abs(s8(point >> 8)) >= BOX[0] and abs(s8(point & 0xFF)) <= BOX[1] else 0', '        return 1 if abs(s8(point >> 8)) >= BOX[0] and abs(s8(point & 0xFF)) < BOX[1] else 0'),
    ('        if abs(s8(r[1])) < reach:', '        if abs(s8(r[1])) <= reach:'),
    ('        limit = LIMIT[1] if abs(s8(r[1])) > LIMIT[2] else LIMIT[0]', '        limit = LIMIT[1] if abs(s8(r[1])) >= LIMIT[2] else LIMIT[0]'),
    ('        return 1 if abs(s8(r[0])) <= limit else 0', '        return 1 if abs(s8(r[0])) < limit else 0'),
    ('        reach = rows[ROW_BYTES * w16(r, 0xE) + PLAYERS_ROLE] + REACH', '        reach = rows[ROW_BYTES * w16(r, 0xC) + PLAYERS_ROLE] + REACH'),
    ('        parts = [word & 0xFF, word >> 8]', '        parts = [word >> 8, word & 0xFF]'),
    ("            draw = ask('0D01', ds[(SPREAD + s8(ds[GLOBALS['kick']])) & 0xFFFF]) + DRAW_BONUS", "            draw = ask('0D01', ds[(SPREAD + ds[GLOBALS['kick']]) & 0xFFFF]) + DRAW_BONUS"),
    ("        ds[GLOBALS['kick']] = 0\n        ds[GLOBALS['mode']] = 0", "        ds[GLOBALS['mode']] = 0"),
    ("        if goalkeeper(ds[ACTOR]):\n            return\n        ask('3B21', ('ds', at(ds[ACTOR])))", "        if goalkeeper(rec[7]):\n            return\n        ask('3B21', ('ds', at(ds[ACTOR])))"),
    ("        if ds[GLOBALS['kick']] == 0:\n            ask('0134', *GAMBLE)", "        if ds[GLOBALS['kick']] != 0:\n            ask('0134', *GAMBLE)"),
    ('            if beaten(AIM_MODE):\n                reset(rec)\n                helper(RESET_ID)\n                return', '            if beaten(AIM_MODE):\n                helper(RESET_ID)\n                return'),
    ("        elif toward(w16(ds, POINT_WORD)):\n            ask('3070', 'rec')", "        elif not toward(w16(ds, POINT_WORD)):\n            ask('3070', 'rec')"),
    ('        aim()\n        helper(RESET_ID)\n        helper(AGAIN_ID)', '        aim()\n        helper(AGAIN_ID)\n        helper(RESET_ID)'),
    ("        if ds[GLOBALS['wide']] == 0:\n            return 0", "        if ds[GLOBALS['wide']] != 0:\n            return 0"),
    ('        if not w16(rec, 0) == w16(ds, POINT_WORD) and w16(ds, at(ds[ACTOR])) != w16(rec, 0):', '        if not w16(rec, 0) == w16(ds, POINT_WORD) and w16(ds, at(ds[ACTOR])) == w16(rec, 0):'),
    ('        if not w16(rec, 0) == w16(ds, POINT_WORD) and w16(ds, at(ds[ACTOR])) != w16(rec, 0):', '        if w16(rec, 0) == w16(ds, POINT_WORD) and w16(ds, at(ds[ACTOR])) != w16(rec, 0):'),
    ("        if agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]) or close(rec):", "        if not agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]) or close(rec):"),
    ("        if agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]) or close(rec):", '        if agree(rec) or goalkeeper(ds[ACTOR]) or close(rec):'),
    ("        if agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]) or close(rec):", "        if agree(rec) or ds[GLOBALS['flag53']] or close(rec):"),
    ("        if agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]) or close(rec):", "        if agree(rec) or ds[GLOBALS['flag53']] or goalkeeper(ds[ACTOR]):"),
    ('        if s16(s8(rec[1]) * facing(rec)) > 0 and not beaten(AIM_MODE):', '        if s16(s8(rec[1]) * facing(rec)) >= 0 and not beaten(AIM_MODE):'),
    ('        if s16(s8(rec[1]) * facing(rec)) > 0 and not beaten(AIM_MODE):', '        if s16(s8(rec[1]) * facing(rec)) > 0 and beaten(AIM_MODE):'),
    ("        if ds[GLOBALS['chosen']] > 0:\n            ask('6DC0')", "        if ds[GLOBALS['chosen']] > 1:\n            ask('6DC0')"),
    ("        event(KEEPER_ID if ds[GLOBALS['kick']] else FREE_ID)", "        event(FREE_ID if ds[GLOBALS['kick']] else KEEPER_ID)"),
    ("        if ask('4180') & 0xFF or ask('4218') & 0xFF or ask('3102') & 0xFF or goalkeeper(ds[ACTOR]):", "        if ask('4218') & 0xFF or ask('4180') & 0xFF or ask('3102') & 0xFF or goalkeeper(ds[ACTOR]):"),
    ("        ask('3B21', 'rec')\n        if ds[GLOBALS['kick']] == 0:\n            helper(STAGE_ID)", "        if ds[GLOBALS['kick']] == 0:\n            helper(STAGE_ID)"),
    ("        if ds[GLOBALS['kick']] == 0:\n            helper(STAGE_ID)\n        else:", "        if ds[GLOBALS['kick']] != 0:\n            helper(STAGE_ID)\n        else:"),
    ('            slot = (slot - 11) & 0xFF if slot > 11 else slot\n', '            slot = (slot - 11) & 0xFF if slot >= 11 else slot\n'),
    ('            spot = (SCORES + 0x28 * side_of_actor() + 2 * slot) & 0xFFFF', '            spot = (SCORES + 0x28 * side_of_actor() + slot) & 0xFFFF'),
    ('            put16(ds, spot, w16(ds, spot) + RAISE)\n        return 1', '            put16(ds, spot, w16(ds, spot) + RAISE)\n        return 0'),
    ('        return (1 if r[7] < SIDE_SPLIT else 0) == side_of_actor()', '        return (1 if r[7] <= SIDE_SPLIT else 0) == side_of_actor()'),
    ('        return i == 1 or i == 12', '        return i == 1 or i == 13'),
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
