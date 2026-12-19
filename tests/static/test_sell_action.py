"""T335 (F330): the human's Sell action `1B55:66EE`, the seventh writer of the sale mark: the listing, the call sites, the rule against the machine code, the record."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t335_check", ROOT / "runs/T335/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins_and_the_call_sites_are_the_two_named():
    assert check.listing_problems() == []
    assert check.caller_problems() == []
    assert check.caller_problems([('seg_0AB9_19.asm', 'C754')])
    bad = [(f, a, 'nop' if i == 5 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code_and_the_claims_hold():
    assert check.sell_problems() == []
    assert check.claim_problems() == []


MUTANTS = [
    ('mark == MARKED', 'mark == 1'),
    ("state['p8'][pid][1] < YOUTH", "state['p8'][pid][1] <= YOUTH"),
    ('YOUTH = 0x12', 'YOUTH = 0x13'),
    ('MARKED = 2', 'MARKED = 3'),
    ('if pid == 0 or', 'if pid == 1 or'),
    ('(answers.pop(0) & 0xFF) == 0', '(answers.pop(0) & 0xFF) == 1'),
    ("events += [('begin',), ('name',), ('join',), ('ask',)]", "events += [('begin',), ('join',), ('name',), ('ask',)]"),
    ("return events, MARKED", "return events, 1"),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.sell_problems(model) or check.claim_problems(model=model)


def test_the_record():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'sell/1' and rec['asked'] > 0 and rec['refused_youth'] > 0 and rec['newly_marked'] > 0
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['asked'] += 1
    assert check.record_problems(bad)
