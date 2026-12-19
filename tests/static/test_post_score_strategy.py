"""T343 (F338): the post-score strategy routines `0AB9:A23C` and `0AB9:A4F2`: the listing, the call sites, the rule against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t343_check", ROOT / "runs/T343/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_stated_ones():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems({'A4F2': (r'call 0x(?:ffff)?a4f2\b', [])})
    bad = [(f, a, 'nop' if i == 7 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ('if side == 1:', 'if side == 0:'),
    ('flags |= 1                      ', 'flags |= 2                      '),
    ('if (((own - limit) & 0xFFFF) ^ 0x8000) > (opposite ^ 0x8000):', 'if (((own - limit) & 0xFFFF) ^ 0x8000) >= (opposite ^ 0x8000):'),
    ('if (((own - limit) & 0xFFFF) ^ 0x8000) > (opposite ^ 0x8000):', 'if ((own & 0xFFFF) ^ 0x8000) > (opposite ^ 0x8000):'),
    ('if (((own - limit) & 0xFFFF) ^ 0x8000) > (opposite ^ 0x8000):', 'if ((own - limit) & 0xFFFF) > opposite:'),
    ('for _ in range(2):', 'for _ in range(3):'),
    ('flags |= 1 << ((r - 1) & 15) & 0xFF', 'flags |= 1 << (r & 15) & 0xFF'),
    ('data[0xC66 + side]', 'data[0xC67 + side]'),
    ('0xD6E4 + 2 * (0 if side else 1)', '0xD6E4 + 2 * side'),
    ('if magnitude < 2:', 'if magnitude < 3:'),
    ('elif magnitude == 2:', 'elif magnitude == 3:'),
    ("events.append(('step_a', (0 if above else 1, i)))", "events.append(('step_a', (1 if above else 0, i)))"),
    ("elif above:\n            events.append(('step_c', (i,)))", "elif not above:\n            events.append(('step_c', (i,)))"),
    ('return club in (data[0xDCBA], data[0xDCBB])', 'return club in (data[0xDCBA],)'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'strategy/1' and rec['update']['with_draws'] > 0 and rec['choose']['calls']
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['update']['cases'] += 1
    assert check.record_problems(bad)
