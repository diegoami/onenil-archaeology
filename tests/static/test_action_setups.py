"""T274 (F269): the match engine's action set-ups `0AB9:2CCD`, `2ED4`, `2EEA`, `2EFE`, `2FAA`, `3070`, `3102`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t274_check", ROOT / "runs/T274/check.py")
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
    assert check.table_problems(model=mutated_model("RATING_ARG = (18, 20)", "RATING_ARG = (20, 18)")) != []
    assert check.table_problems(model=mutated_model("'rating': (19, 9)", "'rating': (19, 10)")) != []
    assert check.table_problems(model=mutated_model("'divisor': (6, 4)", "'divisor': (6, 5)")) != []
    assert check.table_problems(model=mutated_model("'mode': (11, 10)", "'mode': (11, 11)")) != []
    assert check.table_problems(model=mutated_model("'floor': (20, 30)", "'floor': (20, 31)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("ANNOUNCE = (0x18, 0x17)", "ANNOUNCE = (0x17, 0x18)"),
    ("LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}", "LOOSE = {'draw_keeper': 0x29, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}"),
    ("LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}", "LOOSE = {'draw_keeper': 0x28, 'spread': 9, 'base': 2, 'far': 0x32, 'near': 12}"),
    ("LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}", "LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 3, 'far': 0x32, 'near': 12}"),
    ("LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}", "LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x33, 'near': 12}"),
    ("LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 12}", "LOOSE = {'draw_keeper': 0x28, 'spread': 8, 'base': 2, 'far': 0x32, 'near': 13}"),
    ("LOOSE_ID = (0x16, 0x15)", "LOOSE_ID = (0x15, 0x16)"),
    ("KEEPERS = (1, 12)", "KEEPERS = (1, 13)"),
    ("SECOND_MODE = 2", "SECOND_MODE = 3"),
    ("WORD_D34 = 0xD34", "WORD_D34 = 0xD36"),
    ("COUNTERS = 0xD0D5", "COUNTERS = 0xD0D6"),
    ("BOX = (25, 5)", "BOX = (24, 5)"),
    ("BOX = (25, 5)", "BOX = (25, 4)"),
    ("if ds[GLOBALS['chosen']] == rec[7] and ask('0D3F') & 0xFF:", "if ds[GLOBALS['chosen']] != rec[7] and ask('0D3F') & 0xFF:"),
    ("if ds[GLOBALS['chosen']] == rec[7] and ask('0D3F') & 0xFF:", "if ds[GLOBALS['chosen']] == rec[7] or ask('0D3F') & 0xFF:"),
    ("            ds[GLOBALS['mark']] = 0\n            if mode != SECOND_MODE:", "            if mode != SECOND_MODE:"),
    ("            if mode != SECOND_MODE:\n                first = ask('0D3F') & 0xFF", "            if mode == SECOND_MODE:\n                first = ask('0D3F') & 0xFF"),
    ("ds[GLOBALS['x']] = (ds[GLOBALS['x']] + second - first) & 0xFF", "ds[GLOBALS['x']] = (ds[GLOBALS['x']] + first - second) & 0xFF"),
    ("            if ds[GLOBALS['quiet']]:\n                flag = 0", "            if not ds[GLOBALS['quiet']]:\n                flag = 0"),
    ("RATING_ARG[1 if mode == SECOND_MODE else 0]", "RATING_ARG[0 if mode == SECOND_MODE else 1]"),
    ("flag = 1 if (sub(T267, '1BD6', [RATING_ARG[1 if mode == SECOND_MODE else 0]], rec, bytes(16), ds, rows, queue) or ask('0D1C', 4) & 0xFF", "flag = 1 if (sub(T267, '1BD6', [RATING_ARG[1 if mode == SECOND_MODE else 0]], rec, bytes(16), ds, rows, queue) and ask('0D1C', 4) & 0xFF"),
    ("ask('0D1C', 4) & 0xFF\n                             or sub(T267, '1CEC'", "ask('0D1C', 5) & 0xFF\n                             or sub(T267, '1CEC'"),
    ("            ds[GLOBALS['flag']] = flag\n", "            ds[GLOBALS['flag']] = 1 - flag\n"),
    ("point = (((s8(where >> 8) * facing(rec)) & 0xFF) << 8) | ((s8(where) * facing(rec)) & 0xFF)", "point = (((s8(where >> 8) * facing(rec)) & 0xFF) << 8) | (s8(where) & 0xFF)"),
    ("point = (((s8(where >> 8) * facing(rec)) & 0xFF) << 8) | ((s8(where) * facing(rec)) & 0xFF)", "point = ((s8(where >> 8) & 0xFF) << 8) | ((s8(where) * facing(rec)) & 0xFF)"),
    ("            announce(identifier & 0xFF)\n", "            announce(identifier & 0x7F)\n"),
    ("            if not ds[GLOBALS['counted']]:", "            if ds[GLOBALS['counted']]:"),
    ("ds[COUNTERS + 10 * below(rec)] = (ds[COUNTERS + 10 * below(rec)] + 1) & 0xFF", "ds[COUNTERS + 10 * (1 - below(rec))] = (ds[COUNTERS + 10 * (1 - below(rec))] + 1) & 0xFF"),
    ("ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 4) or ask('0D1C', 3) & 0xFF else 0", "ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 3) or ask('0D1C', 3) & 0xFF else 0"),
    ("ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 4) or ask('0D1C', 3) & 0xFF else 0", "ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 4) and ask('0D1C', 3) & 0xFF else 0"),
    ("ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 4) or ask('0D1C', 3) & 0xFF else 0", "ds[GLOBALS['kick']] = 1 if (ask('0D3F') & 0xFF and mode == 4) or ask('0D1C', 2) & 0xFF else 0"),
    ("            if mode == SECOND_MODE:\n                ds[GLOBALS['kick']] = 1\n", "            if mode == SECOND_MODE:\n                ds[GLOBALS['kick']] = 0\n"),
    ("k = 1 if mode == 9 else 0", "k = 1 if mode == 10 else 0"),
    ("kick = max(floor, T267_s16(draw(rating // divisor)))", "kick = max(floor, draw(rating // divisor))"),
    ("kick = max(floor, T267_s16(draw(rating // divisor)))", "kick = max(floor, T267_s16(draw(rating // divisor - 1)))"),
    ("return (point + ((facing(rec) * kick) & 0xFF) * 256) & 0xFFFF", "return (point + ((facing(rec) * kick) & 0xFF)) & 0xFFFF"),
    ("setup(LONG['mode'][k], point)\n        ds[GLOBALS['kick']] = 1", "setup(LONG['mode'][k], point)\n        ds[GLOBALS['kick']] = 0"),
    ("        ds[GLOBALS['mark']] = 0\n        point = w16(ds, GLOBALS['x'])", "        point = w16(ds, GLOBALS['x'])"),
    ("if ask('0D3F') & 0xFF or rec[7] in KEEPERS:", "if ask('0D3F') & 0xFF and rec[7] in KEEPERS:"),
    ("if ask('0D3F') & 0xFF or rec[7] in KEEPERS:", "if rec[7] in KEEPERS:"),
    ("across = (sign(rec[0]) * LOOSE['near']) & 0xFF", "across = (sign(rec[1]) * LOOSE['near']) & 0xFF"),
    ("along = (sign(rec[1]) * draw(LOOSE['draw_keeper'])) & 0xFF", "along = (sign(rec[0]) * draw(LOOSE['draw_keeper'])) & 0xFF"),
    ("across = (sign(rec[0]) * (draw(LOOSE['spread']) + LOOSE['base'])) & 0xFF", "across = (sign(rec[0]) * (draw(LOOSE['spread']))) & 0xFF"),
    ("along = (sign(rec[1]) * LOOSE['far']) & 0xFF", "along = (sign(rec[0]) * LOOSE['far']) & 0xFF"),
    ("setup(mode, (along << 8) | across)", "setup(mode, (across << 8) | along)"),
    ("announce(LOOSE_ID[0 if mode == 0xB else 1])", "announce(LOOSE_ID[1 if mode == 0xB else 0])"),
    ("        if ask('0D3F') & 0xFF:\n            sub(Me, '2FAA', [0xB], rec, ds, rows, queue)", "        if not ask('0D3F') & 0xFF:\n            sub(Me, '2FAA', [0xB], rec, ds, rows, queue)"),
    ("sub(Me, '2FAA', [0xB], rec, ds, rows, queue)", "sub(Me, '2FAA', [0xA], rec, ds, rows, queue)"),
    ("sub(Me, '2EFE', [0xB], rec, ds, rows, queue)", "sub(Me, '2EFE', [9], rec, ds, rows, queue)"),
    ("        if in_box(actor_rec):", "        if not in_box(actor_rec):"),
    ("sub(Me, '2FAA', [9], bytes(rec), ds, rows, queue)", "sub(Me, '2FAA', [0xB], bytes(rec), ds, rows, queue)"),
    ("        elif ds[GLOBALS['kick']]:", "        elif not ds[GLOBALS['kick']]:"),
    ("ask('4B14', ('ds', ACTORS + STRIDE * ds[ACTOR]))", "ask('4B14', ('ds', ACTORS + STRIDE * ds[ACTOR] + 1))"),
    ("return s8(point >> 8) * facing(r) <= -BOX[0] and abs(s8(point)) <= BOX[1]", "return s8(point >> 8) * facing(r) >= BOX[0] and abs(s8(point)) <= BOX[1]"),
    ("return s8(point >> 8) * facing(r) <= -BOX[0] and abs(s8(point)) <= BOX[1]", "return s8(point >> 8) * facing(r) < -BOX[0] and abs(s8(point)) <= BOX[1]"),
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
