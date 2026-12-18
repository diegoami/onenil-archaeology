"""T289 (F284): the match engine's event helpers and set-up leaves `0AB9:1A18`, `1D89`, `1DB7`, `1DE2`, `1E28`, `2CB4`, `1D3A`, `1C1E`, `577F`, `4B14`, `5267`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t289_check", ROOT / "runs/T289/check.py")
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
    assert check.table_problems(model=mutated_model("SLOT = (11, 0)", "SLOT = (0, 11)")) != []


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('FACING_TILES = (0xEAE, 0xEAF)', 'FACING_TILES = (0xEAF, 0xEAE)'),
    ('FACING_TILES = (0xEAE, 0xEAF)', 'FACING_TILES = (0xEAE, 0xEB0)'),
    ('args[0] & 0xFF else FACING_TILES[0])\n        ds[RESET_FLAG] = 1', 'args[0] else FACING_TILES[0])\n        ds[RESET_FLAG] = 1'),
    ('        ds[RESET_FLAG] = 1', '        ds[RESET_FLAG] = 0'),
    ('SIDE_SPLIT = 12', 'SIDE_SPLIT = 13'),
    ('SLOT = (11, 0)', 'SLOT = (11, 1)'),
    ('COUNTERS = 0xD0D6', 'COUNTERS = 0xD0D7'),
    ('PLAYERS = 22', 'PLAYERS = 21'),
    ('SET_CODE = 6', 'SET_CODE = 5'),
    ('SEARCHED = 12', 'SEARCHED = 11'),
    ('SCENE_BYTE = 0x13', 'SCENE_BYTE = 0x12'),
    ('TEAM_SIZE = 0x3E', 'TEAM_SIZE = 0x3F'),
    ('TEAM_WORDS = 0xD6E4', 'TEAM_WORDS = 0xD6E6'),
    ('PLAYER_WORDS = 0xCF5C', 'PLAYER_WORDS = 0xCF5E'),
    ('TAKERS = 0xD0A4', 'TAKERS = 0xD0A5'),
    ('NEW_PHASE = 0x20', 'NEW_PHASE = 0x21'),
    ('        return slot(ds[SECONDARY]) if ds[SECONDARY] > 0 else 0', '        return slot(ds[SECONDARY]) if ds[SECONDARY] >= 0 else 0'),
    ('        return (b - 11) & 0xFF if b > 11 else b', '        return (b - 11) & 0xFF if b >= 11 else b'),
    ('        b = byte(index, 7)\n', '        b = byte(index, 6)\n'),
    ('        event(code, secondary(), slot(ds[ACTOR]), side_of_actor())', '        event(code, slot(ds[ACTOR]), secondary(), side_of_actor())'),
    ('        event(code, secondary(), slot(ds[ACTOR]), side_of_actor())', '        event(code, secondary(), slot(ds[ACTOR]), 1 - side_of_actor())'),
    ('        event(args[0], slot(ds[ACTOR]), secondary(), 0 if ds[SECONDARY] >= SIDE_SPLIT else 1)', '        event(args[0], slot(ds[ACTOR]), secondary(), 1 if ds[SECONDARY] >= SIDE_SPLIT else 0)'),
    ('        event(args[0], slot(ds[ACTOR]), secondary(), 0 if ds[SECONDARY] >= SIDE_SPLIT else 1)', '        event(args[0], slot(ds[ACTOR]), secondary(), 0 if ds[SECONDARY] > SIDE_SPLIT else 1)'),
    ('        event(args[0], slot(ds[ACTOR]), secondary(), 0 if ds[SECONDARY] >= SIDE_SPLIT else 1)', '        event(args[0], secondary(), slot(ds[ACTOR]), 0 if ds[SECONDARY] >= SIDE_SPLIT else 1)'),
    ('        event(args[0], 0, (rec[7] - 11) & 0xFF if rec[7] > 11 else rec[7], 1 if rec[7] < SIDE_SPLIT else 0)', '        event(args[0], 0, (rec[7] - 11) & 0xFF if rec[7] > 11 else rec[7], 1 if rec[7] <= SIDE_SPLIT else 0)'),
    ('        event(args[0], 0, (rec[7] - 11) & 0xFF if rec[7] > 11 else rec[7], 1 if rec[7] < SIDE_SPLIT else 0)', '        event(args[0], 0, (rec[7] - 11) & 0xFF if rec[7] > 12 else rec[7], 1 if rec[7] < SIDE_SPLIT else 0)'),
    ('        if ds[0xD0B9] == 0:\n            ds[(s8(args[0]) * 10', '        if ds[0xD0B9] != 0:\n            ds[(s8(args[0]) * 10'),
    ('s8(args[0]) * 10 + COUNTERS) & 0xFFFF] = (ds[(s8(args[0]) * 10 + COUNTERS) & 0xFFFF] + 1)', 's8(args[0]) * 10 + COUNTERS) & 0xFFFF] = (ds[(s8(args[0]) * 10 + COUNTERS) & 0xFFFF] + 2)'),
    ('ds[(s8(args[0]) * 10 + COUNTERS) & 0xFFFF] = (ds[', 'ds[((args[0] & 0xFF) * 10 + COUNTERS) & 0xFFFF] = (ds['),
    ('        if ds[ACTOR] > 0:\n            for _ in range(MAX_LOOPS):', '        if ds[ACTOR] >= 0:\n            for _ in range(MAX_LOOPS):'),
    ('                low, high = SLOT[side] + 2, SLOT[side] + 0xB', '                low, high = SLOT[side] + 1, SLOT[side] + 0xB'),
    ('                low, high = SLOT[side] + 2, SLOT[side] + 0xB', '                low, high = SLOT[side] + 2, SLOT[side] + 0xA'),
    ('                ds[ACTOR] = (v + 1 if s16(v + 1) <= high else v - high + low) & 0xFF', '                ds[ACTOR] = (v + 1 if s16(v + 1) < high else v - high + low) & 0xFF'),
    ('                ds[ACTOR] = (v + 1 if s16(v + 1) <= high else v - high + low) & 0xFF', '                ds[ACTOR] = (v + 1 if s16(v + 1) <= high else v - high + low + 1) & 0xFF'),
    ('                side = side_of_actor()\n                low', '                side = 1 - side_of_actor()\n                low'),
    ('            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[ACTOR] == i or ds[SECONDARY] == i or ask(', '            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[ACTOR] == i or ask('),
    ('            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[ACTOR] == i or ds[SECONDARY] == i or ask(', '            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[SECONDARY] == i or ask('),
    ('            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[ACTOR] == i or ds[SECONDARY] == i or ask(', '            if byte(i, SCENE_BYTE) == args[0] & 0xFF or ds[ACTOR] == i or ds[SECONDARY] == i or not ask('),
    ('        value = 1 if count == PLAYERS else 0', '        value = 1 if count >= PLAYERS - 1 else 0'),
    ('        side, k = s8(args[0]), args[1]', '        side, k = args[0] & 0xFF, args[1]'),
    ('        side, k = s8(args[0]), args[1]', '        side, k = s8(args[0]), args[1] & 0xFF if False else args[1] - 1'),
    ('        while i < SEARCHED and w16(teams, base + 2 * i - 2) != wanted:', '        while i < SEARCHED and w16(teams, base + 2 * i) != wanted:'),
    ('        wanted = w16(ds, PLAYER_WORDS + 10 * side + 2 * k)', '        wanted = w16(ds, PLAYER_WORDS + 10 * side + k)'),
    ('        ds[ACTOR] = rec[7]                    # `6F6E(rec)` (F278)', '        ds[ACTOR] = rec[6]                    # `6F6E(rec)` (F278)'),
    ('        ds[SECONDARY] = 0\n        ds[0xCF53] = 0', '        ds[0xCF53] = 0'),
    ('        ds[0xCF53] = 0\n        ds[0xCF54] = 0', '        ds[0xCF54] = 0'),
    ('        ds[0xCF54] = 0\n        ds[0xD0BB] = 0\n        goal_helper', '        ds[0xD0BB] = 0\n        goal_helper'),
    ('        put16(ds, 0xCF51, 0)\n        ds[SECONDARY] = 0', '        ds[SECONDARY] = 0'),
    ("        ask('21D7')\n        ds[0xD1C8] = 1", '        ds[0xD1C8] = 1'),
    ("        ds[0xD1C8] = 1\n        ask('293A'", "        ds[0xD1C8] = 0\n        ask('293A'"),
    ("        ds[0xD1C8] = 0\n    elif name == '5267':", "        ds[0xD1C8] = 1\n    elif name == '5267':"),
    ("        ask('293A', 'rec', ds[(TAKERS + side_of_actor()) & 0xFFFF])", "        ask('293A', 'rec', ds[(TAKERS + 1 - side_of_actor()) & 0xFFFF])"),
    ('SET_CODE if agree(i) and i not in (1, 12) else 0', 'SET_CODE if agree(i) else 0'),
    ('SET_CODE if agree(i) and i not in (1, 12) else 0', 'SET_CODE if not agree(i) and i not in (1, 12) else 0'),
    ('SET_CODE if agree(i) and i not in (1, 12) else 0', 'SET_CODE if agree(i) and i not in (1, 13) else 0'),
    ("        ask('4F95')", '        pass'),
    ('        return (1 if byte(index, 7) < SIDE_SPLIT else 0) == side_of_actor()', '        return (1 if byte(index, 7) <= SIDE_SPLIT else 0) == side_of_actor()'),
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
