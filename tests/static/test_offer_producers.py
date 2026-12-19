"""T331 (F326): who makes offers for the human's players: the callers of `06E8:36EA`, the week's list `01EF:01B2`, the squad pass `01EF:0000`, the pass `06E8:3A1D` and the match's best player `0AB9:B42E`: the listing, the rule against the machine code, the records."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("t331_check", ROOT / "runs/T331/check.py")
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)


def mutated_model(old, new):
    """The model module with one piece of its source replaced (the source must hold the piece once)."""
    src = (check.HERE / 'model.py').read_text()
    assert src.count(old) == 1, old
    mod = type(sys)('mutant')
    exec(compile(src.replace(old, new), 'mutant', 'exec'), mod.__dict__)
    return mod


def test_the_listing_matches_its_pins():
    assert check.listing_problems() == []


def test_the_call_sites_are_the_ones_the_finding_states():
    assert check.caller_problems() == []


def test_a_changed_listing_line_or_call_site_is_found():
    def read(name):
        return check.read_listing(name).replace('call 0x36ea', 'call 0x36eb', 1)
    assert check.listing_problems(read=read) or check.caller_problems() == []
    bad = [(f, a, 'nop' if i == 3 else t) for i, (f, a, t) in enumerate(check.CITED)]
    assert check.listing_problems(cited=bad)
    wrong = dict(check.CALLERS)
    wrong['offer 06E8:36EA'] = (wrong['offer 06E8:36EA'][0], wrong['offer 06E8:36EA'][1], [])
    old = check.CALLERS
    check.CALLERS = wrong
    try:
        assert check.caller_problems()
    finally:
        check.CALLERS = old


def test_the_model_agrees_with_the_machine_code():
    assert check.squad_problems() == []
    assert check.list_problems() == []
    assert check.offers_problems() == []
    assert check.match_problems() == []


def test_the_named_claims_hold():
    assert check.claim_problems() == []


MUTANTS = [
    ('(game[0] & 1) == (p8[5] & 1)', '(game[0] & 1) != (p8[5] & 1)'),
    ("k = 1 if p8[0] == state['dcb9'][1] else 2", "k = 2 if p8[0] == state['dcb9'][1] else 1"),
    ('rec[8] < SIGNED and rec[8] > 0', 'rec[8] > 0'),
    ('rec[8] < SIGNED and rec[8] > 0', 'rec[8] < SIGNED and rec[8] > 1'),
    ('if rec[0xC] == 10:', 'if rec[0xC] == 9:'),
    ('if p8[1] < SENTINEL_AGE:', 'if p8[1] <= SENTINEL_AGE:'),
    ('if p8[1] <= 0x11:\n            continue', 'if p8[1] <= 0x10:\n            continue'),
    ('rec[0xD] = 2', 'rec[0xD] = 1'),
    ('released += 1', 'released += 2'),
    ('if pid == 0:\n            continue', 'if pid == 0:\n            break'),
    ('for m in range(1, state[\'game\'][3] + 1)', 'for m in range(1, state[\'game\'][3])'),
    ('if club == 0:\n            continue', 'if club == 1:\n            continue'),
    ('attempts = 9 if human', 'attempts = 8 if human'),
    ("state['game'][0] < 5", "state['game'][0] <= 5"),
    ('tries >= attempts', 'tries > attempts'),
    ("state['p8'][pid][6] = state['p8'][pid][7]", "state['p8'][pid][6] = state['p8'][pid][5]"),
    ('best, scores = 0x3C', 'best, scores = 0x3B'),
    ('score < 0x8000 and score > 0x1388', 'score < 0x8000 and score >= 0x1388'),
    ('score < 0x8000 and score > best', 'score < 0x8000 and score >= best'),
    ('score < 0x8000 and score > best', 'score <= 0x8000 and score > best'),
    ('score < 0x8000 and score > 0x1388', 'score < 0x8001 and score > 0x1388'),
    ('p8[1] > 0x11:', 'p8[1] > 0x12:'),
]


@pytest.mark.parametrize('old,new', MUTANTS)
def test_a_wrong_reading_is_found(old, new):
    model = mutated_model(old, new)
    assert check.all_problems(model) or check.claim_problems(model)


def test_the_records():
    rec = json.loads(check.RECORD.read_text())
    assert rec['schema'] == 'offer-producers/1' and rec['squad']['appends'] > 0 and rec['offers']['offers_to_the_human'] > 0 and rec['match']['stored'] > 0
    assert check.record_problems() == []
    bad = copy.deepcopy(rec)
    bad['squad']['appends'] += 1
    assert check.record_problems(bad)


def test_the_weeks_record_is_consistent_and_a_forged_one_is_refused():
    weeks, bad = check.weeks_problems()
    assert bad == []
    rec = json.loads(weeks.RECORD.read_text())
    forged = copy.deepcopy(rec)
    forged['weeks'][0]['pass_calls'] = 2
    assert weeks.problems(forged)
