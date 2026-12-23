"""T365 (F360): two routines of the match engine's side change, `0AB9:4EAA` and `53D7`: the listing, the tables, the rule against the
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
spec = importlib.util.spec_from_file_location("t365_check", ROOT / "runs/T365/check.py")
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
    ('ADOPTED, HUMAN, SHIFT = 0xD1CA, 0xD09F, 0xD0C4', 'ADOPTED, HUMAN, SHIFT = 0xD1CB, 0xD09F, 0xD0C4'),
    ('ADOPTED, HUMAN, SHIFT = 0xD1CA, 0xD09F, 0xD0C4', 'ADOPTED, HUMAN, SHIFT = 0xD1CA, 0xD0A0, 0xD0C4'),
    ('ADOPTED, HUMAN, SHIFT = 0xD1CA, 0xD09F, 0xD0C4', 'ADOPTED, HUMAN, SHIFT = 0xD1CA, 0xD09F, 0xD0C5'),
    ('RECORDS, RECORD = 0xCCEF, 0x19', 'RECORDS, RECORD = 0xCCF0, 0x19'),
    ('RECORDS, RECORD = 0xCCEF, 0x19', 'RECORDS, RECORD = 0xCCEF, 0x18'),
    ('SIDE, WORD_AT, FIRST, SECOND = 7, 8, 8, 9', 'SIDE, WORD_AT, FIRST, SECOND = 6, 8, 8, 9'),
    ('SIDE, WORD_AT, FIRST, SECOND = 7, 8, 8, 9', 'SIDE, WORD_AT, FIRST, SECOND = 7, 9, 8, 9'),
    ('SIDE, WORD_AT, FIRST, SECOND = 7, 8, 8, 9', 'SIDE, WORD_AT, FIRST, SECOND = 7, 8, 9, 9'),
    ('SIDE, WORD_AT, FIRST, SECOND = 7, 8, 8, 9', 'SIDE, WORD_AT, FIRST, SECOND = 7, 8, 8, 8'),
    ('PICK_ODDS = 0x10', 'PICK_ODDS = 0x11'),
    ('SIGNED = 0xA338', 'SIGNED = 0xA339'),
    ('FIVE, SIX = 5, 6', 'FIVE, SIX = 4, 6'),
    ('FIVE, SIX = 5, 6', 'FIVE, SIX = 5, 7'),
    ('LIMIT = 6', 'LIMIT = 7'),
    ('CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 1)', 'CLAMPS = (0xCF47, -0x25, 0x26), (0xCF46, -1, 1)'),
    ('CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 1)', 'CLAMPS = (0xCF47, -0x26, 0x27), (0xCF46, -1, 1)'),
    ('CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 1)', 'CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, 0, 1)'),
    ('CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 1)', 'CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 2)'),
    ('CLAMPS = (0xCF47, -0x26, 0x26), (0xCF46, -1, 1)', 'CLAMPS = (0xCF48, -0x26, 0x26), (0xCF46, -1, 1)'),
    ('SCREEN = 0xDD58', 'SCREEN = 0xDD59'),
    ('NOTICE_PLAIN, NOTICE_ADOPTED = 0x26, 0x27', 'NOTICE_PLAIN, NOTICE_ADOPTED = 0x27, 0x27'),
    ('NOTICE_PLAIN, NOTICE_ADOPTED = 0x26, 0x27', 'NOTICE_PLAIN, NOTICE_ADOPTED = 0x26, 0x26'),
    ('KINDS = (0x24, 0x25)', 'KINDS = (0x25, 0x24)'),
    ('FIRST_ROW = 0xD56', 'FIRST_ROW = 0xD57'),
    ('LOCK, FROZEN = 0xD0B9, 0xD0A1', 'LOCK, FROZEN = 0xD0BA, 0xD0A1'),
    ('LOCK, FROZEN = 0xD0B9, 0xD0A1', 'LOCK, FROZEN = 0xD0B9, 0xD0A2'),
    ('LAST = 0xD0B2', 'LAST = 0xD0B3'),
    ("        elif rec[SIDE] != ds[HUMAN]:", "        elif rec[SIDE] == ds[HUMAN]:"),
    ("            first = ds[(SHIFT + (1 if ask('1CD6') & 0xFF == 0 else 0)) & 0xFFFF]", "            first = ds[(SHIFT + (0 if ask('1CD6') & 0xFF == 0 else 1)) & 0xFFFF]"),
    ("            second = ds[(SHIFT + s8(ask('1CD6') & 0xFF)) & 0xFFFF]", "            second = ds[(SHIFT + (ask('1CD6') & 0xFF)) & 0xFFFF]"),
    ("            if second < first:", "            if second <= first:"),
    ("            if second < first:", "            if second > first:"),
    ("        elif ask('1F99', REC_SEG, REC_OFF) & 0xFF or ask('0D1C', PICK_ODDS) & 0xFF:", "        elif ask('1F99', REC_SEG, REC_OFF) & 0xFF and ask('0D1C', PICK_ODDS) & 0xFF:"),
    ("            step = FIVE * s8(ask('1ECC', REC_SEG, REC_OFF) & 0xFF)", "            step = FIVE * (ask('1ECC', REC_SEG, REC_OFF) & 0xFF)"),
    ("            if s8(rec[SECOND]) & 0xFFFF != step & 0xFFFF:", "            if rec[SECOND] & 0xFFFF != step & 0xFFFF:"),
    ("            elif abs(s8(rec[FIRST])) == LIMIT:", "            elif rec[FIRST] == LIMIT:"),
    ("(0 if s8(rec[FIRST]) >= 0 else 1)", "(0 if s8(rec[FIRST]) > 0 else 1)"),
    ("            ds[at] = max(low, min(high, s8(ds[at]))) & 0xFF", "            ds[at] = max(low, min(high, ds[at])) & 0xFF"),
    ("            side = 1 if ask('1CD6') & 0xFF == 0 else 0", "            side = 0 if ask('1CD6') & 0xFF == 0 else 1"),
    ("        ds[(SHIFT + s8(side)) & 0xFFFF] = (ds[(SHIFT + s8(side)) & 0xFFFF] + 1) & 0xFF\n        ask('02DF'", "        ds[(SHIFT + side) & 0xFFFF] = (ds[(SHIFT + side) & 0xFFFF] + 1) & 0xFF\n        ask('02DF'"),
    ("(1 if side == 0 else 0)) & 0xFFFF] + 1)) & 0xFFFF", "(0 if side == 0 else 1)) & 0xFFFF] + 1)) & 0xFFFF"),
    ("        ask('1E28', KINDS[0] if ask('0D3F') & 0xFF else KINDS[1], DS_SEG, other)", "        ask('1E28', KINDS[1] if ask('0D3F') & 0xFF else KINDS[0], DS_SEG, other)"),
    ("        elif ds[FROZEN] and not ask('6D83') & 0xFF:", "        elif ds[FROZEN] and ask('6D83') & 0xFF:"),
    ("            ds[(SHIFT + s8(side)) & 0xFFFF] = (ds[(SHIFT + s8(side)) & 0xFFFF] - 1) & 0xFF", "            ds[(SHIFT + s8(side)) & 0xFFFF] = (ds[(SHIFT + s8(side)) & 0xFFFF] - 2) & 0xFF"),
    ("            ask('5083', place, ds[HUMAN], u16(ds, LAST))", "            ask('5083', place, u16(ds, LAST), ds[HUMAN])"),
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
