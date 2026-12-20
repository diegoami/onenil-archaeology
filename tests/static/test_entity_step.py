"""T347 (F342): the entity's step `0AB9:7423` of the watched engine: the listing, the call site, the rule against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t347_check", ROOT / "runs/T347/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_site_is_the_stated_one():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'7423': (r'call 0x7423\b', [])})
    bad = [(f, a, 'nop' if i == 9 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ('x = (rec[0] + rec[7]) & 0xFF', 'x = (rec[0] + rec[9]) & 0xFF'),
    ('y = (rec[1] + rec[9]) & 0xFF', 'y = (rec[1] + rec[7]) & 0xFF'),
    ('if timer:', 'if timer > 1:'),
    ('rec[0xE] = 1 if ask(\'speed\') & 0xFFFF > 2 else 0', 'rec[0xE] = 1 if ask(\'speed\') & 0xFFFF >= 2 else 0'),
    ("if ask('inside') & 0xFF:", "if not ask('inside') & 0xFF:"),
    ("if ask('edge') & 0xFF:", "if not ask('edge') & 0xFF:"),
    ('if data[0xD0A1] > 0:', 'if data[0xD0A1] > 1:'),
    ('if abs(signed(rec[0])) > 1:', 'if abs(signed(rec[0])) > 2:'),
    ('if not ask(\'cond\') & 0xFF:', 'if ask(\'cond\') & 0xFF:'),
    ('ds[0xD0A0] = ds[0xD09E] = ds[0xD0B8] = 0', 'ds[0xD0A0] = ds[0xD09E] = 0'),
    ('if abs(signed(rec[0])) <= 1:', 'if abs(signed(rec[0])) < 1:'),
    ("events.append(('a55ef' if product_below_zero() else 'a54e2', ()))", "events.append(('a54e2' if product_below_zero() else 'a55ef', ()))"),
    ('elif abs(signed(rec[1])) < 0x26:', 'elif abs(signed(rec[1])) <= 0x26:'),
    ("events.append(('a5a81', (0, 1 if not ask('side') & 0xFF else 0)))", "events.append(('a5a81', (0, 1 if ask('side') & 0xFF else 0)))"),
    ('return bool(word & 0x8000)', 'return bool(word & 0x4000)'),
    ('rec[0xB:0xD] = bytes(2)', 'rec[0xB:0xD] = bytes([0, 1])'),
    ('ds[0xD0BB] = 0', 'ds[0xD0BB] = 1'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'entity-step/1' and rec['cases'] == 400 and len(rec['last_call']) >= 4
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
