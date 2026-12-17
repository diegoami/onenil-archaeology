"""T269 (F264): five nested decision routines of the match engine (`0AB9:325F`, `340D`, `350C`, `3663`, `3846`): the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t269_check", ROOT / "runs/T269/check.py")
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
    assert check.table_problems(model=mutated_model("CATEGORY = (3, 2, 2, 1)", "CATEGORY = (3, 2, 1, 1)")) != []
    assert check.table_problems(model=mutated_model("THRESHOLD_STOP = (0, 60,", "THRESHOLD_STOP = (0, 61,")) != []
    assert check.table_problems(model=mutated_model("THRESHOLD_GO = (14, 0,", "THRESHOLD_GO = (13, 0,")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ("CATEGORY_NONE = 4", "CATEGORY_NONE = 3"),
    ("flag = 1 if role > 0xB else 1 if ask('1A4C', 'rec', 1) & 0xFF and below(rec) == actor_side() else 0", "flag = 1 if role > 0xC else 1 if ask('1A4C', 'rec', 1) & 0xFF and below(rec) == actor_side() else 0"),
    ("flag = 1 if role > 0xB else 1 if ask('1A4C', 'rec', 1) & 0xFF and below(rec) == actor_side() else 0", "flag = 1 if role > 0xB else 1 if ask('1A4C', 'rec', 1) & 0xFF or below(rec) == actor_side() else 0"),
    ("flag = 1 if role > 0xB else 1 if ask('1A4C', 'rec', 1) & 0xFF and below(rec) == actor_side() else 0", "flag = 1 if role > 0xB else 1 if ask('1A4C', 'rec', 1) & 0xFF and below(rec) != actor_side() else 0"),
    ("return CATEGORY[2 * (1 if role > 4 else 0) + flag]", "return CATEGORY[2 * (1 if role > 5 else 0) + flag]"),
    ("return CATEGORY[2 * (1 if role > 4 else 0) + flag]", "return CATEGORY[2 * (1 if role > 4 else 0)]"),
    ("if s8(rec[0xD]) < THRESHOLD_STOP[4 * x + first]:", "if s8(rec[0xD]) <= THRESHOLD_STOP[4 * x + first]:"),
    ("if s8(rec[0xD]) < THRESHOLD_STOP[4 * x + first]:", "if rec[0xD] < THRESHOLD_STOP[4 * x + first]:"),
    ("x = s8(ask('1A4C', 'rec', 7) & 0xFF)\n        value = 0\n        if s8(rec[0xD]) < ", "x = s8(ask('1A4C', 'rec', 6) & 0xFF)\n        value = 0\n        if s8(rec[0xD]) < "),
    ("value = 1 if reach(0) or ask('1A4C', 'rec', 1) & 0xFF or ask('0D3F') & 0xFF else 0", "value = 1 if reach(0) or ask('1A4C', 'rec', 1) & 0xFF else 0"),
    ("value = 1 if reach(0) or ask('1A4C', 'rec', 1) & 0xFF or ask('0D3F') & 0xFF else 0", "value = 1 if reach(0) and ask('1A4C', 'rec', 1) & 0xFF or ask('0D3F') & 0xFF else 0"),
    ("value = 1 if reach(0) or ask('1A4C', 'rec', 1) & 0xFF else 0", "value = 1 if reach(0) and ask('1A4C', 'rec', 1) & 0xFF else 0"),
    ("value = 1 if reach(0x1E) or ask('1A4C', 'rec', 7) & 0xFF else 0", "value = 1 if reach(0x1D) or ask('1A4C', 'rec', 7) & 0xFF else 0"),
    ("value = 1 if reach(0x1E) or ask('1A4C', 'rec', 7) & 0xFF else 0", "value = 1 if reach(0x1E) or ask('1A4C', 'rec', 1) & 0xFF else 0"),
    ("return 1 if s8(w16(ds, 0xCF46) >> 8) * facing(rec) > w + facing(rec) * s8(rec[1]) else 0", "return 1 if s8(w16(ds, 0xCF46) >> 8) * facing(rec) >= w + facing(rec) * s8(rec[1]) else 0"),
    ("return 1 if s8(w16(ds, 0xCF46) >> 8) * facing(rec) > w + facing(rec) * s8(rec[1]) else 0", "return 1 if s8(w16(ds, 0xCF46) >> 8) * facing(rec) > w + s8(rec[1]) else 0"),
    ("return 1 if w + s8(w16(ds, 0xCF46) >> 8) * facing(rec) < facing(rec) * s8(rec[1]) else 0", "return 1 if w + s8(w16(ds, 0xCF46) >> 8) * facing(rec) <= facing(rec) * s8(rec[1]) else 0"),
    ("if s8(rec[0xD]) > THRESHOLD_GO[8 * x + 4 * y + first]:", "if s8(rec[0xD]) >= THRESHOLD_GO[8 * x + 4 * y + first]:"),
    ("if s8(rec[0xD]) > THRESHOLD_GO[8 * x + 4 * y + first]:", "if rec[0xD] > THRESHOLD_GO[8 * x + 4 * y + first]:"),
    ("first = category()\n        y = s8(ask('1A4C', 'rec', 6) & 0xFF)\n        x = s8(ask('1A4C', 'rec', 5) & 0xFF)", "first = category()\n        y = s8(ask('1A4C', 'rec', 5) & 0xFF)\n        x = s8(ask('1A4C', 'rec', 6) & 0xFF)"),
    ("value = behind_reach(0xF)", "value = behind_reach(0xE)"),
    ("value = behind_reach(0)", "value = behind_reach(1)"),
    ("value = 1 if not reach(BOX_REACH) or (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2 or role_of(rec) == 1 else 0", "value = 1 if reach(BOX_REACH) or (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2 or role_of(rec) == 1 else 0"),
    ("value = 1 if not reach(BOX_REACH) or (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2 or role_of(rec) == 1 else 0", "value = 1 if not reach(BOX_REACH) or rec[7] == 2 or role_of(rec) == 1 else 0"),
    ("value = 1 if not reach(BOX_REACH) or (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2 or role_of(rec) == 1 else 0", "value = 1 if not reach(BOX_REACH) or (rec[7] - 0xB if rec[7] > 0xB else rec[7]) == 2 or role_of(rec) == 2 else 0"),
    ("BOX_REACH = 10", "BOX_REACH = 11"),
    ("TEAM_STRIDE = 0x3E", "TEAM_STRIDE = 0x3D"),
    ("base = TEAM_STRIDE * team - TEAM_STRIDE", "base = TEAM_STRIDE * team"),
    ("team = w16(ds, TEAM_WORDS + 2 * actor_side())", "team = w16(ds, TEAM_WORDS + 2 * (1 - actor_side()))"),
    ("frame[FRAME_LOW - 5] = 1 if w16(rec, 0x14) == 0 else 0", "frame[FRAME_LOW - 5] = 0"),
    ("if ask('4F89', player(i)) & 0xFF:\n                    continue\n                if sub('3399'", "if not ask('4F89', player(i)) & 0xFF:\n                    continue\n                if sub('3399'"),
    ("if sub('3399', [w16(ds, ACTORS + STRIDE * (SLOT[actor_side()] + i))]):", "if sub('3399', [w16(ds, ACTORS + STRIDE * (SLOT[actor_side()] + i + 1))]):"),
    ("put16(rec, 0x14, player(i))", "put16(rec, 0x14, i)"),
    ("FIRST, LAST = 2, 12", "FIRST, LAST = 1, 12"),
    ("FIRST, LAST = 2, 12", "FIRST, LAST = 2, 11"),
    ("if w16(rec, 0x14) == 0:\n            return 0", "if w16(rec, 0x14) == 0:\n            return 1"),
    ("put16(frame, FRAME_LOW - 4, slot)", "put16(frame, FRAME_LOW - 4, slot + 1)"),
    ("put16(frame, FRAME_LOW - 2, w16(ds, ACTORS + STRIDE * slot))", "put16(frame, FRAME_LOW - 2, w16(ds, ACTORS + STRIDE * slot + 2))"),
    ("if facing(mate) * s8(mate[1]) < 0:", "if facing(mate) * s8(mate[1]) <= 0:"),
    ("if facing(mate) * s8(mate[1]) < 0:", "if s8(mate[1]) < 0:"),
    ("n = 1\n", "n = 2\n"),
    ("BONUS_SHIFT = 4", "BONUS_SHIFT = 3"),
    ("if ask('1AE2', ('ds', ACTORS + STRIDE * slot), 0x10) > first:", "if ask('1AE2', ('ds', ACTORS + STRIDE * slot), 0x10) >= first:"),
    ("first = ask('1AE2', 'rec', 8)\n            if", "first = ask('1AE2', 'rec', 7)\n            if"),
    ("frame[FRAME_LOW - 1] = (frame[FRAME_LOW - 1] - facing(rec) * draw) & 0xFF", "frame[FRAME_LOW - 1] = (frame[FRAME_LOW - 1] + facing(rec) * draw) & 0xFF"),
    ("frame[FRAME_LOW - 1] = (frame[FRAME_LOW - 1] - facing(rec) * draw) & 0xFF", "frame[FRAME_LOW - 1] = (frame[FRAME_LOW - 1] - draw) & 0xFF"),
    ("        put16(rec, 0x14, 0)\n        return result", "        return result"),
    ("drawn = ask('0D1C', (0x21 - edge) & 0xFFFF) & 0xFF", "drawn = ask('0D1C', (0x20 - edge) & 0xFFFF) & 0xFF"),
    ("if drawn or role_of(rec) == 1 and not reach(BOX_REACH):", "if drawn or role_of(rec) == 1 and reach(BOX_REACH):"),
    ("if drawn or role_of(rec) == 1 and not reach(BOX_REACH):", "if drawn and role_of(rec) == 1 and not reach(BOX_REACH):"),
    ("if rec[7] in KEEPERS:\n                if ds[0xD0B8]:", "if rec[7] in KEEPERS:\n                if not ds[0xD0B8]:"),
    ("KEEPERS = (1, 12)", "KEEPERS = (1, 13)"),
    ("if near(spot) or ask('1A4C', 'rec', 1) & 0xFF and sub('3098', []):", "if near(spot) or ask('1A4C', 'rec', 1) & 0xFF or sub('3098', []):"),
    ("if near(spot) or ask('1A4C', 'rec', 1) & 0xFF and sub('3098', []):", "if near(spot) and ask('1A4C', 'rec', 1) & 0xFF and sub('3098', []):"),
    ("put16(rec, 8, spot)", "put16(rec, 8, spot + 1)"),
    ("NEAR = (33, 2)", "NEAR = (33, 3)"),
    ("NEAR = (33, 2)", "NEAR = (32, 2)"),
    ("if ds[0xD0B8] or ds[ACTOR] != w16(frame, FRAME_LOW - 4):", "if ds[0xD0B8] or ds[ACTOR] == w16(frame, FRAME_LOW - 4):"),
    ("if ds[0xD0B8] or ds[ACTOR] != w16(frame, FRAME_LOW - 4):", "if ds[ACTOR] != w16(frame, FRAME_LOW - 4):"),
    ("if edge & 0xFFFF ^ 0x8000 > ask('0D01', 6) ^ 0x8000:", "if edge & 0xFFFF ^ 0x8000 > ask('0D01', 5) ^ 0x8000:"),
    ("if edge & 0xFFFF ^ 0x8000 > ask('0D01', 6) ^ 0x8000:", "if edge & 0xFFFF ^ 0x8000 >= ask('0D01', 6) ^ 0x8000:"),
    ("if ask('1A4C', 'rec', 5) & 0xFF or facing(rec) * s8(frame[FRAME_LOW - 1]) < 0:", "if ask('1A4C', 'rec', 5) & 0xFF and facing(rec) * s8(frame[FRAME_LOW - 1]) < 0:"),
    ("if ask('1A4C', 'rec', 5) & 0xFF or facing(rec) * s8(frame[FRAME_LOW - 1]) < 0:", "if ask('1A4C', 'rec', 5) & 0xFF or facing(rec) * s8(frame[FRAME_LOW - 1]) > 0:"),
    ("put16(rec, 8, w16(frame, FRAME_LOW - 2))", "put16(rec, 8, w16(frame, FRAME_LOW - 4))"),
    ("            if frame[FRAME_LOW - 5]:\n                put16(rec, 0x14, 0)", "            if frame[FRAME_LOW - 4]:\n                put16(rec, 0x14, 0)"),
    ("            if frame[FRAME_LOW - 5]:\n                put16(rec, 0x14, 0)", "            if not frame[FRAME_LOW - 5]:\n                put16(rec, 0x14, 0)"),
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
