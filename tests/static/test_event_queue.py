"""T292 (F287): the match engine's event queue and scene set-up `0AB9:0F94`, `0F42`, `0E45`, `0D7E`, `4F95`, `0207`, `02D7`, `03BB`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t292_check", ROOT / "runs/T292/check.py")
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
    ('COUNT = 0x380', 'COUNT = 0x382'),
    ('LAST = 0x6A4', 'LAST = 0x6A3'),
    ('SIDE_COUNTS = 0xD1C0', 'SIDE_COUNTS = 0xD1C2'),
    ('WEIGHTS = 0x97A', 'WEIGHTS = 0x97B'),
    ('SCORES = 0xD146', 'SCORES = 0xD148'),
    ('TEAM_SIZE = 0x3E', 'TEAM_SIZE = 0x3D'),
    ('NEXT_FLAG = 0xFF', 'NEXT_FLAG = 0xFE'),
    ('ENTRY = 0xA52A, 6', 'ENTRY = 0xA52A, 7'),
    ('SHOWN = (0xD08A, 0xD09A)', 'SHOWN = (0xD08A, 0xD09B)'),
    ('MARK = (0x2A, 4)', 'MARK = (0x2B, 4)'),
    ('MARK = (0x2A, 4)', 'MARK = (0x2A, 5)'),
    ('ROLE_TABLE = 0x8716', 'ROLE_TABLE = 0x8717'),
    ('MODE_TABLES = (0x96C, 0x96E)', 'MODE_TABLES = (0x96E, 0x96C)'),
    ('CODE_BASE = 0x2F', 'CODE_BASE = 0x30'),
    ('DRAW = 10', 'DRAW = 9'),
    ('GOALKEEPER_BYTES, SIDE_BYTES = 0xD0CA, 0xD0C8', 'GOALKEEPER_BYTES, SIDE_BYTES = 0xD0C8, 0xD0CA'),
    ('LONG = (0x19, 10, 7)', 'LONG = (0x18, 10, 7)'),
    ('LONG = (0x19, 10, 7)', 'LONG = (0x19, 11, 7)'),
    ('LONG = (0x19, 10, 7)', 'LONG = (0x19, 10, 6)'),
    ('SHORT = (0x24, 5)', 'SHORT = (0x23, 5)'),
    ('SHORT = (0x24, 5)', 'SHORT = (0x24, 4)'),
    ('POINT = 0x0A', 'POINT = 0x0C'),
    ('PLAYERS = 22', 'PLAYERS = 21'),
    ('SIDE_SPLIT = 12', 'SIDE_SPLIT = 13'),
    ('        return n + 1 if n + 1 <= LAST else n + 1 - LAST', '        return n + 1 if n + 1 < LAST else n + 1 - LAST'),
    ('        return n + 1 if n + 1 <= LAST else n + 1 - LAST', '        return n + 1 if n + 1 <= LAST else n - LAST'),
    ('        if w16(ds, COUNT) != 0 and not current_differs(code, w8, w6, side):', '        if not current_differs(code, w8, w6, side):'),
    ('        if w16(ds, COUNT) != 0 and not current_differs(code, w8, w6, side):', '        if w16(ds, COUNT) != 0 and current_differs(code, w8, w6, side):'),
    ('        put16(ds, SIDE_COUNTS + 2 * s8(side), w16(ds, SIDE_COUNTS + 2 * s8(side)) + 1)', '        put16(ds, SIDE_COUNTS + 2 * (side & 0xFF), w16(ds, SIDE_COUNTS + 2 * s8(side)) + 1)'),
    ('        put16(ds, at_n + 1, team_word(side, w8))\n        put16(ds, at_n + 3, team_word(side, w6))', '        put16(ds, at_n + 1, team_word(side, w6))\n        put16(ds, at_n + 3, team_word(side, w8))'),
    ('        ds[at_n] = code & 0xFF\n', '        ds[at_n] = side & 0xFF\n'),
    ('        same = (code & 0xFF == ds[at_end] and', '        same = (code & 0xFF != ds[at_end] and'),
    (' and team_word(side, w8) == w16(ds, at_end + 1) and team_word(side, w6) == w16(ds, at_end + 3) and', ' and team_word(side, w8) == w16(ds, at_end + 3) and team_word(side, w6) == w16(ds, at_end + 1) and'),
    (' and side & 0xFF == ds[(at_end + 5) & 0xFFFF])', ' and True)'),
    ('        if w == 0:\n            return 0', '        if w == 1:\n            return 0'),
    ('        base = (w16(ds, TEAM_WORDS + 2 * s8(side)) * TEAM_SIZE - TEAM_SIZE) & 0xFFFF\n        return w16(teams, base + 2 * w - 2)', '        base = (w16(ds, TEAM_WORDS + 2 * (side & 1)) * TEAM_SIZE - TEAM_SIZE) & 0xFFFF\n        return w16(teams, base + 2 * w - 2)'),
    ('        weight = s8(ds[(WEIGHTS + s8(code)) & 0xFFFF])', '        weight = ds[(WEIGHTS + s8(code)) & 0xFFFF]'),
    ('        weight = s8(ds[(WEIGHTS + s8(code)) & 0xFFFF])', '        weight = s8(ds[(WEIGHTS + (code & 0xFF)) & 0xFFFF])'),
    ('        spot = (SCORES + 0x28 * s8(side) + 2 * w8) & 0xFFFF', '        spot = (SCORES + 0x28 * (side & 0xFF) + 2 * w8) & 0xFFFF'),
    ('        spot = (SCORES + 0x28 * s8(side) + 2 * w8) & 0xFFFF', '        spot = (SCORES + 0x28 * s8(side) + w8) & 0xFFFF'),
    ('        weigh(side, w8, code)\n        if append', '        if append'),
    ('        if append(side, w8, w6, code):\n            n = w16(ds, COUNT)', '        if not append(side, w8, w6, code):\n            n = w16(ds, COUNT)'),
    ('            for i in (n, n - 1, n - 2):', '            for i in (n, n - 1):'),
    ('            for i in (n, n - 1, n - 2):', '            for i in (n, n - 1, n - 2, n - 3):'),
    ("                if i > 0:\n                    ask('09BD', MARK[0], MARK[1] - (n - i), i)", "                if i >= 0:\n                    ask('09BD', MARK[0], MARK[1] - (n - i), i)"),
    ("                    ask('09BD', MARK[0], MARK[1] - (n - i), i)", "                    ask('09BD', MARK[0], MARK[1] - (n - i), n)"),
    ('        return ((s8(point & 0xFF) * d) & 0xFF) | (((s8(point >> 8) * d) & 0xFF) << 8)', '        return ((s8(point & 0xFF) * d) & 0xFF) | (((s8(point >> 8)) & 0xFF) << 8)'),
    ('        return ((s8(point & 0xFF) * d) & 0xFF) | (((s8(point >> 8) * d) & 0xFF) << 8)', '        return (((s8(point >> 8) * d) & 0xFF) << 8) | ((s8(point & 0xFF) * d) & 0xFF) | 1'),
    ('        return i == 1 or i == 12', '        return i == 1 or i == 13'),
    ('        return i == 1 or i == 12', '        return i == 1'),
    ('            r[:] = result[2]\n            return result[0] & 0xFF', '            return result[0] & 0xFF'),
    ('[w16(r, 0), w16(r, 2)], r, ds', '[w16(r, 2), w16(r, 0)], r, ds'),
    ('            turned = 1 if word > signed else 0', '            turned = 1 if word > (signed & 0xFFFF) else 0'),
    ('            turned = 1 if word > signed else 0', '            turned = 1 if word >= signed else 0'),
    ('            return ds[MODE_TABLES[1] + (below ^ turned)]', '            return ds[MODE_TABLES[1] + (below | turned)]'),
    ('            return ds[MODE_TABLES[0] + below]', '            return ds[MODE_TABLES[0] + 1 - below]'),
    ('            return (((local - 1) & 0xFFFF) % 11 + CODE_BASE) & 0xFF', '            return (((local - 1) & 0xFFFF) % 12 + CODE_BASE) & 0xFF'),
    ('        below = 1 if local < SIDE_SPLIT else 0', '        below = 1 if local <= SIDE_SPLIT else 0'),
    ('rows[8 * w16(ds, at(local) + 0xE) + 6]', 'rows[8 * w16(ds, at(local) + 0xC) + 6]'),
    ('rows[8 * w16(ds, at(local) + 0xE) + 6]', 'rows[8 * w16(ds, at(local) + 0xE) + 5]'),
    ('        side = 1 if r[7] < SIDE_SPLIT else 0\n        if goalkeeper(index):', '        side = 0 if r[7] < SIDE_SPLIT else 1\n        if goalkeeper(index):'),
    ('(ds[(GOALKEEPER_BYTES + side) & 0xFFFF] << 8) + 1)', '(ds[(GOALKEEPER_BYTES + side) & 0xFFFF] << 8) + 0)'),
    ('(ds[(SIDE_BYTES + side) & 0xFFFF] << 8) + scene(index, r))', '(ds[(SIDE_BYTES + side) & 0xFFFF] << 8) + scene(index, r) + 1)'),
    ("            ds[ACTOR] = (SLOT[side_of_actor()] + ask('0D01', DRAW) + 1) & 0xFF", "            ds[ACTOR] = (SLOT[side_of_actor()] + ask('0D01', DRAW)) & 0xFF"),
    ("            ds[ACTOR] = (SLOT[side_of_actor()] + ask('0D01', DRAW) + 1) & 0xFF", "            ds[ACTOR] = (SLOT[1 - side_of_actor()] + ask('0D01', DRAW) + 1) & 0xFF"),
    ('            put16(ds, at(ds[ACTOR]) + 8, turned_point(r, w16(r, POINT)))', '            put16(ds, at(ds[ACTOR]) + 9, turned_point(r, w16(r, POINT)))'),
    ('            ds[:] = out_ds\n', '            pass\n'),
    ('            put16(ds, here + 8, w16(ds, here))', '            put16(ds, here + 8, w16(ds, here + 2))'),
    ("        elif ask('0D3F') & 0xFF:\n            ds[here + 9]", "        elif not ask('0D3F') & 0xFF:\n            ds[here + 9]"),
    ("            ds[here + 9] = ((ask('0D01', LONG[0]) + LONG[1]) * facing(r)) & 0xFF", "            ds[here + 9] = ((ask('0D01', LONG[0]) + LONG[1])) & 0xFF"),
    ("            ds[here + 8] = (s8(DIRECTION[ask('0D3F') & 0xFF]) * LONG[2]) & 0xFF", "            ds[here + 8] = (s8(DIRECTION[ask('0D3F') & 0xFF]) + LONG[2]) & 0xFF"),
    ('            ds[here + 9] = (facing(r) * SHORT[0]) & 0xFF', '            ds[here + 9] = (SHORT[0]) & 0xFF'),
    ("            ds[here + 8] = (drawn * s8(DIRECTION[ask('0D3F') & 0xFF])) & 0xFF", "            ds[here + 8] = (drawn * s8(DIRECTION[1 - (ask('0D3F') & 0xFF)])) & 0xFF"),
    ("            drawn = ask('0D01', SHORT[1])\n", "            drawn = ask('0D01', SHORT[1]) + 1\n"),
    ('            r = record(i)\n            scene_word(r)', '            r = record(i)\n            scene_word(r if i != 22 else bytearray(32))'),
    ("        ds[:] = T286.rule('033E', [], b'', ds, rows, MAP, MAP, table2, {})[3]\n", '        pass\n'),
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
