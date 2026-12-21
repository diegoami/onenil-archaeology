"""T411 (F406): the goal-chance contest `0AB9:D983` of the watched engine: the listing, the call sites, the rules against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t411_check", ROOT / "runs/T411/check.py")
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
    assert check.caller_problems({'13B8': (r'call 0x(?:ffff)?13b8\b', [('seg_0AB9_02.asm', '0000')])})
    bad = [(f, a, 'nop' if i == 11 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("for _ in range(n & 0xFFFF):", "for _ in range((n & 0xFFFF) + 1):"),
    ("for t in (0, 1):", "for t in (0,):"),
    ("            u = t ^ 1\n", "            u = t\n"),
    ("first, second = draw(0xD67C + 2 * u), draw(0xD67C + 2 * t)", "first, second = draw(0xD67C + 2 * t), draw(0xD67C + 2 * u)"),
    ("first, second = draw(0xD67C + 2 * u), draw(0xD67C + 2 * t)\n            if second <= first:", "first, second = draw(0xD67C + 2 * u), draw(0xD67C + 2 * t)\n            if second < first:"),
    ("first, second = draw(0xD678 + 2 * u), draw(0xD680 + 2 * t)", "first, second = draw(0xD674 + 2 * u), draw(0xD680 + 2 * t)"),
    ("first, second = draw(0xD674 + 2 * u), draw(0xD680 + 2 * t)", "first, second = draw(0xD678 + 2 * u), draw(0xD680 + 2 * t)"),
    ("first, second = draw(0xD678 + 2 * u), draw(0xD680 + 2 * t)\n            if second <= first:\n                continue\n            first", "first, second = draw(0xD678 + 2 * u), draw(0xD680 + 2 * t)\n            if second < first:\n                continue\n            first"),
    ("data[0xD085 + t + 1] = (data[0xD085 + t + 1] + 1) & 0xFF", "data[0xD085 + t] = (data[0xD085 + t] + 1) & 0xFF"),
    ("data[0xD085 + t + 1] = (data[0xD085 + t + 1] + 1) & 0xFF", "data[0xD085 + t + 1] = (data[0xD085 + t + 1] + 2) & 0xFF"),
    ("return signed(values['random'].pop(0) & 0xFFFF)", "return values['random'].pop(0) & 0xFFFF"),
    ("events.append(('random', (word(data, at),)))", "events.append(('random', (word(data, at + 2),)))"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'chance/1' and rec['cases'] == 500
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)
