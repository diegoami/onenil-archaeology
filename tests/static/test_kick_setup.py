"""T271 (F266): the match engine's kick set-up `0AB9:2625` and its callers `2BC6`, `2C3D`, `2C84`, `2E53`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t271_check", ROOT / "runs/T271/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORD = json.loads(check.RECORD.read_text())


def small_cases():
    rng = random.Random(77)
    return [check.random_case(rng) for _ in range(600)] + [named[1:] for named in check.NAMED] + check.boundary_cases()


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
    assert check.table_problems(model=mutated_model("RATING_ARG = (24, 17,", "RATING_ARG = (24, 18,")) != []
    assert check.table_problems(model=mutated_model("KICK_FLAG = (5, 4)", "KICK_FLAG = (4, 5)")) != []
    assert check.table_problems(model=mutated_model("BEHIND_MODE = (6, 8)", "BEHIND_MODE = (8, 6)")) != []
    assert check.table_problems(model=mutated_model("SEARCH_ID = (15, 16)", "SEARCH_ID = (16, 15)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("NEAR_LENGTH = 0x14", "NEAR_LENGTH = 0x13"),
    ("FLOOR = 2", "FLOOR = 3"),
    ("SLOT_SHIFT = 5", "SLOT_SHIFT = 6"),
    ("LONG_KICK = 0x1E", "LONG_KICK = 0x1F"),
    ("MODES_RATED = (1, 4)", "MODES_RATED = (1, 5)"),
    ("MODES_RATED = (1, 4)", "MODES_RATED = (2, 4)"),
    ("ALONG, ACROSS = 25, 5", "ALONG, ACROSS = 24, 5"),
    ("SOUND = (1, 10)", "SOUND = (1, 9)"),
    ("KEEPERS = (1, 12)", "KEEPERS = (1, 13)"),
    ("rec[0x10] = 5", "rec[0x10] = 4"),
    ("ds[GLOBALS['flag']] = 1", "ds[GLOBALS['flag']] = 0"),
    ("ds[ACTOR] = rec[7]", "ds[ACTOR] = rec[0]"),
    ("dx = s8(point - get('x'))", "dx = s8(point + get('x'))"),
    ("dy = s8((point >> 8) - get('y'))", "dy = s8((point >> 8) - get('x'))"),
    ("if abs(dx) > abs(dy):", "if abs(dx) >= abs(dy):"),
    ("set16('step_x', two_way(1 if dx > 0 else 0))\n            set16('length', abs(dx))", "set16('step_x', two_way(0 if dx > 0 else 1))\n            set16('length', abs(dx))"),
    ("if abs(dy) >= abs(dx) // 2:", "if abs(dy) > abs(dx) // 2:"),
    ("set16('length', get16('length') + abs(dy))", "set16('length', get16('length') + abs(dx))"),
    ("if abs(dx) > 0 and abs(dx) >= abs(dy) // 2:", "if abs(dx) > 0 and abs(dx) > abs(dy) // 2:"),
    ("if abs(dx) > 0 and abs(dx) >= abs(dy) // 2:", "if abs(dx) >= abs(dy) // 2:"),
    ("set16('step_y', get16('step_y') << 1)", "set16('step_y', get16('step_y'))"),
    ("if get16('length') > NEAR_LENGTH:", "if get16('length') >= NEAR_LENGTH:"),
    ("elif rec[7] in KEEPERS and s8(w16(ds, GLOBALS['x']) >> 8) * facing(rec) <= -ALONG and abs(s8(w16(ds, GLOBALS['x']))) <= ACROSS:", "elif s8(w16(ds, GLOBALS['x']) >> 8) * facing(rec) <= -ALONG and abs(s8(w16(ds, GLOBALS['x']))) <= ACROSS:"),
    ("elif rec[7] in KEEPERS and s8(w16(ds, GLOBALS['x']) >> 8) * facing(rec) <= -ALONG and abs(s8(w16(ds, GLOBALS['x']))) <= ACROSS:", "elif rec[7] in KEEPERS and s8(w16(ds, GLOBALS['x']) >> 8) * facing(rec) >= ALONG and abs(s8(w16(ds, GLOBALS['x']))) <= ACROSS:"),
    ("ds[GLOBALS['mode']] = mode & 0xFF", "ds[GLOBALS['mode']] = mode + 1"),
    ("set16('length', max((get16('length') + 5) & 0xFFFF, ask('1AE2', 'rec', RATING_ARG[mode]) // 3))", "set16('length', max((get16('length') + 5) & 0xFFFF, ask('1AE2', 'rec', RATING_ARG[mode]) // 2))"),
    ("set16('length', max((get16('length') + 5) & 0xFFFF, ask('1AE2', 'rec', RATING_ARG[mode]) // 3))", "set16('length', max((get16('length') + 4) & 0xFFFF, ask('1AE2', 'rec', RATING_ARG[mode]) // 3))"),
    ("elif mode != 8 and get16('length') > 1 and", "elif get16('length') > 1 and"),
    ("elif mode != 8 and get16('length') > 1 and", "elif mode != 8 and get16('length') >= 1 and"),
    ("and ds[ACTOR] != get('mark') and", "and ds[ACTOR] == get('mark') and"),
    ("and not sub(T267, '1BD6', [RATING_ARG[mode]], rec, bytes(16), ds, rows, queue)[0]:", "and sub(T267, '1BD6', [RATING_ARG[mode]], rec, bytes(16), ds, rows, queue)[0]:"),
    ("            ds[GLOBALS['mark']] = 0\n            if rec[7] in KEEPERS:", "            if rec[7] in KEEPERS:"),
    ("            elif mode == 5:\n                set16('length', get16('length') + draw(get16('length') >> 1))", "            elif mode == 6:\n                set16('length', get16('length') + draw(get16('length') >> 1))"),
    ("set16('length', get16('length') + draw(get16('length') >> 1))", "set16('length', get16('length') - draw(get16('length') >> 1))"),
    ("elif ask('0D3F') & 0xFF or get('wild'):", "elif ask('0D3F') & 0xFF and get('wild'):"),
    ("set16('length', get16('length') - draw(get16('length') >> 1))", "set16('length', get16('length') - draw(get16('length')))"),
    ("elif get16('step_x') == 0:", "elif get16('step_y') == 0:"),
    ("set16('step_x', two_way(s8(ask('0D3F') & 0xFF)))\n                set16('step_y', get16('step_y') + two_way(1 if s16(get16('step_y')) > 0 else 0))", "set16('step_x', two_way(s8(ask('0D3F') & 0xFF)))\n                set16('step_y', get16('step_y') + two_way(0 if s16(get16('step_y')) > 0 else 1))"),
    ("elif abs(s16(get16('step_y'))) == 1:", "elif abs(s16(get16('step_y'))) == 2:"),
    ("        ds[GLOBALS['wild']] = 0\n", "        ds[GLOBALS['wild']] = ds[GLOBALS['wild']]\n"),
    ("length = max(FLOOR, get16('length') // (abs(s16(get16('step_y'))) + abs(s16(get16('step_x')))))", "length = max(FLOOR, get16('length') // (abs(s16(get16('step_y'))) + abs(s16(get16('step_x')))) + 1)"),
    ("length = max(FLOOR, get16('length') // (abs(s16(get16('step_y'))) + abs(s16(get16('step_x')))))", "length = max(FLOOR, get16('length') // abs(s16(get16('step_x'))))"),
    ("set16('aim_x', get16('x'))", "set16('aim_x', get16('y'))"),
    ("ds[GLOBALS['aim_y']] = (ds[GLOBALS['aim_y']] + s16(get16('step_y')) * length) & 0xFF", "ds[GLOBALS['aim_y']] = (ds[GLOBALS['aim_y']] + s16(get16('step_x')) * length) & 0xFF"),
    ("ds[GLOBALS['aim_x']] = (ds[GLOBALS['aim_x']] + s16(get16('step_x')) * length) & 0xFF", "ds[GLOBALS['aim_x']] = (ds[GLOBALS['aim_x']] - s16(get16('step_x')) * length) & 0xFF"),
    ("sub(T270, '2505', rec, bytes(18), ds, queue)", "pass"),
    ("kick = max(LONG_KICK, s16(draw(ask('1AE2', 'rec', 4) >> 2)))", "kick = max(LONG_KICK, s16(draw(ask('1AE2', 'rec', 4) >> 1)))"),
    ("kick = max(LONG_KICK, s16(draw(ask('1AE2', 'rec', 4) >> 2)))", "kick = max(LONG_KICK, draw(ask('1AE2', 'rec', 4) >> 2))"),
    ("point = (point + ((facing(rec) * kick) & 0xFF) * 256) & 0xFFFF", "point = (point + ((facing(rec) * kick) & 0xFF)) & 0xFFFF"),
    ("point = (point + ((facing(rec) * kick) & 0xFF) * 256) & 0xFFFF", "point = (point + ((kick) & 0xFF) * 256) & 0xFFFF"),
    ("        ds[GLOBALS['mark']] = 0xFF\n        setup(10, point)\n        ds[GLOBALS['kick']] = 1", "        ds[GLOBALS['mark']] = 0xFF\n        setup(9, point)\n        ds[GLOBALS['kick']] = 1"),
    ("        ds[GLOBALS['kick']] = 1\n        ask('1DB7', KICK_FLAG[1 if get('mark') == 0 else 0])", "        ds[GLOBALS['kick']] = 0\n        ask('1DB7', KICK_FLAG[1 if get('mark') == 0 else 0])"),
    ("ask('1DB7', KICK_FLAG[1 if get('mark') == 0 else 0])", "ask('1DB7', KICK_FLAG[0 if get('mark') == 0 else 1])"),
    ("ds[GLOBALS['mark']] = args[0] & 0xFF", "ds[GLOBALS['mark']] = args[0] + 1"),
    ("point = w16(ds, ACTORS + STRIDE * args[0])", "point = w16(ds, ACTORS + STRIDE * args[0] + 1)"),
    ("setup(BEHIND_MODE[1 if facing(rec) * s8(rec[1]) < 0 else 0], point)", "setup(BEHIND_MODE[1 if facing(rec) * s8(rec[1]) <= 0 else 0], point)"),
    ("setup(BEHIND_MODE[1 if facing(rec) * s8(rec[1]) < 0 else 0], point)", "setup(BEHIND_MODE[0 if facing(rec) * s8(rec[1]) < 0 else 1], point)"),
    ("        ask('1DB7', 3)\n", "        ask('1DB7', 2)\n"),
    ("        if get('chosen'):\n            ask('6DC0')", "        if not get('chosen'):\n            ask('6DC0')"),
    ("        elif ask('0D3F') & 0xFF:\n            long_kick()", "        elif not ask('0D3F') & 0xFF:\n            long_kick()"),
    ("local = w16(sub(T267, '2DB4', [rec[7]], rec, bytes(16), ds, rows, queue)[1], 0)", "local = w16(sub(T267, '2DB4', [rec[7]], rec, bytes(16), ds, rows, queue)[1], 2)"),
    ("local = (local & 0xFF00) | ((local + SLOT_SHIFT if s8(rec[0]) < 0 else local - SLOT_SHIFT) & 0xFF)", "local = (local & 0xFF00) | ((local - SLOT_SHIFT if s8(rec[0]) < 0 else local + SLOT_SHIFT) & 0xFF)"),
    ("            setup(5, local)\n", "            setup(6, local)\n"),
    ("ask('1DB7', SEARCH_ID[1 if get('mark') == 0 else 0])", "ask('1DB7', SEARCH_ID[0 if get('mark') == 0 else 1])"),
    ("ds[GLOBALS['kick']] = 1 if ask('0D1C', 8) & 0xFF == 0 else 0", "ds[GLOBALS['kick']] = 1 if ask('0D1C', 8) & 0xFF != 0 else 0"),
    ("ds[GLOBALS['kick']] = 1 if ask('0D1C', 8) & 0xFF == 0 else 0", "ds[GLOBALS['kick']] = 1 if ask('0D1C', 7) & 0xFF == 0 else 0"),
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
