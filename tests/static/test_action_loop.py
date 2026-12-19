"""T298 (F293): the match engine's action loop `0AB9:448C` and reaction `4BE5`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t298_check", ROOT / "runs/T298/check.py")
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
    assert len(check.table_problems(raw=bytes([255, 2, 2, 4]))) == 2
    assert check.table_problems(model=mutated_model("DIRECTION = (255, 1)", "DIRECTION = (1, 255)")) != []
    assert check.table_problems(model=mutated_model("LIMIT = (2, 4, 28)", "LIMIT = (4, 2, 28)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('DRAWS = 0xD12A', 'DRAWS = 0xD12C'),
    ('SIDE_SPLIT = 12', 'SIDE_SPLIT = 13'),
    ('TAKERS = (0xD0A4, 0xD0A2)', 'TAKERS = (0xD0A5, 0xD0A2)'),
    ('ID_TABLES = (0xAA0, 0xA9E)', 'ID_TABLES = (0xA9E, 0xAA0)'),
    ('OBLIQUE = (0x14, 3)', 'OBLIQUE = (0x15, 3)'),
    ('OBLIQUE = (0x14, 3)', 'OBLIQUE = (0x14, 4)'),
    ('KICK_DRAWS = (4, 0x19, 3)', 'KICK_DRAWS = (5, 0x19, 3)'),
    ('KICK_DRAWS = (4, 0x19, 3)', 'KICK_DRAWS = (4, 0x1A, 3)'),
    ('KICK_DRAWS = (4, 0x19, 3)', 'KICK_DRAWS = (4, 0x19, 4)'),
    ('ROLE_SLOT = 2', 'ROLE_SLOT = 3'),
    ('ROLE = 1', 'ROLE = 2'),
    ('LIMITS = (10, 5)', 'LIMITS = (11, 5)'),
    ('WORDS = (0xA, 0xF, 7)', 'WORDS = (0xB, 0xF, 7)'),
    ('WORDS = (0xA, 0xF, 7)', 'WORDS = (0xA, 0xE, 7)'),
    ('WORDS = (0xA, 0xF, 7)', 'WORDS = (0xA, 0xF, 8)'),
    ('LIMIT_DRAW = 4', 'LIMIT_DRAW = 3'),
    ('EVENTS = (0x19, 0x23, 0x22)', 'EVENTS = (0x1A, 0x23, 0x22)'),
    ('EVENTS = (0x19, 0x23, 0x22)', 'EVENTS = (0x19, 0x24, 0x22)'),
    ('EVENTS = (0x19, 0x23, 0x22)', 'EVENTS = (0x19, 0x23, 0x21)'),
    ('BOX = (25, 5)', 'BOX = (24, 5)'),
    ('BOX = (25, 5)', 'BOX = (25, 6)'),
    ('REACH = 12', 'REACH = 13'),
    ('LIMIT = (2, 4, 28)', 'LIMIT = (3, 4, 28)'),
    ('LIMIT = (2, 4, 28)', 'LIMIT = (2, 4, 27)'),
    ("        for stub in ('43D2', '3D66', '406A', '4267'):", "        for stub in ('3D66', '43D2', '406A', '4267'):"),
    ("        for stub in ('43D2', '3D66', '406A', '4267'):", "        for stub in ('43D2', '3D66', '406A'):"),
    ("        if goalkeeper(ds[ACTOR]) and ds[FLAG53] == 0:\n            ask('3977', 'rec')", "        if goalkeeper(ds[ACTOR]) or ds[FLAG53] == 0:\n            ask('3977', 'rec')"),
    ("        if goalkeeper(ds[ACTOR]) and ds[FLAG53] == 0:\n            ask('3977', 'rec')", "        if goalkeeper(ds[ACTOR]):\n            ask('3977', 'rec')"),
    ('        if not behind(rec) and agree(rec) and abs(s8(ds[POINT_Y])) > OBLIQUE[0] and abs(s8(ds[POINT])) > OBLIQUE[1]:', '        if behind(rec) and agree(rec) and abs(s8(ds[POINT_Y])) > OBLIQUE[0] and abs(s8(ds[POINT])) > OBLIQUE[1]:'),
    ('        if not behind(rec) and agree(rec) and abs(s8(ds[POINT_Y])) > OBLIQUE[0] and abs(s8(ds[POINT])) > OBLIQUE[1]:', '        if not behind(rec) and agree(rec) and abs(s8(ds[POINT])) > OBLIQUE[0] and abs(s8(ds[POINT_Y])) > OBLIQUE[1]:'),
    ('        if not behind(rec) and agree(rec) and abs(s8(ds[POINT_Y])) > OBLIQUE[0] and abs(s8(ds[POINT])) > OBLIQUE[1]:', '        if not behind(rec) and abs(s8(ds[POINT_Y])) > OBLIQUE[0] and abs(s8(ds[POINT])) > OBLIQUE[1]:'),
    ("            across = (facing(rec) & 0xFFFF) * (ask('0D01', KICK_DRAWS[0]) + KICK_DRAWS[1])", "            across = (ask('0D01', KICK_DRAWS[0]) + KICK_DRAWS[1])"),
    ('            rec[9] = across & 0xFF', '            rec[8] = across & 0xFF'),
    ('            rec[8] = (second - first) & 0xFF', '            rec[8] = (first - second) & 0xFF'),
    ('        elif ds[MODE] == 5 and w16(ds, STEP) > 0:', '        elif ds[MODE] == 5:'),
    ('        elif ds[MODE] == 5 and w16(ds, STEP) > 0:', '        elif ds[MODE] == 4 and w16(ds, STEP) > 0:'),
    ("            if ds[WIDE] == 0:\n                route = 'rest'", "            if ds[WIDE] != 0:\n                route = 'rest'"),
    ('                if ds[SECONDARY] != 0:\n                    slot', '                if ds[SECONDARY] == 0:\n                    slot'),
    ('                    if slot != ROLE_SLOT and rows[ROW_BYTES * w16(rec, 0xE) + PLAYERS_ROLE] != ROLE:', '                    if slot != ROLE_SLOT or rows[ROW_BYTES * w16(rec, 0xE) + PLAYERS_ROLE] != ROLE:'),
    ('                    if ds[FLAG53] == 0 and agree(rec):', '                    if ds[FLAG53] != 0 and agree(rec):'),
    ('                    if ds[FLAG53] == 0 and agree(rec):', '                    if ds[FLAG53] == 0 and not agree(rec):'),
    ("                    elif ask('4416') & 0xFF:\n                        route = 'point'", "                    elif not ask('4416') & 0xFF:\n                        route = 'point'"),
    ('ds[(TAKERS[1] + side_of(rec)) & 0xFFFF] == rec[7]:', 'ds[(TAKERS[1] + 1 - side_of(rec)) & 0xFFFF] == rec[7]:'),
    ("            if route == 'point':\n                put16(rec, 8, w16(ds, POINT))", "            if route == 'point':\n                put16(rec, 8, w16(ds, POINT + 2))"),
    ("        ask('35F8', 'rec')\n        if ds[FLAG53]:", "        ask('35F8', 'rec')\n        if not ds[FLAG53]:"),
    ('        if not agree(rec) and goalkeeper(ds[ACTOR]) and w16(ds, STEP) > 0:\n            return', '        if agree(rec) and goalkeeper(ds[ACTOR]) and w16(ds, STEP) > 0:\n            return'),
    ('        if not agree(rec) and goalkeeper(ds[ACTOR]) and w16(ds, STEP) > 0:\n            return', '        if not agree(rec) and goalkeeper(ds[ACTOR]):\n            return'),
    ('        if ds[WIDE] == 0 and ds[WIDE2] == 0:\n            return', '        if ds[WIDE] == 0 or ds[WIDE2] == 0:\n            return'),
    ('        distance = (abs(s16(w16(ds, POINT + 7))) + abs(s16(w16(ds, POINT + 9)))) * w16(ds, POINT + 0xB) & 0xFFFF', '        distance = (abs(s16(w16(ds, POINT + 7))) + abs(s16(w16(ds, POINT + 9)))) * w16(ds, POINT + 0xD) & 0xFFFF'),
    ('        distance = (abs(s16(w16(ds, POINT + 7))) + abs(s16(w16(ds, POINT + 9)))) * w16(ds, POINT + 0xB) & 0xFFFF', '        distance = (abs(s16(w16(ds, POINT + 7))) + (s16(w16(ds, POINT + 9)))) * w16(ds, POINT + 0xB) & 0xFFFF'),
    ('        local = 1 if distance > LIMITS[0] else 0', '        local = 1 if distance >= LIMITS[0] else 0'),
    ('            if local == 0 and beaten(WORDS[0]):', '            if local != 0 and beaten(WORDS[0]):'),
    ("                if toward(w16(ds, POINT), -1):\n                    ask('3070', 'rec')", "                if toward(w16(ds, POINT), 1):\n                    ask('3070', 'rec')"),
    ("                elif toward(w16(ds, POINT), 1):\n                    if not ask('4B4C') & 0xFF:", "                elif toward(w16(ds, POINT), 1):\n                    if ask('4B4C') & 0xFF:"),
    ('        if local != 0:\n            if beaten(WORDS[2]):', '        if local == 0:\n            if beaten(WORDS[2]):'),
    ("            if (beaten(WORDS[1]) and ask('0D1C', LIMIT_DRAW) & 0xFF) or agree(rec):", "            if (beaten(WORDS[1]) or ask('0D1C', LIMIT_DRAW) & 0xFF) or agree(rec):"),
    ("            if (beaten(WORDS[1]) and ask('0D1C', LIMIT_DRAW) & 0xFF) or agree(rec):", "            if (beaten(WORDS[1]) and ask('0D1C', LIMIT_DRAW) & 0xFF):"),
    ('                if agree(rec) and w16(ds, STEP) > 0 and ds[MODE] != 2:', '                if agree(rec) and w16(ds, STEP) > 0 and ds[MODE] != 3:'),
    ('                if agree(rec) and w16(ds, STEP) > 0 and ds[MODE] != 2:', '                if agree(rec) and ds[MODE] != 2:'),
    ("                    ask('2ED4', 'rec', ds[ID_TABLES[0] + agree(rec)])", "                    ask('2ED4', 'rec', ds[ID_TABLES[0] + 1 - agree(rec)])"),
    ('        if w16(ds, STEP) != 0 and not beaten_id():', '        if w16(ds, STEP) == 0 and not beaten_id():'),
    ('        return beaten(ds[ID_TABLES[1] + agree(rec)])', '        return beaten(ds[ID_TABLES[0] + agree(rec)])'),
    ('            event(EVENTS[0] if ds[ACTOR] == rec[7] else EVENTS[1])', '            event(EVENTS[1] if ds[ACTOR] == rec[7] else EVENTS[0])'),
    ('        reset(rec)\n\n    def beaten_id', '        pass\n\n    def beaten_id'),
    ('        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0', '        return 1 if rating > (r & 0xFFFF) else 0'),
    ('        return 1 if s16(r) < 0 or rating > (r & 0xFFFF) else 0', '        return 1 if s16(r) < 0 or rating >= (r & 0xFFFF) else 0'),
    ("        r = ask('0D01', w16(ds, DRAWS + 2 * side_of(rec)))", "        r = ask('0D01', w16(ds, DRAWS + 2 * side_of_actor()))"),
    ('        return in_box(point) if (product < 0 if sign < 0 else product > 0) else 0', '        return in_box(point) if (product > 0 if sign < 0 else product < 0) else 0'),
    ('        return 1 if side_of(r) == side_of_actor() else 0', '        return 1 if side_of(r) != side_of_actor() else 0'),
    ('        return 1 if s8(r[1]) * facing(r) < 0 else 0', '        return 1 if s8(r[1]) * facing(r) > 0 else 0'),
    ('        return i == 1 or i == 12', '        return i == 1 or i == 11'),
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
