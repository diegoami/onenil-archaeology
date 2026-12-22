"""T361 (F356): the match engine's per-player action mark `0AB9:293A`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t361_check", ROOT / "runs/T361/check.py")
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


# ---------------------------------------------------------------- the rule against the machine code

def test_the_rule_equals_the_machine_code():
    assert check.comparison_problems() == []


def test_the_named_calls_hold():
    assert check.named_problems() == []


MUTANTS = [     # (a piece of the model's source, its replacement): each is a wrong reading, and each must be found
    ('RECORDS, RECORD = 0xCCEF, 0x19', 'RECORDS, RECORD = 0xCCF0, 0x19'),
    ('RECORDS, RECORD = 0xCCEF, 0x19', 'RECORDS, RECORD = 0xCCEF, 0x18'),
    ('MARK_AT, OWNER_AT, STATE_AT = 0, 0xE, 0x13', 'MARK_AT, OWNER_AT, STATE_AT = 1, 0xE, 0x13'),
    ('MARK_AT, OWNER_AT, STATE_AT = 0, 0xE, 0x13', 'MARK_AT, OWNER_AT, STATE_AT = 0, 0xF, 0x13'),
    ('MARK_AT, OWNER_AT, STATE_AT = 0, 0xE, 0x13', 'MARK_AT, OWNER_AT, STATE_AT = 0, 0xE, 0x12'),
    ('FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD09F, 0xD0BB', 'FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A0, 0xD0A0, 0xD09F, 0xD0BB'),
    ('FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD09F, 0xD0BB', 'FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A1, 0xD09F, 0xD0BB'),
    ('FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD09F, 0xD0BB', 'FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD0A0, 0xD0BB'),
    ('FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD09F, 0xD0BB', 'FROZEN, LAST, HUMAN, MATCH_STATE = 0xD0A1, 0xD0A0, 0xD09F, 0xD0BC'),
    ('ROW, ROW_AT = 8, 6', 'ROW, ROW_AT = 8, 5'),
    ('ROW, ROW_AT = 8, 6', 'ROW, ROW_AT = 7, 6'),
    ('SIGNED = 0xA338', 'SIGNED = 0xA339'),
    ('KEEPING, HOLDS = 0xCF54, 0xD1C8', 'KEEPING, HOLDS = 0xCF55, 0xD1C8'),
    ('KEEPING, HOLDS = 0xCF54, 0xD1C8', 'KEEPING, HOLDS = 0xCF54, 0xD1C9'),
    ('KIND_HELD, KIND_FREE = 0xB, 6', 'KIND_HELD, KIND_FREE = 0xB, 7'),
    ('KIND_HELD, KIND_FREE = 0xB, 6', 'KIND_HELD, KIND_FREE = 0xC, 6'),
    ('PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF4F, 0xCF51', 'PLACED, PUSH, STEP, SCALE = 0xCF47, 0xCF4D, 0xCF4F, 0xCF51'),
    ('PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF4F, 0xCF51', 'PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4E, 0xCF4F, 0xCF51'),
    ('PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF4F, 0xCF51', 'PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF50, 0xCF51'),
    ('PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF4F, 0xCF51', 'PLACED, PUSH, STEP, SCALE = 0xCF46, 0xCF4D, 0xCF4F, 0xCF52'),
    ('AFTER = 0xD0A6', 'AFTER = 0xD0A7'),
    ('LINE_A, LINE_B = 0xA22, 0xA24', 'LINE_A, LINE_B = 0xA23, 0xA24'),
    ('LINE_A, LINE_B = 0xA22, 0xA24', 'LINE_A, LINE_B = 0xA22, 0xA25'),
    ('HALF, QUARTER, THIRD = 2, 4, 3', 'HALF, QUARTER, THIRD = 3, 4, 3'),
    ('HALF, QUARTER, THIRD = 2, 4, 3', 'HALF, QUARTER, THIRD = 2, 5, 3'),
    ('HALF, QUARTER, THIRD = 2, 4, 3', 'HALF, QUARTER, THIRD = 2, 4, 4'),
    ('ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x14, 0xA', 'ABS_LIMIT, SWING, NEAR, FAR = 0x1A, 8, 0x14, 0xA'),
    ('ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x14, 0xA', 'ABS_LIMIT, SWING, NEAR, FAR = 0x19, 9, 0x14, 0xA'),
    ('ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x14, 0xA', 'ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x15, 0xA'),
    ('ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x14, 0xA', 'ABS_LIMIT, SWING, NEAR, FAR = 0x19, 8, 0x14, 0xB'),
    ('LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 8, 9', 'LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 4, 0xA, 8, 9'),
    ('LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 8, 9', 'LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xB, 8, 9'),
    ('LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 8, 9', 'LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 7, 9'),
    ('LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 8, 9', 'LINE_LOST, LINE_KEPT, LINE_PLAIN, LINE_MATCH = 3, 0xA, 8, 10'),
    ('STATE_LOST, STATE_MATCH = 8, 7', 'STATE_LOST, STATE_MATCH = 7, 7'),
    ('STATE_LOST, STATE_MATCH = 8, 7', 'STATE_LOST, STATE_MATCH = 8, 8'),
    ('MIN_SCALE = 2', 'MIN_SCALE = 3'),
    ("    if ask('20F5', mark, DS_SEG, me) & 0xFF:", "    if ask('20F5', mark, DS_SEG, me):"),
    ("    mine = rec[7] == i", "    mine = rec[7] != i"),
    ("        scale = (ask('19A0') + 1) & 0xFFFF", "        scale = ask('19A0') & 0xFFFF"),
    ("    elif abs(s8(mark >> 8)) < ABS_LIMIT:", "    elif abs(s8(mark >> 8)) <= ABS_LIMIT:"),
    ("    ds[LAST] = i & 0xFF", "    ds[LAST] = i + 1 & 0xFF"),
    ("    ask('2625', mark, KIND_HELD if ds[HOLDS] else KIND_FREE, REC_SEG, REC_OFF)", "    ask('2625', mark, KIND_FREE if ds[HOLDS] else KIND_HELD, REC_SEG, REC_OFF)"),
    ("    if mine and u16(ds, STEP) != 0 and ask('0D1C', 3) & 0xFF:", "    if mine and u16(ds, STEP) != 0 and ask('0D1C', 3):"),
    ("        if u16(ds, SCALE) > MIN_SCALE:", "        if u16(ds, SCALE) >= MIN_SCALE:"),
    ("            put16(ds, SCALE, u16(ds, SCALE) // THIRD)", "            put16(ds, SCALE, u16(ds, SCALE) // HALF)"),
    ("        put16(ds, PUSH, s8(ds[(SIGNED + s8(ask('0D3F') & 0xFF)) & 0xFFFF]))", "        put16(ds, PUSH, ds[(SIGNED + s8(ask('0D3F') & 0xFF)) & 0xFFFF])"),
    ("        second = adjust(u16(ds, PLACED))\n        if not", "        second = adjust(u16(ds, AFTER))\n        if not"),
    ("        if not ask('084B', second) & 0xFF and ask('1BD6', 0xE, REC_SEG, REC_OFF) & 0xFF:", "        if not ask('084B', second) & 0xFF or ask('1BD6', 0xE, REC_SEG, REC_OFF) & 0xFF:"),
    ("            if abs(s8(second & 0xFF)) > SWING:", "            if abs(s8(second & 0xFF)) >= SWING:"),
    ("    ds[KEEPING] = 1 if far > NEAR or", "    ds[KEEPING] = 1 if far >= NEAR or"),
    ("(ds[LAST] != ds[HUMAN] and ask('0B3F', DS_SEG, PLACED) > FAR and ask('0D3F') & 0xFF)", "(ds[LAST] != ds[HUMAN] and ask('0B3F', DS_SEG, PLACED) >= FAR and ask('0D3F') & 0xFF)"),
    ("    if ds[LAST] == 0:", "    if ds[LAST] != 0:"),
    ("    elif ds[LAST] == ds[HUMAN]:", "    elif ds[LAST] != ds[HUMAN]:"),
    ("    elif ds[KEEPING]:", "    elif not ds[KEEPING]:"),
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
