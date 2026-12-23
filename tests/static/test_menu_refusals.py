"""T662 / F657: refusals, changed contract terms, physios and scouts, the panel's rows. The claims hold on the
committed records, and each wrong claim is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t662_check', ROOT / 'runs/T662/check.py')
check = importlib.util.module_from_spec(spec)
spec.loader.exec_module(check)
RECORDS = check.load()


def test_the_claims_hold():
    assert check.problems(RECORDS) == []


def visit(name, index, new):
    def change(c):
        row = list(c['visits'][name])
        row[index] = new
        c['visits'][name] = tuple(row)
    return change


WRONG_CLAIMS = {
    'the chairman stops a sale': visit('debt-list-15', 4, {}),
    'the chairman lets a release pass': visit('debt-release-15', 3, ['cost-question']),
    'the chairman stops a hire': visit('debt-hire-from-club', 4, {}),
    'a refused take-off writes': visit('debt-unlist-10', 4, {('players15', 2590, 13): (2, 0)}),
    'a higher offer keeps the wage': visit('contract-more', 4, {('players15', 2595, 9): (203, 203)}),
    'one rejection ends the discussions': visit('contract-low-ends', 3, ['rejected+money', 'disagreement']),
    'a refusal for internationals is for money': visit('contract-no-internationals', 3, ['rejected+money']),
    'a physio costs an assistant\'s bonus': visit('physio-hire-from-club', 4, {('finance', 0, 58): (0, 43152)}),
    'sacking a scout draws': visit('scout-sack', 1, 1),
    'row 2 writes row 1\'s bit': visit('own-row2', 4, {('players15', 2595, 10): (50, 51)}),
    'the fifth row is reached from the menu': visit('own-four-downs', 4, {('players15', 2595, 10): (50, 50)}),
    'one Return on Mark marks an opponent': lambda c: c['mark'].__setitem__('mark-once', ((178, 64), [[2, 2203]])),
    'Mark writes nothing': lambda c: c['mark'].__setitem__('mark-once', ((178, 0), [])),
    'the debt is another': lambda c: c['debt'].__setitem__('to', 0),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_a_record_that_differs_is_refused():
    records = copy.deepcopy(RECORDS)
    records['terms']['visits']['contract-low-ends']['against_control_after_week'] = {'finance': 1}
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_0AB9_19.asm', 'C390', 'call far 1B55:3875'),))
    assert check.pin_problems()
