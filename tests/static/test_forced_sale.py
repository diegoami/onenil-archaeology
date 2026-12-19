"""T327 (F322): the forced sale `1B55:378A` and its worker `1B55:3714`: the listing, the rule against the routines' machine code, the records."""
import copy
import importlib.util
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t327_check", ROOT / "runs/T327/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def cases(n=120):
    return [check.random_state(random.Random(500 + k)) for k in range(n)]


def test_the_listing_matches_its_pins():
    assert check.listing_problems() == []


def test_a_changed_listing_line_is_found():
    def read(name):
        return check.read_listing(name).replace('imul ax, ax, 0x3e', 'imul ax, ax, 0x3f', 1)
    assert check.listing_problems(read=read)
    bad = [(f, a, 'nop' if (f, a) == check.CITED[3][:2] else t) for f, a, t in check.CITED]
    assert check.listing_problems(cited=bad)


def test_the_model_agrees_with_the_machine_code():
    assert check.forced_problems(cases=cases()) == []


def test_the_named_claims_hold():
    assert check.claim_problems() == []


def test_the_random_states_reach_every_branch():
    seen = set()
    for state, m in cases(300):
        events, marked, _ = check.MODEL.forced_sale(state, m)
        seen.add(bool(events))
        seen.add(len(marked))
    assert {True, False} <= seen and max(x for x in seen if isinstance(x, int) and not isinstance(x, bool)) >= 4


MUTANTS = [
    ('record[0xC] == 0 or', 'record[0xC] == 1 or'),
    ('record[0xD] == MARKED', 'record[0xD] == 1'),
    ("state['p8'][pid][1] <= 0x11", "state['p8'][pid][1] <= 0x12"),
    ("state['p8'][pid][1] <= 0x11", "state['p8'][pid][1] < 0x11"),
    ('if pid == 0:\n            continue', 'if pid == 0:\n            break'),
    ('for i in range(20)] for i in range(20)]', 'for i in range(19)] for i in range(20)]'),
    ('base = 0x28 * m + SECOND_LIST', 'base = 0x28 * m + SECOND_LIST + 2'),
    ('SECOND_LIST = 0x30', 'SECOND_LIST = 0x2E'),
    ('if not marked:', 'if marked:'),
    ("('draw', 1, 0x19,", "('draw', 1, 0x18,"),
    ("('set', 2, 'stack')", "('set', 1, 'stack')"),
    ('ROW = 0xF00', 'ROW = 0xE60'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    try:
        model = mutated_model(old, new)
    except AssertionError:
        pytest.skip('piece not found once')
    assert check.forced_problems(model, cases()) or check.claim_problems(model=model)


def test_the_records():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'forced-sale/1' and rec['cases'] == sum(c for _, c in check.FUZZ) and rec['cases_with_a_mark'] > 0
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['cases_with_a_mark'] += 1
    assert check.record_problems(bad)


def test_the_reach_record_is_consistent_and_a_forged_one_is_refused():
    reach, bad = check.reach_problems()
    assert bad == []
    rec = json.loads(reach.RECORD.read_text())
    assert [w['week'] for w in rec['weeks']] == list(range(1, len(rec['weeks']) + 1))
    forged = copy.deepcopy(rec)
    forged['weeks'][0]['sale_entries'] = 1
    assert reach.problems(forged)
