"""T670 / F665: the squad screen's actions and the team's tactics. The claims hold on the committed records, and each
wrong claim is refused."""
import copy
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('t670_check', ROOT / 'runs/T670/check.py')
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
    'a swap is written when the screen is left': visit('swap-2-3', 3, [(1, {(129, 2): (22, 23), (129, 4): (23, 22)})]),
    'the keeper can be moved out of goal': visit('swap-1-2', 3, [(2, {(129, 0): (21, 22)})]),
    'a bench swap leaves the week as it was': visit('swap-10-12', 2, 23006),
    'r goes down a role': visit('r-row5', 3, [(ord('r'), {(2585, 6): (4, 3)})]),
    'a keeper is repositioned': visit('r-keeper', 3, [(ord('r'), {(2581, 6): (0, 1)})]),
    'C sends a youth back': visit('young-club-position', 3,
                                  [(ord('r'), {(2585, 6): (4, 5)}), (ord('C'), {(2585, 6): (5, 4)})]),
    'row 8 is bit 0': visit('tactics-row8', 3, [(2, {(129, 57): (75, 74)})]),
    'a tactic changes this week': lambda c: c.__setitem__('same_week', c['same_week']
                                                          + (('tactics', 'tactics-row4', 'none'),)),
    'the declared age is another': lambda c: c['young_change'].__setitem__('to', 18),
}


@pytest.mark.parametrize('name', WRONG_CLAIMS)
def test_a_wrong_claim_is_refused(name):
    claims = copy.deepcopy(check.CLAIMS)
    WRONG_CLAIMS[name](claims)
    assert check.problems(RECORDS, claims)


def test_the_sentinel_written_at_the_opening_is_refused():
    records = copy.deepcopy(RECORDS)
    keys = records['squad']['visits']['squad-look']['keys']
    keys[0]['changes'], keys[1]['changes'] = keys[1]['changes'], []
    assert check.problems(records)


def test_a_pinned_instruction_that_differs_is_refused(monkeypatch):
    monkeypatch.setattr(check, 'PINS', (('seg_0AB9_19.asm', 'C466', 'call far 1B55:7778'),))
    assert check.pin_problems()
