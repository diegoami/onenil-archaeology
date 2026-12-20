"""T355 (F350): the European Cup's final draw and group payments `06E8:117C` and the payment `1B55:4B1C`: the listing, the call site, the rule against the machine code, the records."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t355_check", ROOT / "runs/T355/check.py")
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
    assert check.caller_problems({'117C': (r'call 0x117c\b', [])})
    bad = [(f, a, 'nop' if i == 5 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.all_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ("first = data[0xDCA5 + data[0xDCAE]]", "first = data[0xDCA5 + data[0xDCAF]]"),
    ("second = data[0xDCA5 + data[0xDCB2]]", "second = data[0xDCA5 + data[0xDCB3]]"),
    ("events.append(('pair', (1, 6, 0x39, second, first)))", "events.append(('pair', (1, 6, 0x39, first, second)))"),
    ("events.append(('pair', (1, 6, 0x39, second, first)))", "events.append(('pair', (1, 6, 0x3A, second, first)))"),
    ("game[9], game[10] = first, second", "game[9], game[10] = second, first"),
    ("for i in range(1, 9):", "for i in range(1, 8):"),
    ("position = data[0xDCAD + i]", "position = data[0xDCAE + i]"),
    ("points = state['rows'][position][1]", "points = state['rows'][position][0]"),
    ("value = 2 * points", "value = points"),
    ("record[0x35] = (record[0x35] + value) & 0xFF", "record[0x35] = (record[0x35] + points) & 0xFF"),
    ("record[0x34] = (record[0x34] + value) & 0xFF", "record[0x34] = (record[0x34] + value) & 0x7F"),
    ("events.append(('raise', (value, club)))", "events.append(('raise', (value & 0xFF, club)))"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_rule_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'final-draw-rule/1' and rec['cases'] == 300 and rec['cases_with_a_payment_above_255'] > 0
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases'] += 1
    assert check.record_problems(bad)


def test_the_weeks_record_is_consistent_and_a_forged_one_is_refused():
    weeks, bad = check.weeks_problems()
    assert bad == []
    rec = json.loads(weeks.RECORD.read_text())
    forged = copy.deepcopy(rec)
    forged['weeks'][-1]['calls_117c'] += 1
    assert weeks.problems(forged)
